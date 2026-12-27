# Twiggy Genie (`Twiggy-Genie-v10.1`) — AI-Powered Food Ordering Platform
**AccioJob India AI Open 2026 · Round 2 · AI Engineer (Build)**

- **GitHub Repository:** `https://github.com/padmapriyadev123/Twiggy-Genie` *(pending initial push)*
- **Live Backend (Render):** *Not yet deployed — deploy via `render.yaml`*
- **Live Frontend (Vercel):** *Not yet deployed — deploy `frontend/` via Vercel*

Twiggy Genie is a full-stack, production-oriented AI food-ordering platform built strictly from the official cleaned **`twiggy_genie_v1`** dataset (120 restaurants, 3,000 dishes, 6 cities, 40 evaluation intents).

It integrates three cohesive systems:
1. **Twiggy Commerce API** (FastAPI + SQLAlchemy + PostgreSQL/SQLite + Alembic)
2. **Remote Twiggy Genie MCP Server** (Official Python MCP SDK, Streamable HTTP at `/mcp`, 8 authenticated tools)
3. **Twiggy Genie Web App & Streaming AI Agent** (React + Vite + TypeScript + Tailwind CSS + real SSE tool tracing)

---

## Key Features

- **Cleaned Official Dataset Pipeline** (`backend/pipeline/`):
  - Deterministic, repeatable, idempotent cleaning & validation strictly from the official `twiggy_genie_v1` archive.
  - Official IDs preserved (`R001`–`R120`, `D0001`–`D3000`).
  - Empty allergen fields (**875 dishes**) preserved as `allergens: []` with `allergens_listed: false`, `allergen_status: "none_listed"` — **never falsely labeled guaranteed allergen-free**.
  - **8 prompt-injection restaurant descriptions** detected, flagged, and sanitized for display (`description`), while raw originals remain in `description_raw` for security testing.
  - `spice_level` spans `0..5` (430 mild/sweet dishes use `0`) and `price_band` spans `1..3` in the official v1 data.
- **Deterministic Commerce & Safety Engine**:
  - Single-restaurant cart enforcement, open-restaurant validation (9 closed restaurants blocked), quantity checks (`1..50`).
  - Haversine ETA engine (`ETA = prep_minutes + dispatch (4m) + road_distance_km / 22 km/h × 60`) with transparent assumptions disclosure and demo city-center fallback.
  - Cryptographic cart-hash confirmation binding, 15-minute expiry, single-use tokens, idempotent order placement, and **explicit total reconfirmation above ₹2,000**.
  - Order lifecycle simulator: `Placed → Confirmed → Preparing → Ready for pickup → Out for delivery → Delivered` (plus cancellation for `Placed`/`Confirmed`). Clearly disclosed as simulated tracking.
- **Genuine Remote MCP Server (`/mcp`)**:
  - Built with official `mcp` Python SDK (`FastMCP`, Streamable HTTP transport, `stateless_http=True`, `json_response=True`).
  - Exposes 8 documented tools: `search_restaurants`, `get_restaurant_details`, `get_menu`, `search_dishes`, `get_cart`, `add_to_cart`, `place_order`, `get_order_status`.
  - Protected tools enforce Bearer JWT authentication and strict per-user isolation.
- **Genie AI Agent & Real SSE Streaming**:
  - Optional Gemini API enhancement (`GEMINI_API_KEY`, default `gemini-3.5-flash-lite`) with reliable deterministic MCP orchestration fallback and safe key-free diagnostics.
  - Structured multi-turn constraint tracking, ambiguity clarification, allergen conflict refusal with safe alternatives, and layered prompt-injection defense.
  - Real Server-Sent Events (`/api/agent/chat`) exposing stages, MCP tool calls, arguments, results, recommendations, and order state.
- **Premium Editorial Frontend**:
  - Warm cream aesthetic (`Fraunces` + `Plus Jakarta Sans`), Home, Restaurant Discovery, Menu, Cross-Restaurant Dish Explorer, Split-Screen Genie AI Chat + Live Cart, and Order Tracking Simulator.

---

## Project Structure

```
twiggy-genie/
├── data/
│   ├── raw/twiggy_genie_v1/     # Unmodified official archive files
│   ├── clean/                   # Cleaned & enriched CSV/JSON used by DB seeder
│   └── reports/                 # dataset_report.json, dataset_validation_report.md, eval_report.*
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI + mounted Streamable HTTP MCP at /mcp
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # PostgreSQL (prod) / SQLite (local/test) engine
│   │   ├── models.py            # Relational SQLAlchemy schema
│   │   ├── schemas.py           # Pydantic v2 schemas
│   │   ├── security.py          # PBKDF2 hashing, JWT, rate limiter, injection guard
│   │   ├── services/            # commerce, eta_service, constraints, mcp_server, agent, food_images
│   │   └── routers/             # auth, restaurants, dishes, cart, orders, agent
│   ├── pipeline/                # preprocessing.py, validation.py, seed_database.py
│   ├── alembic/                 # Migration scaffolding
│   ├── eval/run_eval.py         # 40-intent official evaluation runner
│   ├── tests/                   # pytest suite (dataset, commerce, MCP, agent/safety)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/               # HomePage, DiscoverPage, MenuPage, DishesPage, GeniePage, OrdersPage
│   │   ├── components/          # Navbar, AuthModal, RestaurantCard, DishCard, CartDrawer, Footer
│   │   ├── context/AppContext.tsx
│   │   └── lib/                 # Typed REST + SSE client, TypeScript interfaces
│   ├── vercel.json
│   └── package.json
├── docker-compose.yml
├── render.yaml
├── .env.example
├── ARCHITECTURE.md
├── SECURITY.md
└── API.md
```

