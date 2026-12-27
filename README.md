# 🍽️ Twiggy Genie — AI-Powered Food Ordering Platform

**AccioJob India AI Open 2026 · Round 2 · AI Engineer (Build)**

**Discover. Ask. Choose. Order.**

- **GitHub Repository:** https://github.com/padmapriyadev123/Twiggy-Genie
- **Live Frontend (Vercel):** https://twiggy-genie-frontend-beta.vercel.app/orders
- **Live Backend (Render):** https://twiggy-genie-api-k16r.onrender.com
- **API Documentation:** https://twiggy-genie-api-k16r.onrender.com/docs
- **Backend Health Check:** https://twiggy-genie-api-k16r.onrender.com/health
- **MCP Endpoint:** https://twiggy-genie-api-k16r.onrender.com/mcp

Twiggy Genie is a full-stack, AI-powered restaurant discovery and food-ordering platform built using the official cleaned **`twiggy_genie_v1`** dataset, containing 120 restaurants, 3,000 dishes, 6 cities, and 40 evaluation intents.

The platform combines restaurant discovery, menu exploration, conversational AI, cart management, order placement, and order tracking in one application.

It integrates three cohesive systems:

1. **Twiggy Commerce API:** FastAPI, SQLAlchemy, PostgreSQL/SQLite, and Alembic.
2. **Remote Twiggy Genie MCP Server:** Official Python MCP SDK, Streamable HTTP transport, and 8 tools.
3. **Twiggy Genie Web App and AI Agent:** React, Vite, TypeScript, Tailwind CSS, and Server-Sent Events (SSE) for live tool tracing.

---

## 🚀 Key Features

### 1. Official Dataset Pipeline

- Deterministic, repeatable, and idempotent cleaning and validation using the official `twiggy_genie_v1` dataset.
- Preserves official restaurant IDs (`R001`–`R120`) and dish IDs (`D0001`–`D3000`).
- Preserves missing allergen information instead of incorrectly treating dishes as allergen-free.
- Represents 875 dishes with no listed allergens using `allergens: []`, `allergens_listed: false`, and `allergen_status: "none_listed"`.
- Detects and sanitizes 8 prompt-injection restaurant descriptions for display while retaining raw descriptions for security testing.
- Preserves official `spice_level` and `price_band` values.

### 2. Deterministic Commerce and Safety Engine

- Enforces single-restaurant cart rules.
- Validates restaurant availability before ordering.
- Enforces quantity limits from 1 to 50.
- Uses Haversine distance calculations for estimated delivery time.
- Includes transparent delivery-time assumptions and demo city-center fallback.
- Implements cryptographic cart-hash confirmation.
- Uses 15-minute expiry and single-use order confirmation tokens.
- Supports idempotent order placement.
- Requires explicit total reconfirmation for orders above ₹2,000.
- Provides simulated order lifecycle tracking:

`Placed → Confirmed → Preparing → Ready for pickup → Out for delivery → Delivered`

Cancellation is supported for eligible early order states.

### 3. Remote MCP Server

Built using the official Python MCP SDK with FastMCP and Streamable HTTP transport.

The server exposes 8 tools:

| Tool | Description |
|---|---|
| `search_restaurants` | Search restaurants |
| `get_restaurant_details` | Retrieve restaurant information |
| `get_menu` | Retrieve restaurant menus |
| `search_dishes` | Search dishes |
| `get_cart` | Retrieve the current user's cart |
| `add_to_cart` | Add dishes to the cart |
| `place_order` | Place a confirmed order |
| `get_order_status` | Retrieve order status |

Protected tools enforce Bearer JWT authentication and per-user isolation.

### 4. Genie AI Agent and SSE Streaming

