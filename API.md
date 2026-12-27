# Twiggy Genie — API & MCP Reference

## Health & Metadata
- `GET /` — Service overview & MCP tool list
- `GET /health` — DB connectivity, restaurant count, Gemini & MCP status
- `GET /api/meta` — Cities, cuisines, categories, allergens, catalog counts

## Authentication
- `GET /api/auth/demo-accounts` — Public metadata for demo personas
- `POST /api/auth/register` — Create account & dietary profile
- `POST /api/auth/login` — Exchange email/password for Bearer JWT
- `GET /api/auth/me` — Current authenticated user + profile
- `PATCH /api/auth/profile` — Update diet, allergens, city, address, budget

## Restaurants & Dishes
- `GET /api/restaurants` — Filters: `query`, `city`, `cuisine`, `min_rating`, `price_band`, `open_only`, `sort_by`, `limit`, `offset`
- `GET /api/restaurants/{restaurant_id}` — Restaurant details, ETA, injection flags
- `GET /api/restaurants/{restaurant_id}/menu` — Menu with deterministic filters (`diet`, `jain_friendly`, `exclude_allergens`, `max_price`, `min_spice`, `max_eta_minutes`)
- `GET /api/dishes` — Cross-restaurant dish search with all deterministic filters

## Cart & Checkout (Bearer Auth Required)
- `GET /api/cart` — Persistent cart with totals, ETA, warnings, `cart_hash`
- `POST /api/cart/items` — Add item (`dish_id`, `quantity`, `replace_existing_restaurant`)
- `PATCH /api/cart/items/{item_id}` — Update quantity (`0` removes)
- `DELETE /api/cart/items/{item_id}` — Remove item
- `DELETE /api/cart` — Clear cart
- `PUT /api/cart/address` — Update delivery address & invalidate pending confirmations
- `POST /api/cart/validate` — Deterministic cart validation
- `POST /api/cart/prepare-checkout` — Issue snapshot-bound `confirmation_id`

## Orders & Simulator (Bearer Auth Required)
- `GET /api/orders` — User order history
- `POST /api/orders` — Place order (`confirmation_id`, `confirmed: true`, `reconfirm_high_value`, `idempotency_key`)
- `GET /api/orders/{order_id}` — Order details & timeline events
- `POST /api/orders/{order_id}/advance` — Advance simulated delivery status
- `POST /api/orders/{order_id}/cancel` — Cancel order (`Placed` or `Confirmed`)

## Genie AI Agent (Bearer Auth Required)
- `GET /api/agent/tools` — Available MCP tools & transport
- `POST /api/agent/chat` — Real SSE streaming turn (`session`, `stage`, `tool_call`, `tool_result`, `recommendations`, `confirmation`, `order`, `final`)
- `POST /api/agent/chat-sync` — Synchronous JSON turn (convenient for eval scripts)
- `GET /api/agent/sessions` & `GET /api/agent/sessions/{session_id}` — Conversation history
- `GET /api/agent/logs` — Persisted tool execution logs for current user

## Remote MCP Server (`/mcp/`, Streamable HTTP JSON-RPC)
| Tool | Auth | Purpose |
|---|---|---|
| `search_restaurants` | Public | Filter restaurants by city, cuisine, query, rating, price band, open status |
| `get_restaurant_details` | Public | Restaurant details, open status, coordinates, ETA, safety flags |
| `get_menu` | Public | Retrieve filtered menu for restaurant ID (e.g. `R001`) |
| `search_dishes` | Public | Cross-restaurant dish search with deterministic constraint checks |
| `get_cart` | Bearer JWT | Authenticated user's live cart, totals, ETA & warnings |
| `add_to_cart` | Bearer JWT | Add/update/remove dish (e.g. `D0001`) with closed-restaurant guard |
| `place_order` | Bearer JWT | Prepare confirmation preview (`confirmed=false`) or execute checkout (`confirmed=true`) |
| `get_order_status` | Bearer JWT | Track order lifecycle or list user's orders |
