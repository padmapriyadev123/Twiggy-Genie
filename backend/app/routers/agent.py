"""Genie AI Agent routes with real SSE streaming and conversation persistence."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database import get_db
from backend.app.models import ConversationMessage, ConversationSession, ToolExecutionLog, User
from backend.app.schemas import AgentChatRequest
from backend.app.security import enforce_rate_limit, get_current_user
from backend.app.services.agent import run_agent_sync, run_agent_turn
from backend.app.services.mcp_server import OFFICIAL_8_MCP_TOOLS

router = APIRouter(prefix="/agent", tags=["Genie AI Agent"])


def _extract_bearer(request: Request) -> str | None:
    auth = request.headers.get("authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


@router.get("/tools")
def list_agent_tools():
    return {"tools": OFFICIAL_8_MCP_TOOLS, "transport": "streamable-http", "mount_path": "/mcp"}


@router.post("/chat")
def chat_stream(
    payload: AgentChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "agent")
    settings = get_settings()
    safe_override = payload.override_profile if settings.app_env.lower() != "production" else None
    bearer = _extract_bearer(request)

    def event_generator():
        try:
            for ev in run_agent_turn(
                db,
                current_user,
                payload.message,
                session_id=payload.session_id,
                city_override=payload.city,
                delivery_address=payload.delivery_address,
                delivery_lat=payload.delivery_lat,
                delivery_lng=payload.delivery_lng,
                override_profile=safe_override,
                bearer_token=bearer,
            ):
                yield f"event: {ev['event']}\ndata: {json.dumps(ev['data'], ensure_ascii=False)}\n\n"
        except Exception as exc:
            err = {"event": "error", "data": {"message": f"Agent stream error: {exc}"}}
            yield f"event: error\ndata: {json.dumps(err['data'], ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat-sync")
def chat_sync(
    payload: AgentChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "agent")
    settings = get_settings()
    safe_override = payload.override_profile if settings.app_env.lower() != "production" else None
    bearer = _extract_bearer(request)
    return run_agent_sync(
        db,
        current_user,
        payload.message,
        session_id=payload.session_id,
        city_override=payload.city,
        delivery_address=payload.delivery_address,
        delivery_lat=payload.delivery_lat,
        delivery_lng=payload.delivery_lng,
        override_profile=safe_override,
        bearer_token=bearer,
    )


@router.get("/sessions")
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.user_id == current_user.id)
        .order_by(desc(ConversationSession.updated_at))
        .limit(20)
        .all()
    )
    return {
        "sessions": [
            {
                "id": s.id,
                "title": s.title,
                "state": s.state,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }
            for s in sessions
        ]
    }


@router.get("/sessions/{session_id}")
def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(ConversationSession)
        .filter(ConversationSession.id == session_id, ConversationSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Conversation session not found.")
    msgs = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.session_id == sess.id)
        .order_by(ConversationMessage.created_at.asc())
        .all()
    )
    return {
        "id": sess.id,
        "title": sess.title,
        "state": sess.state,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "metadata": m.metadata_json,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in msgs
        ],
    }


@router.get("/logs")
def get_tool_logs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logs = (
        db.query(ToolExecutionLog)
        .filter(ToolExecutionLog.user_id == current_user.id)
        .order_by(desc(ToolExecutionLog.created_at))
        .limit(40)
        .all()
    )
    return {
        "logs": [
            {
                "id": lg.id,
                "source": lg.source,
                "tool_name": lg.tool_name,
                "arguments": lg.arguments_json,
                "result_summary": lg.result_summary,
                "status": lg.status,
                "latency_ms": lg.latency_ms,
                "created_at": lg.created_at.isoformat() if lg.created_at else None,
            }
            for lg in logs
        ]
    }