- Integrates Google Gemini using `GEMINI_API_KEY`.
- Default model: `gemini-3.5-flash-lite`.
- Provides deterministic MCP orchestration fallback when Gemini is unavailable.
- Supports multi-turn conversational constraint tracking.
- Handles ambiguity clarification and restaurant/dish recommendations.
- Applies allergen conflict checks and prompt-injection defenses.
- Uses real Server-Sent Events through `/api/agent/chat`.
- Exposes agent stages, MCP tool calls, arguments, results, recommendations, and order state.

### 5. Premium Web Application

The React frontend includes:

- Home page
- Restaurant discovery
- Restaurant menus
- Cross-restaurant dish explorer
- Genie AI conversational assistant
- Live cart
- Order tracking simulator
- Responsive application interface

The interface uses a warm cream editorial design with Fraunces and Plus Jakarta Sans typography.

---

## 🏗️ Project Architecture

```text
Twiggy Genie
│
├── React + Vite Frontend
│       │
│       ├── Restaurant Discovery
│       ├── Menu Exploration
│       ├── Genie AI Chat
│       ├── Cart Management
│       └── Order Tracking
│
├── FastAPI Backend
│       │
│       ├── Authentication
│       ├── Restaurant APIs
│       ├── Dish APIs
│       ├── Cart APIs
│       ├── Order APIs
│       └── AI Agent APIs
│
├── Gemini AI Integration
│       │
│       └── Conversational Intelligence
│
├── Remote MCP Server
│       │
│       └── 8 Application Tools
│
└── Database
        │
        ├── Restaurants
        ├── Dishes
        ├── Users
        ├── Carts
        └── Orders
```

---

## 📁 Project Structure

```text
Twiggy-Genie/
│
├── data/
│   ├── raw/twiggy_genie_v1/
│   ├── clean/
│   └── reports/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── services/
│   │   └── routers/
│   │
│   ├── pipeline/
│   ├── alembic/
│   ├── eval/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── context/
│   │   └── lib/
│   ├── vercel.json
│   └── package.json
│
├── docker-compose.yml
├── render.yaml
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
├── SECURITY.md
├── API.md
└── README.md
```

---

## ⚙️ Quick Start — Local Development

### Prerequisites

- Python 3.12+
- Node.js 20+
- npm
- Git
- PostgreSQL (optional for local development)

### 1. Clone the Repository

```bash
git clone https://github.com/padmapriyadev123/Twiggy-Genie.git

cd Twiggy-Genie
```

### 2. Environment Setup

```bash
cp .env.example .env
```

On Windows PowerShell, you can also copy the file using:

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables in `.env`, including a secure `SECRET_KEY`, database settings, and optionally `GEMINI_API_KEY`.

Never commit `.env` or expose API keys and secrets.

### 3. Backend Setup

```bash
python -m venv backend/.venv
```

Windows PowerShell:

```powershell
.\backend\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r backend/requirements.txt
```

Run dataset validation:

```bash
python -m backend.pipeline.validation
```

Seed the database:

```bash
python -m backend.pipeline.seed_database
```

Start the backend:

```bash
uvicorn backend.app.main:app --reload --port 8000
```

Local backend URLs:

- Swagger: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`
- MCP: `http://localhost:8000/mcp/`

### 4. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open:

`http://localhost:5173`

The Vite development server proxies API, MCP, and health requests to the local backend as configured.

### 5. Docker Compose

To run the configured full-stack environment:

```bash
docker compose up --build
```

---

## 🧪 Testing and Evaluation

Run the automated backend test suite:

```bash
python -m pytest backend/tests -v
```

Run the official 40-intent evaluation:

```bash
python -m backend.eval.run_eval
```

Generated reports:

- `data/reports/dataset_validation_report.md`
- `data/reports/dataset_report.json`
- `data/reports/eval_report.md`
- `data/reports/eval_report.json`

The recorded final test report documents the automated tests, dataset validation, evaluation results, frontend build, and known environment-specific verification limitations.

---

## 🔌 MCP Client Connection

Connect a compatible Streamable HTTP MCP client to:

