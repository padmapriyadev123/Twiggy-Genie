"""Automated tests for Gemini AI configuration, model usage, diagnostics, and safe fallback."""

from __future__ import annotations

import json
import logging
import sys
from types import SimpleNamespace


def _parse_final_sse(sse_text: str) -> dict:
    for block in sse_text.strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) >= 2 and lines[0].strip() == "event: final":
            return json.loads(lines[1].replace("data: ", "", 1))
    raise AssertionError(f"No final SSE event found in: {sse_text[:400]}")

from backend.app.config import get_settings
from backend.app.services.agent import _safe_gemini_compose, _safe_gemini_extract


def _register_headers(client, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Gemini Test User",
            "diet": "veg",
            "allergens": [],
            "city": "Bengaluru",
        },
    )
    if resp.status_code == 409:
        resp = client.post("/api/auth/login", json={"email": email, "password": "StrongPassword123!"})
    assert resp.status_code in (200, 201), resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _install_fake_genai(monkeypatch, *, extract_text: str | None = None, compose_text: str | None = None, exc: Exception | None = None, seen_models: list[str] | None = None):
    class FakeModels:
        def generate_content(self, *, model, contents, config=None):
            if seen_models is not None:
                seen_models.append(model)
            if exc is not None:
                raise exc
            mime = getattr(config, "response_mime_type", None)
            if mime == "application/json":
                return SimpleNamespace(text=extract_text)
            return SimpleNamespace(text=compose_text)

    class FakeClient:
        def __init__(self, api_key: str):
            self.api_key = api_key
            self.models = FakeModels()

    fake_genai_mod = SimpleNamespace(
        Client=FakeClient,
        types=SimpleNamespace(GenerateContentConfig=lambda **kwargs: SimpleNamespace(**kwargs)),
    )
    fake_google_mod = SimpleNamespace(genai=fake_genai_mod)
    monkeypatch.setitem(sys.modules, "google", fake_google_mod)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai_mod)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_genai_mod.types)


def test_gemini_default_model_and_env_loading(monkeypatch, client):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeTestKey1234567890")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.gemini_model == "gemini-3.5-flash-lite"
        assert settings.gemini_api_key == "AIzaFakeTestKey1234567890"

        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["gemini_configured"] is True
        assert body["gemini_model"] == "gemini-3.5-flash-lite"
        assert "AIzaFakeTestKey1234567890" not in res.text
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()


def test_gemini_missing_uses_deterministic_fallback(monkeypatch, client):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    headers = _register_headers(client, "gem_user@example.com")
    try:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["gemini_configured"] is False

        chat = client.post(
            "/api/agent/chat",
            headers=headers,
            json={"message": "veg dosa in Bengaluru"},
        )
        assert chat.status_code == 200
        data = _parse_final_sse(chat.text)
        assert data["gemini"]["configured"] is False
        assert data["gemini"]["fallback_used"] is True
        assert data["gemini"]["status"] == "fallback"
        assert len(data["recommendations"]) > 0
    finally:
        get_settings.cache_clear()


def test_gemini_successful_model_response(monkeypatch, client):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeSuccessKey123456789")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    get_settings.cache_clear()
    headers = _register_headers(client, "gem_user@example.com")
    seen_models: list[str] = []
    _install_fake_genai(
        monkeypatch,
        extract_text='{"dish_query": "dosa", "max_price": 400, "exclude_allergens": []}',
        compose_text="Here are verified dosa options in Bengaluru from MCP (simulated ETA).",
        seen_models=seen_models,
    )
    try:
        chat = client.post(
            "/api/agent/chat",
            headers=headers,
            json={"message": "find me dosa in Bengaluru"},
        )
        assert chat.status_code == 200
        data = _parse_final_sse(chat.text)
        assert seen_models and all(m == "gemini-3.5-flash-lite" for m in seen_models)
        assert data["gemini"]["configured"] is True
        assert data["gemini"]["model"] == "gemini-3.5-flash-lite"
        assert data["gemini"]["extract_succeeded"] is True
        assert data["gemini"]["compose_succeeded"] is True
        assert data["gemini"]["fallback_used"] is False
        assert data["gemini"]["status"] == "ok"
        assert "verified dosa options" in data["reply"]
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()


def test_gemini_invalid_api_key_redacted_and_falls_back(monkeypatch, caplog, client):
    secret_key = "AIzaSecretInvalidKey987654321"
    monkeypatch.setenv("GEMINI_API_KEY", secret_key)
    get_settings.cache_clear()
    headers = _register_headers(client, "gem_user@example.com")
    _install_fake_genai(
        monkeypatch,
        exc=ValueError(f"401 API_KEY_INVALID for key {secret_key}"),
    )
    try:
        with caplog.at_level(logging.WARNING):
            chat = client.post(
                "/api/agent/chat",
                headers=headers,
                json={"message": "veg dosa in Bengaluru"},
            )
        assert chat.status_code == 200
        data = _parse_final_sse(chat.text)
        assert data["gemini"]["configured"] is True
        assert data["gemini"]["extract_succeeded"] is False
        assert data["gemini"]["compose_succeeded"] is False
        assert data["gemini"]["fallback_used"] is True
        assert data["gemini"]["status"] == "error_fallback"
        assert data["gemini"]["error"] is not None
        assert secret_key not in data["gemini"]["error"]
        assert secret_key not in caplog.text
        assert len(data["recommendations"]) > 0
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()


def test_gemini_api_error_safe_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeErrorKey123456789")
    get_settings.cache_clear()
    _install_fake_genai(monkeypatch, exc=RuntimeError("503 Service Unavailable"))
    try:
        diag: dict = {}
        ext = _safe_gemini_extract("biryani", {"diet": "nonveg", "allergens": [], "city": "Bengaluru"}, diagnostics=diag)
        comp = _safe_gemini_compose("biryani", {"diet": "nonveg"}, {"recommendations": []}, diagnostics=diag)
        assert ext is None
        assert comp is None
        assert diag["extract_succeeded"] is False
        assert diag["compose_succeeded"] is False
        assert diag["fallback_used"] is True
        assert "RuntimeError" in diag["error"]
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()
