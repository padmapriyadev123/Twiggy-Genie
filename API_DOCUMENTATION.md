# Twiggy Genie — API & MCP Documentation

Base REST prefix: `/api` | MCP Streamable HTTP endpoint: `/mcp`

## Health & Metadata
- `GET /` — API metadata & available MCP tools
- `GET /health` — Database connectivity, restaurant count, Gemini config status, MCP tool count
- `GET /api/meta` — Supported cities, cuisines, dish categories, allergens, and catalog counts

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a customer account with dietary/allergen preferences; returns JWT
- `POST /api/auth/login` — Email + password login; returns JWT
- `GET /api/auth/demo-accounts` — Returns demo personas in `development`/`test` only (`enabled: false` in `production`)
- `POST /api/auth/demo-login` — One-click demo persona login (`403 Forbidden` in `production`)
- `GET /api/auth/me` — Authenticated user profile (requires `Authorization: Bearer <token>`)
- `PATCH /api/auth/profile` — Update diet, allergens, city, default address, budget, or spice preference

## Restaurants & Dishes
- `GET /api/restaurants` — Filter by `query`, `city`, `cuisine`, `min_rating`, `price_band`, `open_only`, `sort_by`
- `GET /api/restaurants/{restaurant_id}` — Restaurant details, simulated ETA, and prompt-injection sanitization flags
- `GET /api/restaurants/{restaurant_id}/menu` — Restaurant menu with deterministic `diet`, `jain_friendly`, `exclude_allergens`, `max_price`, `min_spice` filters
- `GET /api/dishes` — Cross-restaurant dish search with `query`, `city`, `cuisine`, `diet`, `exclude_allergens`, `max_price`, `max_eta_minutes`, `min_spice`, `sort_by`

## Cart & Checkout (`/api/cart`, `/api/orders`) — Authenticated
- `GET /api/cart` — Current user's cart with subtotal, 5% GST, delivery fee (₹29, free ≥ ₹499), and safety checks
- `POST /api/cart/items` — Add dish (`dish_id`, `quantity`, `replace_existing_restaurant`)
- `PATCH /api/cart/items/{item_id}` — Update item quantity (`0` removes item)
- `DELETE /api/cart/items/{item_id}` / `DELETE /api/cart` — Remove item or clear cart
- `PUT /api/cart/address` — Set delivery address & coordinates
- `POST /api/cart/validate` — Validate cart eligibility and high-value (>₹2,000) flag
- `POST /api/cart/prepare-checkout` — Generate server-side `confirmation_id` (15-min TTL)
- `POST /api/orders` — Place order (`confirmation_id`, `confirmed: true`, `reconfirm_high_value`)
- `GET /api/orders` / `GET /api/orders/{order_id}` — Order history & details
- `POST /api/orders/{order_id}/advance` / `POST /api/orders/{order_id}/cancel` — Advance simulated status or cancel order

## Genie AI Agent (`/api/agent`) & MCP (`/mcp`)
- `GET /api/agent/tools` — Lists the 8 MCP tools
- `POST /api/agent/chat` — SSE streaming agent turn (`session`, `stage`, `tool_call`, `tool_result`, `recommendations`, `confirmation`, `order`, `final`)
- `POST /api/agent/chat-sync` — Synchronous JSON agent turn
- `GET /api/agent/sessions` / `GET /api/agent/sessions/{session_id}` — Saved conversation sessions
- `GET /api/agent/logs` — Tool execution trace logs
- **8 MCP Tools (`/mcp`):** `search_restaurants`, `get_restaurant_details`, `get_menu`, `search_dishes`, `get_cart`, `add_to_cart`, `place_order`, `get_order_status`