---

## Quick Start (Local Development)

### 1. Environment Setup
```bash
cp .env.example .env
# Edit .env to set SECRET_KEY and optionally GEMINI_API_KEY and DATABASE_URL
```

### 2. Backend Setup, Dataset Cleaning & Seeding
```bash
python -m venv backend/.venv
# Windows PowerShell:
.\backend\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source backend/.venv/bin/activate

pip install -r backend/requirements.txt

# Run preprocessing + validation on the official dataset
python -m backend.pipeline.validation

# Seed database strictly from data/clean/
python -m backend.pipeline.seed_database

# Start FastAPI + Remote MCP Server (/mcp)
uvicorn backend.app.main:app --reload --port 8000
```

- Swagger API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`
- Remote MCP endpoint (Streamable HTTP): `http://localhost:8000/mcp/`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api`, `/mcp`, and `/health` to `http://127.0.0.1:8000`.

### 4. Docker Compose (Full Stack with PostgreSQL)
```bash
docker compose up --build
```

---

## Demo Evaluation Accounts (Development Only)

In local development (`APP_ENV=development`), 3 demo personas are seeded and available via the UI Sign-In modal (`POST /api/auth/demo-login`). Demo accounts and demo login are **automatically disabled** when `APP_ENV=production`.

| Email | Persona | City | Diet | Excluded Allergens |
|---|---|---|---|---|
| `demo@twiggygenie.ai` | Aarav Sharma | Bengaluru | `veg` | `peanut` |
| `jain@twiggygenie.ai` | Meera Mehta | Mumbai | `jain` | `gluten` |
| `foodie@twiggygenie.ai` | Rohan Iyer | Chennai | `nonveg` | `shellfish` |

---

## Testing & Official 40-Intent Evaluation

```bash
# Run automated pytest suite (dataset, commerce API, remote MCP, agent & injection safety)
python -m pytest backend/tests -v

# Run all 40 official evaluation intents end-to-end
python -m backend.eval.run_eval
```
Reports are generated at:
- `data/reports/dataset_validation_report.md`
- `data/reports/dataset_report.json`
- `data/reports/eval_report.md`
- `data/reports/eval_report.json`

---

## MCP Client Connection

Connect any Streamable HTTP MCP client to `<BACKEND_URL>/mcp/`:
- Discovery (`tools/list`): returns all 8 tool definitions and JSON schemas.
- Public tools: `search_restaurants`, `get_restaurant_details`, `get_menu`, `search_dishes`.
- Protected tools (require `Authorization: Bearer <jwt>` from `POST /api/auth/login`): `get_cart`, `add_to_cart`, `place_order`, `get_order_status`.

---

## Deployment

### Backend + PostgreSQL (Render)
1. Push repository to GitHub (ensure `.env` and `*.db` are ignored).
2. In Render, choose **New → Blueprint** and select `render.yaml`.
3. Set `GEMINI_API_KEY` (optional) and `CORS_ORIGINS` (your Vercel URL, e.g. `https://twiggy-genie.vercel.app`).
4. Health check runs automatically at `/health`; MCP is live at `https://<your-api>.onrender.com/mcp/`.

### Frontend (Vercel)
1. Import the repository with Root Directory set to `frontend`.
2. Add environment variable `VITE_API_URL=https://<your-api>.onrender.com`.
3. Deploy! (`frontend/vercel.json` handles SPA routing.)

---

## Known Limitations

- **Simulated ETA & Delivery Tracking**: Travel times use Haversine distance × 1.30 urban winding factor at 22 km/h + 4 min dispatch buffer; order lifecycle transitions are simulated rather than connected to a real courier fleet.
- **Allergen Data Completeness**: 875 official dishes have no allergens listed (`none_listed`). The app never treats missing allergen metadata as an independent allergen-free guarantee.
- **LLM Mode**: When `GEMINI_API_KEY` is unset, Genie uses its deterministic MCP orchestrator to ensure 100% reproducible safety checks and offline evaluation. Setting `GEMINI_API_KEY` enables Gemini NLU refinement and natural-language response composition grounded strictly in verified backend tool outputs.
- **Live Cloud Deployment**: Deployment manifests (`render.yaml`, `Dockerfile`, `vercel.json`, `docker-compose.yml`) are ready and tested locally; live hosting requires connecting your own Render/Vercel accounts and environment secrets.
