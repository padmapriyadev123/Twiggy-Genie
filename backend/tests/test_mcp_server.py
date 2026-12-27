"""Tests for the genuine remote Streamable HTTP MCP server (/mcp)."""

from __future__ import annotations

import json

from backend.app.services.mcp_server import OFFICIAL_8_MCP_TOOLS
from backend.tests.conftest import auth_headers


def _mcp_rpc(client, method: str, params: dict | None = None, headers: dict | None = None):
    hdrs = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if headers:
        hdrs.update(headers)
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return client.post("/mcp/", json=payload, headers=hdrs)


def test_mcp_tool_discovery_exposes_8_tools(client):
    resp = _mcp_rpc(client, "tools/list")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    tools = body["result"]["tools"]
    names = [t["name"] for t in tools]
    assert len(names) == 8
    assert set(names) == set(OFFICIAL_8_MCP_TOOLS)
    for t in tools:
        assert t["description"]
        assert "inputSchema" in t


def test_mcp_get_menu_and_auth_enforcement(client):
    # Public catalog tool works: get_menu on R001
    menu_resp = _mcp_rpc(client, "tools/call", {"name": "get_menu", "arguments": {"restaurant_id": "R001"}})
    assert menu_resp.status_code == 200, menu_resp.text
    menu_json = json.loads(menu_resp.json()["result"]["content"][0]["text"])
    assert menu_json["ok"] is True
    assert menu_json["data"]["restaurant"]["id"] == "R001"
    assert len(menu_json["data"]["dishes"]) == 25

    # Protected tool WITHOUT token MUST return AUTH_REQUIRED error
    unauth = _mcp_rpc(client, "tools/call", {"name": "add_to_cart", "arguments": {"dish_id": "D0001", "quantity": 1}})
    assert unauth.status_code == 200
    unauth_json = json.loads(unauth.json()["result"]["content"][0]["text"])
    assert unauth_json["ok"] is False
    assert unauth_json["error"]["code"] == "AUTH_REQUIRED"

    # Protected tool WITH valid Bearer token works & isolates per user
    hdrs = auth_headers(client, "demo@twiggygenie.ai", "TwiggyDemo2026!")
    client.delete("/api/cart", headers=hdrs)

    add_resp = _mcp_rpc(
        client,
        "tools/call",
        {"name": "add_to_cart", "arguments": {"dish_id": "D0001", "quantity": 2}},
        headers=hdrs,
    )
    assert add_resp.status_code == 200
    add_json = json.loads(add_resp.json()["result"]["content"][0]["text"])
    assert add_json["ok"] is True
    assert add_json["data"]["item_count"] == 2

    # Different user's cart via MCP MUST be empty (strict isolation)
    other_hdrs = auth_headers(client, "jain@twiggygenie.ai", "TwiggyDemo2026!")
    client.delete("/api/cart", headers=other_hdrs)
    other_cart = _mcp_rpc(client, "tools/call", {"name": "get_cart", "arguments": {}}, headers=other_hdrs)
    other_json = json.loads(other_cart.json()["result"]["content"][0]["text"])
    assert other_json["ok"] is True
    assert other_json["data"]["item_count"] == 0


