# Twiggy Genie — Final Submission Report

## Project Overview
Twiggy Genie is a full-stack AI food-ordering platform built with React + TypeScript (Vite + Tailwind CSS), FastAPI, SQLAlchemy (SQLite/PostgreSQL), and a Streamable HTTP MCP server exposing 8 commerce tools over a 120-restaurant, 3,000-dish, 6-city dataset.

## Summary of Final Audit & Fixes

### 1. Food Image Verification & Attribution (`backend/app/services/food_images.py`, `frontend/src/components/FoodImage.tsx`, `IMAGE_ATTRIBUTION.md`)
- Replaced generic category SVG placeholders with **54 verified, CC-licensed Wikimedia Commons food photographs** covering all **46 base dishes** (all 3,000 catalog dishes) and all **8 restaurant cuisines** (all 120 restaurants).
- Every URL was verified via the Wikimedia Commons API and `HTTP 200` `HEAD` checks (`IMAGE_VERIFICATION_FINAL.md`), with full author/license attribution in `IMAGE_ATTRIBUTION.md`.
- Implemented `FoodImage.tsx` with `useEffect` state synchronization when `src` changes, shimmer loading placeholders, `object-cover` aspect-ratio preservation, `referrerPolicy="no-referrer"`, and automatic fallback to `/images/fallback-food.svg`.

### 2. Security & Production Hardening (`SECURITY_AUDIT_FINAL.md`)
- Removed the hardcoded demo password from `frontend/src/components/AuthModal.tsx` and switched to `POST /api/auth/demo-login`.
- Restricted `/api/auth/demo-accounts`, `/api/auth/demo-login`, and demo user seeding in `seed_database.py` to non-production environments (`APP_ENV != "production"`).
- Hardened `Settings.effective_secret_key` in `backend/app/config.py` to reject placeholder secrets in production.
- Parameterized `docker-compose.yml` environment variables so no static production secrets are hardcoded.

### 3. Frontend Bug Fixes
- Added error states to `DiscoverPage.tsx` and `DishesPage.tsx` when API calls fail.
- Added cuisine filtering to `DishesPage.tsx` (`md:col-span-2` balanced 12-column filter bar).
- Added a 404 fallback route in `App.tsx`.

### 4. Gemini AI (`gemini-3.5-flash-lite`), React Router 7.18.8 & Alembic Fixes
- Updated default Gemini model to `gemini-3.5-flash-lite` in `backend/app/config.py`, `.env.example`, `render.yaml`, and `docker-compose.yml`.
- Added key-redacting error sanitization, logging, and `gemini` status diagnostics in `backend/app/services/agent.py`, plus dynamic `get_settings()` lookup in `backend/app/main.py` (`/health`, `/`).
- Updated `react-router` and `react-router-dom` to `7.18.8` in `frontend/package.json` and `frontend/package-lock.json` (`npm audit`: **0 vulnerabilities**).
- Fixed `qualname` logging config in `backend/alembic.ini` and verified `alembic -c backend/alembic.ini upgrade head`.

### 5. Verification Results (`TEST_REPORT_FINAL.md`)
- **Backend:** `compileall` exited `0`; `pytest -v` passed **26/26** tests (including 5 Gemini integration tests and 3 comprehensive MCP tests covering all 8 tools).
- **Dataset & Eval:** `python -m backend.pipeline.validation` (`All checks passed: True`); `python -m backend.eval.run_eval` (**40/40 passed, 100.0%, `zero_unauthorized_orders=True`**).
- **Frontend:** `npm ci`, `npm audit` (0 vulnerabilities), `npx tsc --noEmit`, and `npm run build` all passed.
- **Known Limitations:** Live browser rendering, public GitHub repository link, and remote cloud deployment (Render/Vercel) were not executed in this environment and require manual deployment/verification.
