"""Application settings loaded from environment variables with safe development defaults."""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = (
    Path("/tmp/twiggy_genie.db")
    if os.getenv("VERCEL")
    else PROJECT_ROOT / "backend" / "twiggy_genie.db"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(PROJECT_ROOT / "backend" / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Twiggy Genie"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"

    # Database: PostgreSQL in production (e.g. postgresql+psycopg2://...), SQLite fallback for local dev/tests
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    # Security / JWT (MUST set SECRET_KEY in production via environment variable)
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Gemini AI
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Commerce / Safety rules
    high_value_order_threshold: float = 2000.0
    confirmation_ttl_minutes: int = 15
    delivery_fee_inr: float = 29.0
    free_delivery_threshold_inr: float = 499.0
    tax_rate: float = 0.05
    max_agent_steps: int = 6

    # Rate limiting (requests per minute per client key for chat/auth endpoints)
    rate_limit_per_minute: int = 60

    # MCP server & client
    mcp_mount_path: str = "/mcp"
    mcp_public_url: str = ""
    mcp_server_url: str = ""  # Optional remote MCP Streamable HTTP URL (defaults to local ASGI/loopback /mcp/)
    mcp_timeout_seconds: float = 15.0
    mcp_enable_dns_rebinding_protection: bool = True
    mcp_allowed_hosts: str = "127.0.0.1:*,localhost:*,0.0.0.0:*,testserver,testserver:*"
    mcp_allowed_origins: str = "http://localhost:*,http://127.0.0.1:*,http://testserver"
    render_external_hostname: str = ""
    render_external_url: str = ""
    allow_anonymous_demo_mcp: bool = False

    # Dataset paths (cleaned outputs only)
    clean_data_dir: str = str(PROJECT_ROOT / "data" / "clean")
    reports_dir: str = str(PROJECT_ROOT / "data" / "reports")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if not value:
            return f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
        # Render/Heroku sometimes emit postgres:// instead of postgresql://
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg2://", 1)
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return value.replace("postgresql://", "postgresql+psycopg2://", 1)
        return value

    @model_validator(mode="after")
    def validate_production_database_credentials(self) -> "Settings":
        if self.app_env.lower() == "production" and "twiggy_dev_password" in (self.database_url or ""):
            raise RuntimeError("Unsafe default database password cannot be used in production.")
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        raw = (self.cors_origins or "").strip()
        if not raw:
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        # Never allow wildcard '*' when allow_credentials=True
        return [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]

    @property
    def mcp_allowed_host_list(self) -> List[str]:
        hosts: List[str] = [h.strip() for h in (self.mcp_allowed_hosts or "").split(",") if h.strip()]

        def _add_host(host_or_url: str) -> None:
            raw = (host_or_url or "").strip()
            if not raw:
                return
            if "://" in raw:
                parsed = urlparse(raw)
                netloc = parsed.netloc
                hostname = parsed.hostname or ""
            else:
                netloc = raw
                hostname = raw.split(":", 1)[0]
            for candidate in (netloc, hostname, f"{hostname}:*" if hostname else ""):
                if candidate and candidate not in hosts:
                    hosts.append(candidate)

        _add_host(self.render_external_hostname)
        _add_host(self.render_external_url)
        _add_host(self.mcp_public_url)
        _add_host(self.mcp_server_url)
        _add_host(os.getenv("VERCEL_URL", ""))
        _add_host(os.getenv("VERCEL_PROJECT_PRODUCTION_URL", ""))
        return hosts

    @property
    def mcp_allowed_origin_list(self) -> List[str]:
        origins: List[str] = [o.strip() for o in (self.mcp_allowed_origins or "").split(",") if o.strip()]

        def _add_origin(url_or_origin: str) -> None:
            raw = (url_or_origin or "").strip().rstrip("/")
            if not raw:
                return
            if "://" in raw:
                parsed = urlparse(raw)
                if parsed.scheme and parsed.netloc:
                    origin = f"{parsed.scheme}://{parsed.netloc}"
                    if origin not in origins:
                        origins.append(origin)
            else:
                origin = f"https://{raw}"
                if origin not in origins:
                    origins.append(origin)

        for cors_origin in self.cors_origin_list:
            _add_origin(cors_origin)
        _add_origin(self.render_external_hostname)
        _add_origin(self.render_external_url)
        _add_origin(self.mcp_public_url)
        _add_origin(self.mcp_server_url)
        return origins

    @property
    def effective_secret_key(self) -> str:
        placeholders = {
            "replace-with-a-random-32-character-secret-key",
            "change-me-to-a-strong-random-32-char-secret",
            "dev-only-change-me-32-chars-minimum-key",
        }
        is_prod = self.app_env.lower() == "production"
        if self.secret_key and len(self.secret_key) >= 16:
            if is_prod and self.secret_key in placeholders:
                raise RuntimeError("SECRET_KEY cannot use a placeholder value in production.")
            return self.secret_key
        if is_prod:
            raise RuntimeError("SECRET_KEY (min 16 chars) must be set in production environment.")
        # Stable process-local ephemeral key for dev/test when unset
        return _DEV_EPHEMERAL_SECRET


_DEV_EPHEMERAL_SECRET = secrets.token_urlsafe(32)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
