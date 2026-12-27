# Twiggy Genie (`Twiggy-Genie-v10.1`) — System Architecture

## High-Level Architecture

```mermaid
flowchart LR
    U[User Browser] -->|HTTPS / REST / SSE| FE[React + Vite + Tailwind Frontend]
    FE -->|/api/*| API[FastAPI Commerce & Agent API]
    MCPClient[External MCP Client] -->|Streamable HTTP + Bearer JWT| MCP[/mcp Remote FastMCP Server/]
    API --> Agent[Genie AI Agent\nGemini + Deterministic Guard]
    Agent -->|8 MCP Tool Dispatch| Core[Shared Transactional Commerce Service]
    MCP -->|8 MCP Tools| Core
    Core --> ETA[ETA Engine\nHaversine + Urban Model]
    Core --> Constraints[Deterministic Constraint Validator]
    Core --> DB[(PostgreSQL / SQLite\nSQLAlchemy ORM)]
    Clean[data/clean/\nValidated v1 Dataset] -->|Idempotent Seed| DB
```

## Components

### 1. Dataset Pipeline (`backend/pipeline/`)
- Reads strictly from `data/raw/twiggy_genie_v1/`.
- Validates CSV-vs-JSON parity, ID formats (`R001`–`R120`, `D0001`–`D3000`), 25 dishes/restaurant, 6 cities, and diet/allergen integrity.
- Flags empty allergens (`875` dishes) as `allergens_listed=false` / `allergen_status="none_listed"`.
- Detects and sanitizes **8 prompt-injection restaurant descriptions** into `description` while retaining `description_raw` for security testing.
- Emits `data/clean/*.{json,csv}` and validation reports under `data/reports/`.

### 2. Shared Commerce Layer (`backend/app/services/commerce.py`)
Single source of truth used by both FastAPI REST endpoints and the Remote MCP server:
- Restaurant discovery, details, availability checks (`is_open`).
- Menu and cross-restaurant dish discovery with deterministic filters.
- Persistent per-user carts with single-restaurant enforcement.
- SHA-256 cart-hash bound `ConfirmationRecord` tokens (15-min TTL, single-use, auto-invalidated on any cart/address mutation).
- High-value reconfirmation gate (`total > ₹2,000`).
- Transactional checkout with idempotency key deduplication and rollback safety.
- Simulated delivery status lifecycle (`Placed → Confirmed → Preparing → Ready for pickup → Out for delivery → Delivered` or `Cancelled`).

### 3. Remote MCP Server (`backend/app/services/mcp_server.py`)
Mounted directly at `/mcp` via official Python `mcp` SDK (`FastMCP.streamable_http_app()`):
- Transport: Streamable HTTP (`stateless_http=True`, `json_response=True`), reachable at both `/mcp` and `/mcp/`.
- DNS rebinding protection remains enabled (`MCP_ENABLE_DNS_REBINDING_PROTECTION=true`), automatically allowing `RENDER_EXTERNAL_HOSTNAME`, `RENDER_EXTERNAL_URL`, `MCP_PUBLIC_URL`, and `CORS_ORIGINS` alongside configured `MCP_ALLOWED_HOSTS` and `MCP_ALLOWED_ORIGINS`.
- 8 tools: `search_restaurants`, `get_restaurant_details`, `get_menu`, `search_dishes`, `get_cart`, `add_to_cart`, `place_order`, `get_order_status`.
- Logs every tool invocation to `tool_execution_logs` with redacted arguments and latency.

### 4. Genie AI Agent & Gemini Integration (`backend/app/services/agent.py`)
Bounded execution loop emitting real SSE frames:
`session → stage → tool_call → tool_result → recommendations / cart / confirmation / order → final`
- **Gemini (`GEMINI_MODEL=gemini-3.5-flash-lite`)**: When `GEMINI_API_KEY` is configured, `_safe_gemini_extract` parses natural-language constraints (dish query, budget, allergens) as JSON and `_safe_gemini_compose` composes natural-language replies grounded strictly in verified MCP backend tool outputs.
- **Deterministic Fallback & Diagnostics**: When `GEMINI_API_KEY` is unset or a Gemini API call fails, the agent logs a key-redacted warning (`[REDACTED]`), records status in `gemini` diagnostics (`ok`, `fallback`, or `error_fallback`), and falls back cleanly to the deterministic MCP orchestrator without inventing restaurants, prices, or order confirmations.

### 5. Authentication & Per-User Isolation (`backend/app/security.py`, `backend/app/routers/auth.py`)
- Passwords are hashed with PBKDF2-HMAC-SHA256 (`100,000` iterations + per-user salt).
- JWT (`HS256`) tokens bind `user_id`, `email`, and `role`; `APP_ENV=production` enforces a non-placeholder `SECRET_KEY` (min 16 chars) and disables demo accounts/demo login.
- Both REST routes and protected MCP tools (`get_cart`, `add_to_cart`, `place_order`, `get_order_status`) derive `user_id` exclusively from the verified JWT, guaranteeing strict per-user cart, session, and order isolation.

### 6. Relational Database Schema
Tables: `users`, `user_profiles`, `restaurants`, `dishes`, `carts`, `cart_items`, `confirmation_records`, `orders`, `order_items`, `order_status_events`, `conversation_sessions`, `conversation_messages`, `tool_execution_logs`.

### 7. Main Design Decisions & Trade-Offs
- **Shared Commerce Service + Real MCP Dispatch**: The AI agent executes tools over the actual Streamable HTTP `/mcp` protocol (`mcp_client.py`) rather than bypassing MCP, ensuring parity with external MCP clients at a minor local HTTP overhead.
- **Deterministic Safety Gates**: Diet, allergen (`none_listed` transparency), budget (complete total incl. 5% GST + ₹29 delivery fee, free ≥ ₹499), and >₹2,000 reconfirmation are enforced in backend code so LLM hallucinations cannot place unsafe or unauthorized orders.
- **SQLite Dev / PostgreSQL Prod**: SQLite enables zero-setup local runs and isolated `pytest` runs, while PostgreSQL + Alembic handle production concurrency.
- **Simulated ETA & Order Tracking**: Haversine ETA and order status transitions are deterministic simulations clearly disclosed to users.

## Order Safety Flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as Genie Agent / UI
    participant C as Commerce Backend
    participant DB as Database

    U->>A: Request order / checkout
    A->>C: place_order(confirmed=false)
    C->>DB: Create ConfirmationRecord (cart_hash, TTL=15m)
    C-->>A: confirmation_id + snapshot + warnings
    A-->>U: Show summary + "Would you like me to place this order?"
    Note over A,U: If total > ₹2,000, require explicit total reconfirmation
    U->>A: Explicit confirmation
    A->>C: place_order(confirmed=true, confirmation_id, reconfirm_high_value)
    C->>DB: Verify hash, expiry, user, open status -> Insert Order + Clear Cart
    C-->>A: Order ID (Placed, simulated tracking)
```