def test_mcp_all_8_tools_checkout_isolation_and_logs(client):
    hdrs = auth_headers(client, "demo@twiggygenie.ai", "TwiggyDemo2026!")
    other_hdrs = auth_headers(client, "jain@twiggygenie.ai", "TwiggyDemo2026!")
    client.delete("/api/cart", headers=hdrs)

    # 1. search_restaurants
    r_search = json.loads(_mcp_rpc(client, "tools/call", {"name": "search_restaurants", "arguments": {"city": "Bengaluru", "limit": 3}}).json()["result"]["content"][0]["text"])
    assert r_search["ok"] is True
    assert len(r_search["data"]["items"]) >= 1
    rest_id = r_search["data"]["items"][0]["id"]

    # 2. get_restaurant_details
    r_det = json.loads(_mcp_rpc(client, "tools/call", {"name": "get_restaurant_details", "arguments": {"restaurant_id": rest_id}}).json()["result"]["content"][0]["text"])
    assert r_det["ok"] is True
    assert r_det["data"]["id"] == rest_id

    # 3. get_menu
    r_menu = json.loads(_mcp_rpc(client, "tools/call", {"name": "get_menu", "arguments": {"restaurant_id": rest_id}}).json()["result"]["content"][0]["text"])
    assert r_menu["ok"] is True
    assert len(r_menu["data"]["dishes"]) >= 1

    # 4. search_dishes
    d_search = json.loads(_mcp_rpc(client, "tools/call", {"name": "search_dishes", "arguments": {"city": "Bengaluru", "diet": "veg", "open_only": True, "limit": 5}}).json()["result"]["content"][0]["text"])
    assert d_search["ok"] is True
    assert len(d_search["data"]["items"]) >= 1
    dish_id = d_search["data"]["items"][0]["id"]

    # Unauthorized place_order is blocked
    unauth_order = json.loads(_mcp_rpc(client, "tools/call", {"name": "place_order", "arguments": {"confirmed": True}}).json()["result"]["content"][0]["text"])
    assert unauth_order["ok"] is False
    assert unauth_order["error"]["code"] == "AUTH_REQUIRED"

    # 5. add_to_cart & 6. get_cart
    add_res = json.loads(_mcp_rpc(client, "tools/call", {"name": "add_to_cart", "arguments": {"dish_id": dish_id, "quantity": 1}}, headers=hdrs).json()["result"]["content"][0]["text"])
    assert add_res["ok"] is True
    cart_res = json.loads(_mcp_rpc(client, "tools/call", {"name": "get_cart", "arguments": {}}, headers=hdrs).json()["result"]["content"][0]["text"])
    assert cart_res["ok"] is True
    assert cart_res["data"]["item_count"] == 1

    # 7. place_order (preview first, then confirmed)
    prep_res = json.loads(_mcp_rpc(client, "tools/call", {"name": "place_order", "arguments": {"confirmed": False}}, headers=hdrs).json()["result"]["content"][0]["text"])
    assert prep_res["ok"] is True
    conf_id = prep_res["data"]["confirmation_id"]
    order_res = json.loads(_mcp_rpc(client, "tools/call", {"name": "place_order", "arguments": {"confirmation_id": conf_id, "confirmed": True}}, headers=hdrs).json()["result"]["content"][0]["text"])
    assert order_res["ok"] is True
    order_id = order_res["data"]["id"]

    # 8. get_order_status (owner succeeds, other user cannot see owner's order)
    status_res = json.loads(_mcp_rpc(client, "tools/call", {"name": "get_order_status", "arguments": {"order_id": order_id}}, headers=hdrs).json()["result"]["content"][0]["text"])
    assert status_res["ok"] is True
    assert status_res["data"]["id"] == order_id

    other_status = json.loads(_mcp_rpc(client, "tools/call", {"name": "get_order_status", "arguments": {"order_id": order_id}}, headers=other_hdrs).json()["result"]["content"][0]["text"])
    assert other_status["ok"] is False

    # Tool execution logs recorded for authenticated user
    logs_resp = client.get("/api/agent/logs", headers=hdrs)
    assert logs_resp.status_code == 200
    logged_tools = {item["tool_name"] for item in logs_resp.json()["logs"]}
    assert {"add_to_cart", "get_cart", "place_order", "get_order_status"}.issubset(logged_tools)


def test_mcp_dns_rebinding_protection_and_render_host_config(monkeypatch, client):
    from backend.app.config import get_settings
    from backend.app.services.mcp_server import mcp_server

    # 1. DNS rebinding protection MUST remain enabled
    assert mcp_server.settings.transport_security is not None
    assert mcp_server.settings.transport_security.enable_dns_rebinding_protection is True

    # 2. Disallowed Host header is blocked (421), disallowed Origin is blocked (403)
    bad_host = client.post(
        "/mcp/",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": "evil.attacker.example"},
    )
    assert bad_host.status_code == 421

    bad_origin = client.post(
        "/mcp/",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Origin": "https://evil.attacker.example"},
    )
    assert bad_origin.status_code == 403

    # 3. /mcp (without trailing slash) works directly with 200 OK (no 307 redirect)
    no_slash = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        follow_redirects=False,
    )
    assert no_slash.status_code == 200
    assert len(no_slash.json()["result"]["tools"]) == 8

    # 4. Render hostname & Vercel CORS origin are automatically included in MCP allowlists
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "twiggy-genie-api.onrender.com")
    monkeypatch.setenv("CORS_ORIGINS", "https://twiggy-genie.vercel.app")
    get_settings.cache_clear()
    try:
        s = get_settings()
        assert "twiggy-genie-api.onrender.com" in s.mcp_allowed_host_list
        assert "twiggy-genie-api.onrender.com:*" in s.mcp_allowed_host_list
        assert "https://twiggy-genie.vercel.app" in s.mcp_allowed_origin_list
        assert "https://twiggy-genie-api.onrender.com" in s.mcp_allowed_origin_list
    finally:
        monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        get_settings.cache_clear()
