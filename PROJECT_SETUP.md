# Twiggy Genie — Project Setup Guide

## Prerequisites
- **Python:** 3.12+
- **Node.js:** 20+ and npm
- **Database:** SQLite (default local fallback) or PostgreSQL 16+
- **Docker (optional):** Docker Desktop / Docker Compose v2

## 1. Environment Configuration (`.env`)

Copy `.env.example` to `.env` in the project root before running locally or via Docker Compose:

```bash
cp .env.example .env
```

Update `.env` with your local values:
- `APP_ENV=development` (set to `production` only in production, with a strong non-placeholder `SECRET_KEY`)
- `SECRET_KEY=<your-random-32+-char-secret>` (required in production; placeholder strings are rejected at startup)
- `GEMINI_API_KEY=<your-gemini-api-key>` (optional; enables live Gemini LLM extraction/composition)
- `POSTGRES_DB=twiggy_genie`, `POSTGRES_USER=twiggy`, `POSTGRES_PASSWORD=<your-db-password>` (when using Docker Compose PostgreSQL)
- `DATABASE_URL=postgresql+psycopg2://twiggy:<your-db-password>@postgres:5432/twiggy_genie` (for Docker Compose) or leave unset locally to use SQLite

> **Security Note:** Never commit `.env` or real API keys/passwords. `.env.example` is strictly a template.

## 2. Backend Setup (Local Python)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Run the backend server from the project root:
```bash
uvicorn backend.app.main:app --reload --port 8000
```
On first startup, `lifespan` initializes the database schema and idempotently seeds the 120 restaurants, 3,000 dishes, and (when `APP_ENV != production`) 3 demo personas.

## 3. Frontend Setup (Local Node)

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api`, `/health`, and `/mcp` to `http://127.0.0.1:8000` in development (`frontend/vite.config.ts`).

## 4. Docker Compose Setup

With `.env` configured in the project root:

```bash
docker compose config
docker compose up --build
```
- `docker-compose.yml` loads `.env` (`required: false`) and forwards `APP_ENV`, `SECRET_KEY`, `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and `CORS_ORIGINS` to the backend.
- For production use, explicitly set `APP_ENV=production` and a unique `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env` — development defaults are rejected in production.

## 5. Running Tests

```bash
# Backend
cd backend
pytest -v

# Frontend typecheck & production build
cd frontend
npx tsc --noEmit
npm run build
```
