"""Genuine Streamable HTTP MCP Client using the official Python MCP SDK.

All Genie AI Agent tool calls travel through this client over the real MCP protocol
(JSON-RPC initialize -> tools/list / tools/call over Streamable HTTP with Bearer JWT auth),
never bypassing MCP via direct Python backend function calls.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
from contextlib import asynccontextmanager
from typing import Any, Optional

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.app.config import get_settings

logger = logging.getLogger("twiggy.mcp.client")

REQUIRED_8_MCP_TOOLS = (
    "search_restaurants",
    "get_restaurant_details",
    "get_menu",
    "search_dishes",
    "get_cart",
    "add_to_cart",
    "place_order",
    "get_order_status",
)


class McpErrorDetail(BaseModel):
    model_config = ConfigDict(extra="allow")
    code: str = Field(default="MCP_ERROR")
    message: str = Field(default="MCP tool call failed.")
    status_code: Optional[int] = None


class McpToolEnvelope(BaseModel):
    """Typed contract validated on every MCP tool response returned by the server."""

    model_config = ConfigDict(extra="allow")
    ok: bool
    tool: str
    data: Optional[dict[str, Any]] = None
    error: Optional[McpErrorDetail] = None


class McpToolDescriptor(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]


def _extract_text_payload(call_result: Any) -> str:
    content = getattr(call_result, "content", None) or []
    parts: list[str] = []
    for block in content:
        text = getattr(block, "text", None)
        if text:
            parts.append(text)
    if not parts:
        raise ValueError("MCP server returned empty content array.")
    return "".join(parts)


class TwiggyMcpClient:
    """Async remote Streamable HTTP MCP client scoped to a single authenticated user JWT."""

    def __init__(
        self,
        *,
        server_url: Optional[str] = None,
        bearer_token: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        asgi_app: Any = None,
        session_manager: Any = None,
    ) -> None:
        settings = get_settings()
        self.server_url = (server_url or settings.mcp_server_url or "http://testserver/mcp/").strip()
        if not self.server_url.endswith("/"):
            self.server_url += "/"
        self.bearer_token = bearer_token
        self.timeout_seconds = float(timeout_seconds if timeout_seconds is not None else settings.mcp_timeout_seconds)
        self.asgi_app = asgi_app
        self.session_manager = session_manager

    def _build_headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json, text/event-stream"}
        if self.bearer_token:
            headers["Authorization"] = f"Bearer {self.bearer_token}"
        return headers

    def _make_http_client(self) -> httpx.AsyncClient:
        kwargs: dict[str, Any] = {
            "headers": self._build_headers(),
            "timeout": httpx.Timeout(self.timeout_seconds),
            "follow_redirects": True,
        }
        if self.asgi_app is not None:
            kwargs["transport"] = httpx.ASGITransport(app=self.asgi_app)
        return httpx.AsyncClient(**kwargs)

    @asynccontextmanager
    async def _maybe_session_manager(self):
        if self.session_manager is not None:
            async with self.session_manager.run():
                yield
        else:
            yield

    async def list_tools(self) -> list[McpToolDescriptor]:
        async with self._maybe_session_manager():
            async with self._make_http_client() as http_client:
                async with streamable_http_client(self.server_url, http_client=http_client) as (read, write, _):
                    async with ClientSession(read, write) as session:
                        await asyncio.wait_for(session.initialize(), timeout=self.timeout_seconds)
                        listed = await asyncio.wait_for(session.list_tools(), timeout=self.timeout_seconds)
                        return [
                            McpToolDescriptor(
                                name=t.name,
                                description=t.description or "",
                                input_schema=dict(t.inputSchema or {}),
                            )
                            for t in listed.tools
                        ]

    async def call_tool(self, tool_name: str, arguments: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if tool_name not in REQUIRED_8_MCP_TOOLS:
            return McpToolEnvelope(
                ok=False,
                tool=tool_name,
                error=McpErrorDetail(
                    code="UNKNOWN_TOOL",
                    message=f"Tool '{tool_name}' is not in the allowed 8 MCP tools.",
                    status_code=400,
                ),
            ).model_dump()

        clean_args = {k: v for k, v in (arguments or {}).items() if v is not None}

        try:
            async with self._maybe_session_manager():
                async with self._make_http_client() as http_client:
                    async with streamable_http_client(self.server_url, http_client=http_client) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            await asyncio.wait_for(session.initialize(), timeout=self.timeout_seconds)
                            raw_result = await asyncio.wait_for(
                                session.call_tool(tool_name, arguments=clean_args),
                                timeout=self.timeout_seconds,
                            )
                            if getattr(raw_result, "isError", False):
                                msg = "MCP tool returned protocol-level error."
                                try:
                                    msg = _extract_text_payload(raw_result)
                                except Exception:
                                    pass
                                return McpToolEnvelope(
                                    ok=False,
                                    tool=tool_name,
                                    error=McpErrorDetail(code="MCP_PROTOCOL_ERROR", message=msg, status_code=502),
                                ).model_dump()

                            raw_text = _extract_text_payload(raw_result)
                            parsed_json = json.loads(raw_text)
                            envelope = McpToolEnvelope.model_validate(parsed_json)
                            return envelope.model_dump()

        except asyncio.TimeoutError:
            logger.warning("MCP tool %s timed out after %.1fs", tool_name, self.timeout_seconds)
            return McpToolEnvelope(
                ok=False,
                tool=tool_name,
                error=McpErrorDetail(
                    code="MCP_TIMEOUT",
                    message=f"MCP request for '{tool_name}' timed out after {self.timeout_seconds:.0f}s.",
                    status_code=504,
                ),
            ).model_dump()
        except (httpx.ConnectError, httpx.NetworkError, httpx.TimeoutException) as exc:
            logger.warning("MCP connection failure on %s: %s", tool_name, type(exc).__name__)
            return McpToolEnvelope(
                ok=False,
                tool=tool_name,
                error=McpErrorDetail(
                    code="MCP_CONNECTION_ERROR",
                    message="Unable to connect to the remote MCP server.",
                    status_code=503,
                ),
            ).model_dump()
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            logger.warning("Invalid MCP response schema on %s: %s", tool_name, type(exc).__name__)
            return McpToolEnvelope(
                ok=False,
                tool=tool_name,
                error=McpErrorDetail(
                    code="MCP_INVALID_RESPONSE",
                    message="MCP server returned an invalid or unexpected response payload.",
                    status_code=502,
                ),
            ).model_dump()
        except Exception as exc:
            # Unwrap ExceptionGroup from anyio TaskGroup if needed
            sub_exc = exc
            if hasattr(exc, "exceptions") and exc.exceptions:
                sub_exc = exc.exceptions[0]
            if isinstance(sub_exc, (httpx.ConnectError, httpx.NetworkError, httpx.TimeoutException)):
                return McpToolEnvelope(
                    ok=False,
                    tool=tool_name,
                    error=McpErrorDetail(
                        code="MCP_CONNECTION_ERROR",
                        message="Unable to connect to the remote MCP server.",
                        status_code=503,
                    ),
                ).model_dump()
            logger.warning("MCP client error on %s: %s", tool_name, type(sub_exc).__name__)
            return McpToolEnvelope(
                ok=False,
                tool=tool_name,
                error=McpErrorDetail(
                    code="MCP_CLIENT_ERROR",
                    message=f"MCP client error: {type(sub_exc).__name__}",
                    status_code=502,
                ),
            ).model_dump()


def _run_coro_sync(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def create_configured_mcp_client(
    *,
    bearer_token: Optional[str],
    server_url: Optional[str] = None,
    timeout_seconds: Optional[float] = None,
) -> TwiggyMcpClient:
    """Create a TwiggyMcpClient targeting MCP_SERVER_URL (remote) or a real loopback Streamable HTTP MCP ASGI target."""
    settings = get_settings()
    target_url = (server_url or settings.mcp_server_url or "").strip()
    if target_url:
        return TwiggyMcpClient(
            server_url=target_url,
            bearer_token=bearer_token,
            timeout_seconds=timeout_seconds,
        )
    from backend.app.services.mcp_server import create_loopback_mcp_asgi_pair

    asgi_app, session_manager = create_loopback_mcp_asgi_pair()
    return TwiggyMcpClient(
        server_url="http://testserver/mcp/",
        bearer_token=bearer_token,
        timeout_seconds=timeout_seconds,
        asgi_app=asgi_app,
        session_manager=session_manager,
    )


def call_mcp_tool_sync(
    tool_name: str,
    arguments: Optional[dict[str, Any]],
    *,
    bearer_token: Optional[str],
    server_url: Optional[str] = None,
    timeout_seconds: Optional[float] = None,
) -> dict[str, Any]:
    client = create_configured_mcp_client(
        bearer_token=bearer_token,
        server_url=server_url,
        timeout_seconds=timeout_seconds,
    )
    return _run_coro_sync(client.call_tool(tool_name, arguments))


def list_mcp_tools_sync(
    *,
    bearer_token: Optional[str] = None,
    server_url: Optional[str] = None,
    timeout_seconds: Optional[float] = None,
) -> list[McpToolDescriptor]:
    client = create_configured_mcp_client(
        bearer_token=bearer_token,
        server_url=server_url,
        timeout_seconds=timeout_seconds,
    )
    return _run_coro_sync(client.list_tools())
