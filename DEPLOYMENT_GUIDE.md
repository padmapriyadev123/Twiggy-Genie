# Twiggy Genie — Deployment Guide

## 1. Environment Variables

Copy `.env.example` to `.env` and configure:

- `APP_ENV=production`
- `SECRET_KEY=<random-32+-char-secret>` (required in production; placeholder values are rejected at startup)
- `DATABASE_URL=postgresql+psycopg2://user:password@host:5432/twiggy_genie` (SQLite fallback is used if unset locally)
- `CORS_ORIGINS=https://your-frontend.vercel.app`
- `MCP_ENABLE_DNS_REBINDING_PROTECTION=true` (Render's `RENDER_EXTERNAL_HOSTNAME` and `CORS_ORIGINS` are auto-allowed)
- `MCP_PUBLIC_URL=https://your-backend.onrender.com/mcp` (optional)
- `GEMINI_API_KEY=<optional-gemini-key>`
- `GEMINI_MODEL=gemini-3.5-flash-lite`
- Frontend (`frontend/.env`): `VITE_API_URL=https://your-backend.onrender.com`

## 2. Backend Deployment (Render)

`render.yaml` defines:
- Web service `twiggy-genie-api` using `./backend/Dockerfile` with `healthCheckPath: /health`.
- Managed PostgreSQL database `twiggy-genie-db`.
- `SECRET_KEY` auto-generated (`generateValue: true`), `APP_ENV=production`.
- Note: In `APP_ENV=production`, demo accounts are automatically disabled and not seeded.

## 3. Frontend Deployment (Vercel)

`frontend/vercel.json` configures SPA rewrites (`/(.*) -> /index.html`).
- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_URL=https://your-backend.onrender.com`

## 4. Docker Compose (Local Full Stack)

```bash
docker compose up --build
```
Starts PostgreSQL 16, FastAPI backend on port `8000`, and Vite frontend on port `5173`.

## 5. Verification Status
- `backend/Dockerfile`, `render.yaml`, `docker-compose.yml`, and `frontend/vercel.json` were inspected and validated against source code.
- Local backend and frontend builds/servers were verified; no live remote cloud deployment (Render/Vercel) was executed in this environment.
