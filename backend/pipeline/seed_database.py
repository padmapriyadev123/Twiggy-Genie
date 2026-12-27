"""Idempotent database seeder strictly reading cleaned Twiggy Genie v1 dataset (data/clean/).

Seeds:
- 120 official restaurants (R001-R120)
- 3,000 official dishes (D0001-D3000)
- 3 demo accounts (clearly marked is_demo=True) for fast exploration & evaluator verification
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database import SessionLocal, init_db
from backend.app.models import Cart, Dish, Restaurant, User, UserProfile
from backend.app.security import hash_password
from backend.app.services.eta_service import CITY_DEMO_LOCATIONS

_DEV_DEMO_PASSWORD = os.getenv("DEMO_ACCOUNT_PASSWORD", "TwiggyDemo2026!")

DEMO_USERS: list[dict[str, Any]] = [
    {
        "email": "demo@twiggygenie.ai",
        "full_name": "Aarav Sharma (Veg · No Peanuts)",
        "password": _DEV_DEMO_PASSWORD,
        "city": "Bengaluru",
        "diet": "veg",
        "allergens": ["peanut"],
        "default_address": "12th Main, Indiranagar, Bengaluru",
        "default_budget": 350.0,
        "spice_preference": 4,
    },
    {
        "email": "jain@twiggygenie.ai",
        "full_name": "Meera Mehta (Jain · Gluten-Free)",
        "password": _DEV_DEMO_PASSWORD,
        "city": "Mumbai",
        "diet": "jain",
        "allergens": ["gluten"],
        "default_address": "Pali Hill, Bandra West, Mumbai",
        "default_budget": 450.0,
        "spice_preference": 2,
    },
    {
        "email": "foodie@twiggygenie.ai",
        "full_name": "Rohan Iyer (Non-Veg · No Shellfish)",
        "password": _DEV_DEMO_PASSWORD,
        "city": "Chennai",
        "diet": "nonveg",
        "allergens": ["shellfish"],
        "default_address": "Anna Nagar East, Chennai",
        "default_budget": 600.0,
        "spice_preference": 3,
    },
]


def seed_database(db: Session, clean_dir: Path | None = None, include_demo_users: bool | None = None) -> dict[str, int]:
    settings = get_settings()
    if include_demo_users is None:
        include_demo_users = settings.app_env.lower() != "production"
    target_dir = clean_dir or Path(settings.clean_data_dir)

    r_path = target_dir / "restaurants_clean.json"
    d_path = target_dir / "dishes_clean.json"
    if not r_path.exists() or not d_path.exists():
        from backend.pipeline.validation import validate_dataset

        validate_dataset()

    with r_path.open("r", encoding="utf-8") as f:
        restaurants_data = json.load(f)
    with d_path.open("r", encoding="utf-8") as f:
        dishes_data = json.load(f)

    # Idempotent upsert for restaurants
    for row in restaurants_data:
        existing = db.get(Restaurant, row["id"])
        if existing:
            for k, v in row.items():
                setattr(existing, k, v)
        else:
            db.add(Restaurant(**row))
    db.flush()

    # Idempotent upsert for dishes
    for row in dishes_data:
        existing = db.get(Dish, row["id"])
        if existing:
            for k, v in row.items():
                setattr(existing, k, v)
        else:
            db.add(Dish(**row))
    db.flush()

    users_created = 0
    if include_demo_users:
        for du in DEMO_USERS:
            user = db.query(User).filter(User.email == du["email"]).first()
            if not user:
                user = User(
                    email=du["email"],
                    full_name=du["full_name"],
                    password_hash=hash_password(du["password"]),
                    role="customer",
                    is_demo=True,
                )
                db.add(user)
                db.flush()
                coords = CITY_DEMO_LOCATIONS.get(du["city"], CITY_DEMO_LOCATIONS["Bengaluru"])
                db.add(
                    UserProfile(
                        user_id=user.id,
                        diet=du["diet"],
                        allergens=du["allergens"],
                        city=du["city"],
                        default_address=du["default_address"],
                        address_lat=coords["lat"],
                        address_lng=coords["lng"],
                        default_budget=du["default_budget"],
                        spice_preference=du["spice_preference"],
                    )
                )
                db.add(
                    Cart(
                        user_id=user.id,
                        delivery_address=du["default_address"],
                        delivery_lat=coords["lat"],
                        delivery_lng=coords["lng"],
                    )
                )
                users_created += 1

    db.commit()
    return {
        "restaurants": db.query(Restaurant).count(),
        "dishes": db.query(Dish).count(),
        "demo_users_created": users_created,
    }


def main() -> None:
    init_db()
    with SessionLocal() as db:
        result = seed_database(db)
    print("Seed completed:", json.dumps(result))


if __name__ == "__main__":
    main()