```text
https://twiggy-genie-api-k16r.onrender.com/mcp
```

Available tools:

**Public tools:**
- `search_restaurants`
- `get_restaurant_details`
- `get_menu`
- `search_dishes`

**Protected tools:**
- `get_cart`
- `add_to_cart`
- `place_order`
- `get_order_status`

Protected operations require a valid Bearer JWT obtained through the authentication API.

---

## 🌐 Live Deployment

Twiggy Genie is deployed using Vercel for the frontend and Render for the backend.

| Component | Deployment |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | Configured database backend |
| AI Integration | Google Gemini |
| MCP Transport | Streamable HTTP |

### Live Application Links

- **Frontend:** https://twiggy-genie-frontend-beta.vercel.app/orders
- **Backend:** https://twiggy-genie-api-k16r.onrender.com
- **API Documentation:** https://twiggy-genie-api-k16r.onrender.com/docs
- **Health Check:** https://twiggy-genie-api-k16r.onrender.com/health
- **MCP Endpoint:** https://twiggy-genie-api-k16r.onrender.com/mcp

### Deployment Configuration

**Frontend — Vercel**

- Root directory: `frontend`
- Build configuration: defined in `frontend/package.json`
- SPA routing: configured through `frontend/vercel.json`
- Backend API URL: configured through `VITE_API_URL`

**Backend — Render**

- Deployment configuration: `render.yaml`
- Application framework: FastAPI
- Health endpoint: `/health`
- MCP endpoint: `/mcp`

Production environment variables and database configuration must be maintained securely through the hosting providers.

---

## 👤 Demo Evaluation Accounts

The following demo personas are intended for local development.

Demo login is available through the UI Sign-In modal using `POST /api/auth/demo-login` when `APP_ENV=development`.

Demo accounts are automatically disabled when `APP_ENV=production`.

| Email | Persona | City | Diet |
|---|---|---|---|
| `demo@twiggygenie.ai` | Aarav Sharma | Bengaluru | Vegetarian |
| `jain@twiggygenie.ai` | Meera Mehta | Mumbai | Jain |
| `foodie@twiggygenie.ai` | Rohan Iyer | Chennai | Non-vegetarian |

---

## ⚠️ Known Limitations

### Simulated Delivery Tracking

Delivery time estimates use Haversine distance, an urban winding factor, an assumed average speed of 22 km/h, and a 4-minute dispatch buffer.

Order lifecycle transitions are simulated and are not connected to a real courier fleet.

### Allergen Data Completeness

875 official dishes have no allergens listed in the source dataset.

Missing allergen metadata is never treated as an independent guarantee that a dish is allergen-free.

### Gemini AI Availability

When `GEMINI_API_KEY` is not configured, Genie uses deterministic MCP orchestration as a fallback.

When configured, Gemini provides natural-language understanding and response composition grounded in verified backend tool outputs.

### External Service Dependencies

The live application depends on its hosting providers, database availability, network connectivity, and configured external AI services.

---

## 🔐 Security

Security measures include:

- Password hashing using PBKDF2.
- JWT-based authentication.
- Protected MCP tools.
- Per-user data isolation.
- Cart confirmation validation.
- Single-use order confirmation tokens.
- Prompt-injection detection and defense.
- Allergen safety checks.
- Environment-based secret management.

See [SECURITY.md](SECURITY.md) and [ARCHITECTURE.md](ARCHITECTURE.md) for additional details.

---

## 📚 Documentation

- [Architecture](ARCHITECTURE.md)
- [Security](SECURITY.md)
- [API Documentation](API.md)
- [Live Swagger Documentation](https://twiggy-genie-api-k16r.onrender.com/docs)

---

## 👩‍💻 Developer

**Padmapriya K V**

GitHub: https://github.com/padmapriyadev123

---

**Twiggy Genie — Discover. Ask. Choose. Order.**
