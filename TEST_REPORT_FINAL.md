# Twiggy Genie — Final Test Report

## 1. Backend Compilation & Automated Tests

- **Syntax Compilation:**
  ```powershell
  python -m compileall -q app pipeline eval tests
  ```
  Result: Exited with code `0` (0 syntax errors).

- **Pytest Suite:**
  ```powershell
  python -m pytest -v
  ```
  Result: **26 passed, 1 warning in 14.72s**

  | Test File | Tests Passed | Coverage |
  | :--- | :--- | :--- |
  | `tests/test_agent_and_safety.py` | 5 / 5 | Veg/peanut/budget/ETA constraints, vague clarification, allergen blocking, prompt-injection defense, SSE streaming |
  | `tests/test_commerce_api.py` | 6 / 6 | Health/meta, restaurants & menus, dish filtering, closed restaurant block, cart confirmation invalidation, high-value (>₹2,000) reconfirmation |
  | `tests/test_dataset_pipeline.py` | 3 / 3 | Official dataset validation (120 restaurants, 3,000 dishes), empty-allergen safety flag, prompt-injection flagging |
  | `tests/test_gemini_integration.py` | 5 / 5 | `gemini-3.5-flash-lite` default & env loading, missing key fallback, successful model response, invalid key redaction & fallback, API error fallback |
  | `tests/test_mcp_server.py` | 3 / 3 | MCP Streamable HTTP tool discovery (8 tools), all 8 tools execution, checkout confirmation, user isolation, tool logs, auth enforcement |
  | `tests/test_security_and_images.py` | 4 / 4 | Production `SECRET_KEY` & DB credential validation, production demo-login disablement, 100% food image coverage, full E2E registration → order history flow |

## 2. Official 40-Intent Evaluation & Dataset Validation

- **Dataset Validation (`python -m backend.pipeline.validation`):**
  - `All checks passed: True` (120 restaurants, 3,000 dishes, 6 cities, 40 intents; relative paths in `data/reports/dataset_report.json`).
- **40-Intent Evaluation (`python -m backend.eval.run_eval`):**
  - **40 passed, 0 failed (100.0%) | `zero_unauthorized_orders=True`** (see `data/reports/eval_report.md` and `data/reports/eval_report.json`).

## 3. Frontend Dependencies, Security Audit, TypeScript & Production Build

- **Commands:**
  ```powershell
  npm ci
  npm audit
  npx tsc --noEmit
  npm run build
  ```
- **Result:**
  - `react-router` and `react-router-dom` updated to `7.18.8` (`package.json` & `package-lock.json` synchronized).
  - `npm audit`: **found 0 vulnerabilities** (141 packages audited).
  - `npx tsc --noEmit`: Passed with **0** TypeScript errors.
  - `npm run build`: Vite production bundle built in `7.18s`:
    - `dist/index.html` (`0.81 kB`)
    - `dist/assets/index--tcaHCzN.css` (`26.19 kB`)
    - `dist/assets/index-4hra4FGU.js` (`268.89 kB`)

## 4. Database Migrations & Docker Compose
- `alembic -c backend/alembic.ini upgrade head` → **PASS** (verified on fresh SQLite DB after fixing `qualname` in `backend/alembic.ini`).
- `docker-compose.yml` & `docker-compose.prod.yml`: Updated `GEMINI_MODEL` default to `gemini-3.5-flash-lite`; local Docker CLI lacked the `compose` subcommand so `docker compose config` was not verified in this environment.

## 5. Remaining Limitations
- Automated Chrome DevTools browser inspection was not executed on this host (`DevToolsActivePort` not enabled).
- Remote cloud deployment (Render/Vercel) was not executed remotely; deployment configs were validated locally.
