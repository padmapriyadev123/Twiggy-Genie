# Twiggy Genie — Final Security Audit Report

## Scope
Audited backend (`backend/app/config.py`, `backend/app/security.py`, `backend/app/routers/auth.py`, `backend/pipeline/seed_database.py`, `backend/app/main.py`, `backend/app/services/mcp_server.py`), frontend (`frontend/src/components/AuthModal.tsx`, `frontend/src/lib/api.ts`), and deployment files (`docker-compose.yml`, `render.yaml`, `.env.example`).

## Findings & Remediations Applied

1. **Hardcoded Demo Password in Frontend (`AuthModal.tsx`)**
   - **Finding:** `frontend/src/components/AuthModal.tsx` contained a hardcoded demo password string (`'TwiggyDemo2026!'`) in client-side source code.
   - **Fix:** Removed the password from `AuthModal.tsx` and switched demo persona login to `POST /api/auth/demo-login` (`api.demoLogin(email)`).

2. **Demo Accounts Exposed in Production (`auth.py`, `seed_database.py`)**
   - **Finding:** `GET /api/auth/demo-accounts` and `seed_database()` previously exposed/seeded demo accounts regardless of `APP_ENV`.
   - **Fix:**
     - `GET /api/auth/demo-accounts` returns `enabled: false, accounts: []` when `APP_ENV=production`.
     - `POST /api/auth/demo-login` returns `403 Forbidden` when `APP_ENV=production`.
     - `seed_database()` defaults `include_demo_users = (settings.app_env.lower() != "production")`, preventing demo accounts from being seeded in production databases.

3. **Placeholder `SECRET_KEY` Guard (`backend/app/config.py`)**
   - **Finding:** Production startup checked `len(secret_key) >= 16` but did not reject known example/placeholder values.
   - **Fix:** `Settings.effective_secret_key` now raises `RuntimeError` in `APP_ENV=production` if `SECRET_KEY` is missing, shorter than 16 chars, or matches known placeholder strings.

4. **Docker Compose Hardening (`docker-compose.yml`, `docker-compose.prod.yml`, `backend/app/config.py`)**
   - **Finding:** `docker-compose.yml` bound PostgreSQL to all interfaces (`5432:5432`) and allowed default dev DB credentials without a strict production override.
   - **Fix:**
     - Bound local PostgreSQL port to `127.0.0.1:5432:5432` in `docker-compose.yml` while preserving convenient local development.
     - Added `docker-compose.prod.yml` requiring explicit `POSTGRES_PASSWORD`, `SECRET_KEY`, `DATABASE_URL`, and `CORS_ORIGINS` (using Compose `:?` required-var checks) and resetting host-exposed DB ports.
     - Added `Settings.validate_production_database_credentials` in `backend/app/config.py` to reject `twiggy_dev_password` when `APP_ENV=production`.
     - Verified with `test_production_rejects_missing_or_placeholder_secret_key` in `backend/tests/test_security_and_images.py`.

## Verified Security Controls
- **Password Hashing:** `PBKDF2-HMAC-SHA256` with 260,000 iterations and per-user 16-byte random salt (`backend/app/security.py`).
- **JWT Validation:** HS256 signed tokens with `exp`, `iat`, `jti`, and `sub` claims; expired/invalid tokens return `401 Unauthorized`.
- **SQL Injection Protection:** All database queries use SQLAlchemy ORM parameterized queries.
- **CORS:** Wildcard `*` is explicitly stripped when `allow_credentials=True` (`Settings.cors_origin_list`).
- **Prompt Injection Defense:** Untrusted restaurant descriptions are scanned and sanitized (`detect_prompt_injection`, `sanitize_untrusted_text`), and verified by `test_agent_ignores_prompt_injection_restaurants`.
- **Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
- **Automated Security Tests:** Verified in `backend/tests/test_security_and_images.py` (`test_production_rejects_missing_or_placeholder_secret_key`, `test_demo_accounts_disabled_in_production`).
