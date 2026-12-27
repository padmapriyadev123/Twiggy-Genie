"""FastAPI application entrypoint mounting REST API + genuine Remote MCP Streamable HTTP server."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.app.config import get_settings
from backend.app.database import SessionLocal, init_db
from backend.app.models import Restaurant
from backend.app.routers import agent, auth, cart, dishes, orders, restaurants
from backend.app.services.mcp_server import OFFICIAL_8_MCP_TOOLS, mcp_server
from backend.pipeline.seed_database import seed_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("twiggy.api")

settings = get_settings()
mcp_http_app = mcp_server.streamable_http_app()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Initialize schema & idempotently seed official cleaned dataset when database is empty
    init_db()
    with SessionLocal() as db:
        if db.query(Restaurant).count() == 0:
            logger.info("Database empty — seeding cleaned Twiggy Genie v1 dataset...")
            summary = seed_database(db)
            logger.info("Seeded database: %s", summary)

    async with mcp_server.session_manager.run():
        logger.info("Twiggy Genie API & MCP Streamable HTTP server ready at %s", settings.mcp_mount_path)
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI food-ordering platform with deterministic safety constraints, transactional cart/orders, SSE agent streaming, and remote Streamable HTTP MCP server.",
    version="10.1.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)


# Security response headers & /mcp trailing-slash normalization (avoid 307 POST redirects)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    if request.scope.get("path") == settings.mcp_mount_path:
        request.scope["path"] = f"{settings.mcp_mount_path}/"
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# Health & info routes
@app.get("/")
def root():
    cur = get_settings()
    return {
        "name": cur.app_name,
        "version": "10.1.0",
        "status": "ok",
        "api_prefix": cur.api_prefix,
        "mcp_endpoint": cur.mcp_mount_path,
        "mcp_tools": OFFICIAL_8_MCP_TOOLS,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    cur = get_settings()
    db_ok = False
    rest_count = 0
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            rest_count = db.query(Restaurant).count()
            db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "restaurants_seeded": rest_count,
        "gemini_configured": bool(cur.gemini_api_key),
        "gemini_model": cur.gemini_model,
        "mcp_transport": "streamable-http",
        "mcp_endpoint": cur.mcp_mount_path,
        "mcp_tool_count": len(OFFICIAL_8_MCP_TOOLS),
    }


# Register REST routers
prefix = settings.api_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(restaurants.router, prefix=prefix)
app.include_router(dishes.router, prefix=prefix)
app.include_router(cart.router, prefix=prefix)
app.include_router(orders.router, prefix=prefix)
app.include_router(agent.router, prefix=prefix)

# Mount real remote MCP Streamable HTTP server at /mcp
app.mount(settings.mcp_mount_path, mcp_http_app)
