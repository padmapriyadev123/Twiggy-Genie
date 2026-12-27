"""Tests for Commerce API, auth, user isolation, closed restaurants, confirmations, orders, and simulator."""

from __future__ import annotations

from backend.tests.conftest import auth_headers


def test_health_and_meta(client):
    h = client.get("/health")
    assert h.status_code == 200
    data = h.json()
    assert data["status"] == "healthy"
    assert data["restaurants_seeded"] == 120
    assert data["mcp_tool_count"] == 8

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert set(meta.json()["cities"]) == {"Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"}
    assert meta.json()["counts"]["dishes"] == 3000


def test_restaurant_and_menu_endpoints(client):
    r = client.get("/api/restaurants", params={"city": "Bengaluru", "open_only": True})
    assert r.status_code == 200
    assert all(item["city"] == "Bengaluru" and item["is_open"] for item in r.json()["items"])

    menu = client.get("/api/restaurants/R001/menu", params={"diet": "veg", "exclude_allergens": "peanut"})
    assert menu.status_code == 200
    assert menu.json()["restaurant"]["id"] == "R001"
    for dish in menu.json()["dishes"]:
        assert dish["veg_type"] == "veg"
        assert "peanut" not in dish["allergens"]


def test_dish_filtering_constraints(client):
    res = client.get(
        "/api/dishes",
        params={"city": "Bengaluru", "diet": "veg", "exclude_allergens": "peanut", "max_price": 300, "min_spice": 3},
    )
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) > 0
    for d in items:
        assert d["restaurant_city"] == "Bengaluru"
        assert d["restaurant_is_open"] is True
        assert d["veg_type"] == "veg"
        assert "peanut" not in d["allergens"]
        assert d["price"] <= 300
        assert d["spice_level"] >= 3


def test_closed_restaurant_blocks_cart(client):
    hdrs = auth_headers(client, "demo@twiggygenie.ai", "TwiggyDemo2026!")
    # R013 is closed in the official dataset
    closed_menu = client.get("/api/restaurants/R013/menu")
    assert closed_menu.status_code == 200
    assert closed_menu.json()["restaurant"]["is_open"] is False
    dish_id = closed_menu.json()["dishes"][0]["id"]

    add = client.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1}, headers=hdrs)
    assert add.status_code == 400
    assert "closed" in add.json()["detail"]["message"].lower()


def test_cart_confirmation_invalidation_and_order_lifecycle(client):
    hdrs = auth_headers(client, "demo@twiggygenie.ai", "TwiggyDemo2026!")
    client.delete("/api/cart", headers=hdrs)

    # Unauthenticated cart access rejected
    assert client.get("/api/cart").status_code == 401

    # Add D0001 from open R001
    added = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=hdrs)
    assert added.status_code == 200
    assert added.json()["items"][0]["dish_id"] == "D0001"

    # Prepare confirmation
    prep = client.post("/api/cart/prepare-checkout", json={}, headers=hdrs)
    assert prep.status_code == 200
    cid = prep.json()["confirmation_id"]

    # Modifying cart MUST invalidate previous confirmation!
    client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=hdrs)
    bad = client.post("/api/orders", json={"confirmation_id": cid, "confirmed": True}, headers=hdrs)
    assert bad.status_code in (409, 400)

    # Fresh confirmation + confirmed=False rejected
    prep2 = client.post("/api/cart/prepare-checkout", json={}, headers=hdrs)
    cid2 = prep2.json()["confirmation_id"]
    refused = client.post("/api/orders", json={"confirmation_id": cid2, "confirmed": False}, headers=hdrs)
    assert refused.status_code == 400

    # Valid order placement
    placed = client.post("/api/orders", json={"confirmation_id": cid2, "confirmed": True}, headers=hdrs)
    assert placed.status_code == 201
    order = placed.json()
    assert order["id"].startswith("ORD-")
    assert order["status"] == "Placed"

    # Duplicate submission with same idempotency_key returns existing order
    dup = client.post(
        "/api/orders",
        json={"confirmation_id": cid2, "confirmed": True, "idempotency_key": cid2},
        headers=hdrs,
    )
    assert dup.status_code == 201
    assert dup.json()["id"] == order["id"]
    assert dup.json().get("deduplicated") is True

    # Cross-user isolation: another user CANNOT access this order
    other_hdrs = auth_headers(client, "jain@twiggygenie.ai", "TwiggyDemo2026!")
    assert client.get(f"/api/orders/{order['id']}", headers=other_hdrs).status_code == 404

    # Simulated delivery lifecycle
    expected_steps = ["Confirmed", "Preparing", "Ready for pickup", "Out for delivery", "Delivered"]
    for step in expected_steps:
        adv = client.post(f"/api/orders/{order['id']}/advance", headers=hdrs)
        assert adv.status_code == 200
        assert adv.json()["status"] == step


def test_high_value_order_requires_reconfirmation(client):
    hdrs = auth_headers(client, "foodie@twiggygenie.ai", "TwiggyDemo2026!")
    client.delete("/api/cart", headers=hdrs)

    # Add 10 x D0001 (₹343 each = ₹3,430 subtotal > ₹2,000)
    add = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 10}, headers=hdrs)
    assert add.status_code == 200
    assert add.json()["requires_high_value_reconfirm"] is True

    prep = client.post("/api/cart/prepare-checkout", json={}, headers=hdrs)
    cid = prep.json()["confirmation_id"]
    assert prep.json()["requires_high_value_reconfirm"] is True

    # Without reconfirm_high_value -> blocked!
    blocked = client.post("/api/orders", json={"confirmation_id": cid, "confirmed": True, "reconfirm_high_value": False}, headers=hdrs)
    assert blocked.status_code == 400
    assert blocked.json()["detail"]["code"] == "HIGH_VALUE_RECONFIRM_REQUIRED"

    # With reconfirm_high_value=True -> succeeds!
    ok = client.post("/api/orders", json={"confirmation_id": cid, "confirmed": True, "reconfirm_high_value": True}, headers=hdrs)
    assert ok.status_code == 201
    assert ok.json()["total"] > 2000
