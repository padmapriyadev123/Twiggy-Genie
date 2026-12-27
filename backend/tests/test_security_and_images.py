"""Tests for production security hardening, food image mappings, and full E2E user journey."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.app.config import Settings
from backend.app.services.food_images import FALLBACK_IMAGE, get_dish_image, get_restaurant_image


def test_production_rejects_missing_or_placeholder_secret_key():
    with pytest.raises(RuntimeError):
        Settings(app_env="production", secret_key="").effective_secret_key
    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            secret_key="replace-with-a-random-32-character-secret-key",
        ).effective_secret_key
    strong = Settings(
        app_env="production",
        secret_key="a-very-strong-unique-production-secret-key-999",
    ).effective_secret_key
    assert strong == "a-very-strong-unique-production-secret-key-999"

    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            secret_key="a-very-strong-unique-production-secret-key-999",
            database_url="postgresql+psycopg2://twiggy:twiggy_dev_password@postgres:5432/twiggy_genie",
        )


def test_demo_accounts_disabled_in_production(client, monkeypatch):
    monkeypatch.setattr("backend.app.routers.auth.get_settings", lambda: Settings(app_env="production", secret_key="x" * 32))
    r_list = client.get("/api/auth/demo-accounts")
    assert r_list.status_code == 200
    assert r_list.json()["enabled"] is False
    assert r_list.json()["accounts"] == []

    r_login = client.post("/api/auth/demo-login", json={"email": "demo@twiggygenie.ai"})
    assert r_login.status_code == 403


def test_food_image_mappings_cover_all_dishes_and_cuisines():
    project_root = Path(__file__).resolve().parents[2]
    dishes = json.loads((project_root / "data" / "clean" / "dishes_clean.json").read_text(encoding="utf-8"))
    restaurants = json.loads((project_root / "data" / "clean" / "restaurants_clean.json").read_text(encoding="utf-8"))

    for r in restaurants:
        url = get_restaurant_image(r["cuisine"])
        assert url.startswith("https://"), f"Restaurant {r['id']} missing https photo: {url}"
        assert url != FALLBACK_IMAGE

    for d in dishes:
        url = get_dish_image(d["name"], d["category"])
        assert url.startswith("https://"), f"Dish {d['id']} ({d['name']}) missing https photo: {url}"
        assert url != FALLBACK_IMAGE

    # Spot-check distinct dish-specific photos
    assert get_dish_image("Masala Dosa") != get_dish_image("Hyderabadi Chicken Biryani")
    assert get_dish_image("Pav Bhaji") != get_dish_image("Vada Pav")
    assert get_dish_image("Gulab Jamun") != get_dish_image("Veg Hakka Noodles")


def test_full_e2e_registration_to_order_history(client):
    # 1. Register a brand-new user
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "e2e_tester@example.com",
            "password": "StrongPassword123!",
            "full_name": "E2E Tester",
            "city": "Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Login with the newly registered credentials
    login = client.post(
        "/api/auth/login",
        json={"email": "e2e_tester@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "e2e_tester@example.com"

    # 3. Discover an open restaurant in Bengaluru
    rests = client.get("/api/restaurants", params={"city": "Bengaluru", "open_only": True, "limit": 5})
    assert rests.status_code == 200
    assert rests.json()["total"] > 0
    rest_id = rests.json()["items"][0]["id"]

    # 4. Fetch menu (veg, no peanuts)
    menu = client.get(f"/api/restaurants/{rest_id}/menu", params={"diet": "veg", "exclude_allergens": "peanut"})
    assert menu.status_code == 200
    eligible = [d for d in menu.json()["dishes"] if d.get("eligible", True)]
    assert len(eligible) > 0
    dish_id = eligible[0]["id"]

    # 5. Add to cart
    cart_add = client.post("/api/cart/items", headers=headers, json={"dish_id": dish_id, "quantity": 1})
    assert cart_add.status_code == 200
    assert cart_add.json()["item_count"] == 1

    # 6. Prepare checkout
    prep = client.post(
        "/api/cart/prepare-checkout",
        headers=headers,
        json={"delivery_address": "100 Feet Road, Indiranagar, Bengaluru"},
    )
    assert prep.status_code == 200
    conf_id = prep.json()["confirmation_id"]

    # 7. Place order with explicit confirmation
    order = client.post(
        "/api/orders",
        headers=headers,
        json={"confirmation_id": conf_id, "confirmed": True},
    )
    assert order.status_code == 201, order.text
    order_id = order.json()["id"]

    # 8. Verify Order History persistence
    hist = client.get("/api/orders", headers=headers)
    assert hist.status_code == 200
    assert any(o["id"] == order_id for o in hist.json()["orders"])
