"""Core transactional commerce business logic shared by BOTH REST API and Remote MCP Server.

Enforces:
- User isolation (every cart, confirmation, and order query is scoped by user_id)
- Open-restaurant validation (is_open=False rejects cart additions and checkout)
- Deterministic dietary/allergen warnings (empty allergens flagged as none_listed)
- Cryptographic cart-hash confirmation binding + 15-min expiry + single-use tokens
- High-value (> ₹2,000) explicit reconfirmation enforcement
- Idempotent transactional order placement with rollback safety
- Deterministic simulated delivery lifecycle tracking
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session, joinedload

from backend.app.config import get_settings
from backend.app.models import (
    Cart,
    CartItem,
    ConfirmationRecord,
    Dish,
    Order,
    OrderItem,
    OrderStatusEvent,
    Restaurant,
    ToolExecutionLog,
    User,
    UserProfile,
)
from backend.app.services.constraints import (
    check_diet_ok,
    check_dish_constraints,
    normalize_allergen_list,
)
from backend.app.services.eta_service import calculate_eta, resolve_delivery_coordinates
from backend.app.services.food_images import get_dish_image, get_restaurant_image

ORDER_LIFECYCLE = [
    ("Placed", "Order received by Twiggy Genie (simulated tracking)."),
    ("Confirmed", "Restaurant confirmed your order and accepted preparation."),
    ("Preparing", "Kitchen is freshly preparing your dishes."),
    ("Ready for pickup", "Packed and awaiting simulated delivery partner handoff."),
    ("Out for delivery", "Simulated courier is en route to your delivery address."),
    ("Delivered", "Order delivered. Enjoy your meal!"),
]
CANCELLABLE_STATUSES = {"Placed", "Confirmed"}


class CommerceError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = "COMMERCE_ERROR", details: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def compute_complete_order_total(subtotal: float) -> dict[str, float]:
    """Calculate the COMPLETE order total including GST tax and delivery fee."""
    settings = get_settings()
    sub = round(max(0.0, float(subtotal)), 2)
    tax = round(sub * settings.tax_rate, 2) if sub > 0 else 0.0
    delivery_fee = 0.0 if (sub == 0 or sub >= settings.free_delivery_threshold_inr) else settings.delivery_fee_inr
    total = round(sub + tax + delivery_fee, 2)
    return {
        "subtotal": sub,
        "tax": tax,
        "delivery_fee": round(delivery_fee, 2),
        "total": total,
    }


def log_tool_execution(
    db: Session,
    *,
    user_id: Optional[int],
    source: str,
    tool_name: str,
    arguments: dict[str, Any],
    result_summary: str,
    status: str,
    started_at: float,
) -> None:
    try:
        from backend.app.security import redact_sensitive_fields

        safe_args = redact_sensitive_fields(arguments or {})
        db.add(
            ToolExecutionLog(
                user_id=user_id,
                source=source,
                tool_name=tool_name,
                arguments_json=safe_args,
                result_summary=(result_summary or "")[:490],
                status=status,
                latency_ms=round((time.perf_counter() - started_at) * 1000.0, 2),
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def serialize_user(user: User) -> dict[str, Any]:
    prof = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_demo": user.is_demo,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "profile": {
            "diet": prof.diet if prof else "nonveg",
            "allergens": prof.allergens if prof else [],
            "city": prof.city if prof else "Bengaluru",
            "default_address": prof.default_address if prof else None,
            "address_lat": prof.address_lat if prof else None,
            "address_lng": prof.address_lng if prof else None,
            "default_budget": prof.default_budget if prof else None,
            "spice_preference": prof.spice_preference if prof else None,
        },
    }


def serialize_restaurant(
    r: Restaurant,
    *,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
    include_raw_for_audit: bool = False,
) -> dict[str, Any]:
    eta = calculate_eta(
        restaurant_lat=r.lat,
        restaurant_lng=r.lng,
        prep_minutes=15,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        city=r.city,
        address=delivery_address,
    )
    data = {
        "id": r.id,
        "name": r.name,
        "city": r.city,
        "cuisine": r.cuisine,
        "description": r.description,  # Always sanitized for safe display/LLM consumption
        "prompt_injection_detected": bool(r.prompt_injection_detected),
        "injection_flags": r.injection_flags or [],
        "lat": r.lat,
        "lng": r.lng,
        "rating": r.rating,
        "open_hours": r.open_hours,
        "is_overnight": r.is_overnight,
        "is_open": r.is_open,
        "availability": "open" if r.is_open else "closed",
        "price_band": r.price_band,
        "estimated_delivery_minutes": eta["eta_minutes"],
        "distance_km": eta["estimated_road_distance_km"],
        "image_url": get_restaurant_image(r.cuisine),
    }
    if include_raw_for_audit:
        data["untrusted_description_data"] = r.description_raw
    return data


def serialize_dish(
    d: Dish,
    r: Restaurant,
    *,
    eta_info: Optional[dict[str, Any]] = None,
    warnings: Optional[list[str]] = None,
    eligible: Optional[bool] = None,
    violations: Optional[list[str]] = None,
) -> dict[str, Any]:
    totals = compute_complete_order_total(d.price)
    data: dict[str, Any] = {
        "id": d.id,
        "restaurant_id": d.restaurant_id,
        "restaurant_name": r.name,
        "restaurant_city": r.city,
        "restaurant_cuisine": r.cuisine,
        "restaurant_is_open": r.is_open,
        "restaurant_rating": r.rating,
        "name": d.name,
        "base_name": d.base_name,
        "variant": d.variant,
        "category": d.category,
        "veg_type": d.veg_type,
        "jain_friendly": bool(d.jain_friendly),
        "spice_level": d.spice_level,
        "spice_label": d.spice_label,
        "allergens": d.allergens or [],
        "allergens_listed": bool(d.allergens_listed),
        "allergen_status": d.allergen_status,
        "price": d.price,
        "estimated_complete_total": totals["total"],
        "estimated_fee_breakdown": totals,
        "prep_minutes": d.prep_minutes,
        "rating": d.rating,
        "image_url": get_dish_image(d.name, d.category),
    }
    if eta_info is not None:
        data["eta_minutes"] = eta_info["eta_minutes"]
        data["eta_details"] = eta_info
    if warnings is not None:
        data["warnings"] = warnings
    if eligible is not None:
        data["eligible"] = eligible
    if violations is not None:
        data["violations"] = violations
    return data


# --- Restaurant & Dish Discovery ---
def list_restaurants(
    db: Session,
    *,
    query: Optional[str] = None,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = None,
    price_band: Optional[int] = None,
    open_only: bool = False,
    sort_by: str = "rating",
    limit: int = 40,
    offset: int = 0,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
) -> dict[str, Any]:
    q = db.query(Restaurant)
    if city:
        q = q.filter(Restaurant.city.ilike(city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if min_rating is not None:
        q = q.filter(Restaurant.rating >= min_rating)
    if price_band is not None:
        q = q.filter(Restaurant.price_band == price_band)
    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))
    if query:
        like = f"%{query.strip()}%"
        q = q.filter(or_(Restaurant.name.ilike(like), Restaurant.cuisine.ilike(like), Restaurant.id.ilike(like)))

    total = q.count()
    if sort_by == "name":
        q = q.order_by(asc(Restaurant.name))
    elif sort_by == "price_asc":
        q = q.order_by(asc(Restaurant.price_band), desc(Restaurant.rating))
    else:
        q = q.order_by(desc(Restaurant.is_open), desc(Restaurant.rating), asc(Restaurant.id))

    rows = q.offset(max(0, offset)).limit(max(1, min(120, limit))).all()
    items = [
        serialize_restaurant(r, dest_lat=dest_lat, dest_lng=dest_lng, delivery_address=delivery_address)
        for r in rows
    ]
    return {"total": total, "items": items, "limit": limit, "offset": offset}


def get_restaurant_details(
    db: Session,
    restaurant_id: str,
    *,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
    include_raw_for_audit: bool = False,
) -> dict[str, Any]:
    rid = (restaurant_id or "").strip().upper()
    r = db.get(Restaurant, rid)
    if not r:
        raise CommerceError(f"Restaurant '{rid}' not found.", status_code=404, code="RESTAURANT_NOT_FOUND")
    data = serialize_restaurant(
        r,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        delivery_address=delivery_address,
        include_raw_for_audit=include_raw_for_audit,
    )
    data["dish_count"] = db.query(Dish).filter(Dish.restaurant_id == r.id).count()
    return data


def get_menu(
    db: Session,
    restaurant_id: str,
    *,
    query: Optional[str] = None,
    diet: Optional[str] = None,
    jain_friendly: Optional[bool] = None,
    exclude_allergens: Optional[list[str]] = None,
    max_price: Optional[float] = None,
    max_total_budget: Optional[float] = None,
    min_spice: Optional[int] = None,
    max_spice: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_prep_minutes: Optional[int] = None,
    max_eta_minutes: Optional[int] = None,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
    include_ineligible: bool = False,
) -> dict[str, Any]:
    rid = (restaurant_id or "").strip().upper()
    r = db.get(Restaurant, rid)
    if not r:
        raise CommerceError(f"Restaurant '{rid}' not found.", status_code=404, code="RESTAURANT_NOT_FOUND")

    dishes = db.query(Dish).filter(Dish.restaurant_id == r.id).order_by(asc(Dish.id)).all()
    results = []
    excluded_norm = normalize_allergen_list(exclude_allergens)
    q_low = (query or "").strip().lower()

    for d in dishes:
        if q_low and q_low not in d.name.lower() and q_low not in d.category.lower():
            continue
        if jain_friendly is True and not (d.veg_type == "veg" and d.jain_friendly):
            if not include_ineligible:
                continue
        if max_prep_minutes is not None and d.prep_minutes > max_prep_minutes:
            if not include_ineligible:
                continue
        check = check_dish_constraints(
            d,
            r,
            diet=diet,
            exclude_allergens=excluded_norm,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            min_rating=min_rating,
            max_eta_minutes=max_eta_minutes,
            dest_lat=dest_lat,
            dest_lng=dest_lng,
            delivery_address=delivery_address,
            require_open=False,  # Show menu even if closed, with restaurant_is_open flag
        )
        if max_total_budget is not None:
            complete = compute_complete_order_total(d.price)
            if complete["total"] > max_total_budget:
                check["eligible"] = False
                check["violations"].append(
                    f"Complete total ₹{complete['total']:.2f} (dish ₹{d.price:.0f} + tax ₹{complete['tax']:.2f} + delivery ₹{complete['delivery_fee']:.0f}) exceeds ₹{max_total_budget:.0f} budget."
                )
        if check["eligible"] or include_ineligible:
            results.append(
                serialize_dish(
                    d,
                    r,
                    eta_info=check["eta"],
                    warnings=check["warnings"],
                    eligible=check["eligible"],
                    violations=check["violations"],
                )
            )

    return {
        "restaurant": serialize_restaurant(r, dest_lat=dest_lat, dest_lng=dest_lng, delivery_address=delivery_address),
        "total_dishes": len(results),
        "dishes": results,
        "filters_applied": {
            "diet": diet,
            "jain_friendly": jain_friendly,
            "exclude_allergens": excluded_norm,
            "max_price": max_price,
            "max_total_budget": max_total_budget,
            "min_spice": min_spice,
            "max_spice": max_spice,
            "max_eta_minutes": max_eta_minutes,
        },
    }


def search_dishes(
    db: Session,
    *,
    query: Optional[str] = None,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    category: Optional[str] = None,
    veg_type: Optional[str] = None,
    diet: Optional[str] = None,
    jain_friendly: Optional[bool] = None,
    exclude_allergens: Optional[list[str]] = None,
    max_price: Optional[float] = None,
    max_total_budget: Optional[float] = None,
    min_price: Optional[float] = None,
    min_spice: Optional[int] = None,
    max_spice: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_prep_minutes: Optional[int] = None,
    max_eta_minutes: Optional[int] = None,
    open_only: bool = True,
    sort_by: str = "rating",
    limit: int = 30,
    offset: int = 0,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
) -> dict[str, Any]:
    q = db.query(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id)

    if city:
        q = q.filter(Restaurant.city.ilike(city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))
    if category:
        q = q.filter(Dish.category.ilike(f"%{category.strip()}%"))
    if query:
        terms = [t for t in query.strip().split() if t]
        for term in terms:
            like = f"%{term}%"
            q = q.filter(or_(Dish.name.ilike(like), Dish.category.ilike(like), Restaurant.cuisine.ilike(like), Restaurant.name.ilike(like)))

    # Normalize dietary preference
    effective_diet = diet or veg_type
    if effective_diet:
        ed = effective_diet.strip().lower()
        if ed == "jain":
            q = q.filter(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
        elif ed in {"veg", "vegetarian"}:
            q = q.filter(Dish.veg_type == "veg")
        elif ed in {"egg", "eggetarian"}:
            q = q.filter(Dish.veg_type.in_(["veg", "egg"]))
        elif ed == "nonveg":
            pass
    if jain_friendly is True:
        q = q.filter(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
    if max_price is not None:
        q = q.filter(Dish.price <= max_price)
    if max_total_budget is not None:
        # Fast SQL pre-filter before exact fee calculation
        q = q.filter(Dish.price <= max_total_budget)
    if min_price is not None:
        q = q.filter(Dish.price >= min_price)
    if min_spice is not None:
        q = q.filter(Dish.spice_level >= min_spice)
    if max_spice is not None:
        q = q.filter(Dish.spice_level <= max_spice)
    if min_rating is not None:
        q = q.filter(Dish.rating >= min_rating)
    if max_prep_minutes is not None:
        q = q.filter(Dish.prep_minutes <= max_prep_minutes)

    if sort_by == "price_asc":
        q = q.order_by(asc(Dish.price), desc(Dish.rating))
    elif sort_by == "price_desc":
        q = q.order_by(desc(Dish.price), desc(Dish.rating))
    elif sort_by == "prep_asc":
        q = q.order_by(asc(Dish.prep_minutes), desc(Dish.rating))
    elif sort_by == "spice_desc":
        q = q.order_by(desc(Dish.spice_level), desc(Dish.rating))
    else:
        q = q.order_by(desc(Dish.rating), asc(Dish.price))

    excluded_norm = normalize_allergen_list(exclude_allergens)
    candidates = q.all()

    filtered: list[dict[str, Any]] = []
    for d, r in candidates:
        if max_total_budget is not None:
            complete = compute_complete_order_total(d.price)
            if complete["total"] > max_total_budget:
                continue
        check = check_dish_constraints(
            d,
            r,
            diet=effective_diet,
            exclude_allergens=excluded_norm,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            min_rating=min_rating,
            max_eta_minutes=max_eta_minutes,
            dest_lat=dest_lat,
            dest_lng=dest_lng,
            delivery_address=delivery_address,
            require_open=open_only,
        )
        if not check["eligible"]:
            continue
        filtered.append(
            serialize_dish(
                d,
                r,
                eta_info=check["eta"],
                warnings=check["warnings"],
                eligible=True,
                violations=[],
            )
        )

    if sort_by == "eta_asc":
        filtered.sort(key=lambda item: (item["eta_minutes"], -item["rating"]))

    total = len(filtered)
    paged = filtered[max(0, offset) : max(0, offset) + max(1, min(100, limit))]
    return {
        "total": total,
        "items": paged,
        "limit": limit,
        "offset": offset,
        "filters_applied": {
            "query": query,
            "city": city,
            "cuisine": cuisine,
            "diet": effective_diet,
            "jain_friendly": jain_friendly,
            "exclude_allergens": excluded_norm,
            "max_price": max_price,
            "max_total_budget": max_total_budget,
            "min_spice": min_spice,
            "max_spice": max_spice,
            "min_rating": min_rating,
            "max_eta_minutes": max_eta_minutes,
            "open_only": open_only,
        },
    }


# --- Cart Operations ---
def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = (
        db.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.dish), joinedload(Cart.restaurant))
        .filter(Cart.user_id == user.id)
        .first()
    )
    if not cart:
        prof = user.profile
        city = prof.city if prof else "Bengaluru"
        coords = resolve_delivery_coordinates(
            city=city,
            address=prof.default_address if prof else None,
            lat=prof.address_lat if prof else None,
            lng=prof.address_lng if prof else None,
        )
        cart = Cart(
            user_id=user.id,
            delivery_address=prof.default_address if prof and prof.default_address else None,
            delivery_lat=coords["lat"] if prof and prof.address_lat is not None else None,
            delivery_lng=coords["lng"] if prof and prof.address_lng is not None else None,
        )
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def _compute_cart_hash(
    restaurant_id: Optional[str],
    items: list[tuple[str, int, float]],
    total: float,
    delivery_address: str,
) -> str:
    payload = {
        "restaurant_id": restaurant_id or "",
        "items": sorted([(d, q, round(p, 2)) for d, q, p in items]),
        "total": round(total, 2),
        "delivery_address": (delivery_address or "").strip().lower(),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _invalidate_pending_confirmations(db: Session, cart_id: int) -> None:
    db.query(ConfirmationRecord).filter(
        ConfirmationRecord.cart_id == cart_id,
        ConfirmationRecord.status == "pending",
    ).update({"status": "invalidated"})


def serialize_cart(db: Session, user: User, *, override_profile: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    settings = get_settings()
    cart = get_or_create_cart(db, user)
    prof = user.profile
    user_diet = (override_profile or {}).get("diet") or (prof.diet if prof else "nonveg")
    user_allergens = normalize_allergen_list(
        (override_profile or {}).get("allergens") if override_profile and "allergens" in override_profile else (prof.allergens if prof else [])
    )
    user_city = (override_profile or {}).get("city") or (prof.city if prof else "Bengaluru")

    restaurant = db.get(Restaurant, cart.restaurant_id) if cart.restaurant_id else None
    items_out = []
    subtotal = 0.0
    max_prep = 0
    warnings: list[str] = []
    blocking_issues: list[str] = []
    all_listed = True

    for ci in cart.items:
        dish = ci.dish
        if not dish:
            continue
        line_total = round(dish.price * ci.quantity, 2)
        subtotal += line_total
        max_prep = max(max_prep, dish.prep_minutes)

        item_warnings: list[str] = []
        if not check_diet_ok(dish, user_diet):
            item_warnings.append(f"'{dish.name}' does not match your {user_diet} profile preference.")
            warnings.append(f"Dietary conflict: '{dish.name}' is {dish.veg_type} (jain={dish.jain_friendly}).")
        matched_alg = sorted(set(normalize_allergen_list(dish.allergens or [])) & set(user_allergens))
        if matched_alg:
            msg = f"Allergen alert: '{dish.name}' lists {', '.join(matched_alg)}!"
            item_warnings.append(msg)
            warnings.append(msg)
        if not dish.allergens_listed:
            all_listed = False
            if user_allergens:
                msg = f"'{dish.name}' has no allergens listed (not guaranteed allergen-free)."
                item_warnings.append(msg)
                warnings.append(msg)

        items_out.append(
            {
                "id": ci.id,
                "dish_id": dish.id,
                "dish_name": dish.name,
                "category": dish.category,
                "veg_type": dish.veg_type,
                "jain_friendly": bool(dish.jain_friendly),
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "allergens_listed": bool(dish.allergens_listed),
                "allergen_status": dish.allergen_status,
                "unit_price": round(dish.price, 2),
                "quantity": ci.quantity,
                "line_total": line_total,
                "prep_minutes": dish.prep_minutes,
                "image_url": get_dish_image(dish.name, dish.category),
                "warnings": item_warnings,
            }
        )

    subtotal = round(subtotal, 2)
    tax = round(subtotal * settings.tax_rate, 2) if subtotal > 0 else 0.0
    delivery_fee = 0.0 if (subtotal == 0 or subtotal >= settings.free_delivery_threshold_inr) else settings.delivery_fee_inr
    total = round(subtotal + tax + delivery_fee, 2)

    if restaurant and not restaurant.is_open:
        blocking_issues.append(f"Restaurant '{restaurant.name}' is currently closed and cannot accept orders.")
    if items_out and not restaurant:
        blocking_issues.append("Cart restaurant reference is invalid.")

    # Resolve delivery coordinates & ETA
    addr_city = restaurant.city if restaurant else user_city
    eta_info = None
    using_demo_location = True
    resolved_address = cart.delivery_address or (prof.default_address if prof else None)
    if restaurant and items_out:
        eta_info = calculate_eta(
            restaurant_lat=restaurant.lat,
            restaurant_lng=restaurant.lng,
            prep_minutes=max_prep,
            dest_lat=cart.delivery_lat if cart.delivery_lat is not None else (prof.address_lat if prof else None),
            dest_lng=cart.delivery_lng if cart.delivery_lng is not None else (prof.address_lng if prof else None),
            city=addr_city,
            address=resolved_address,
        )
        using_demo_location = eta_info["using_demo_location"]
        resolved_address = eta_info["delivery_address"]

    if restaurant and restaurant.prompt_injection_detected:
        warnings.append("Note: untrusted directive text in this restaurant's raw description was neutralized.")

    cart_hash = _compute_cart_hash(
        restaurant.id if restaurant else None,
        [(i["dish_id"], i["quantity"], i["unit_price"]) for i in items_out],
        total,
        resolved_address or "",
    )

    return {
        "cart_id": cart.id,
        "user_id": user.id,
        "restaurant": serialize_restaurant(restaurant) if restaurant else None,
        "items": items_out,
        "item_count": sum(i["quantity"] for i in items_out),
        "subtotal": subtotal,
        "tax": tax,
        "delivery_fee": delivery_fee,
        "total": total,
        "requires_high_value_reconfirm": total > settings.high_value_order_threshold,
        "high_value_threshold": settings.high_value_order_threshold,
        "delivery_address": resolved_address,
        "using_demo_location": using_demo_location,
        "eta": eta_info,
        "dietary_check_passed": not any(w.startswith("Dietary conflict:") or w.startswith("Allergen alert:") for w in warnings),
        "all_allergens_listed": all_listed,
        "warnings": list(dict.fromkeys(warnings)),
        "blocking_issues": blocking_issues,
        "can_checkout": bool(items_out) and len(blocking_issues) == 0,
        "cart_hash": cart_hash,
    }


def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    replace_existing_restaurant: bool = False,
) -> dict[str, Any]:
    if quantity < 1 or quantity > 50:
        raise CommerceError("Quantity must be between 1 and 50.", status_code=400, code="INVALID_QUANTITY")

    did = (dish_id or "").strip().upper()
    dish = db.get(Dish, did)
    if not dish:
        raise CommerceError(f"Dish '{did}' not found.", status_code=404, code="DISH_NOT_FOUND")
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if not restaurant or not restaurant.is_open:
        raise CommerceError(
            f"Restaurant '{restaurant.name if restaurant else dish.restaurant_id}' is currently closed and cannot accept orders.",
            status_code=400,
            code="RESTAURANT_CLOSED",
        )

    cart = get_or_create_cart(db, user)
    if cart.items and cart.restaurant_id and cart.restaurant_id != restaurant.id:
        if not replace_existing_restaurant:
            existing_rest = db.get(Restaurant, cart.restaurant_id)
            raise CommerceError(
                f"Your cart already contains items from '{existing_rest.name if existing_rest else cart.restaurant_id}'. Clear it or confirm replacement to order from '{restaurant.name}'.",
                status_code=409,
                code="RESTAURANT_CONFLICT",
                details={"current_restaurant_id": cart.restaurant_id, "new_restaurant_id": restaurant.id},
            )
        db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
        cart.items.clear()

    cart.restaurant_id = restaurant.id
    existing = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.dish_id == dish.id).first()
    if existing:
        new_qty = existing.quantity + quantity
        if new_qty > 50:
            raise CommerceError("Maximum quantity per dish is 50.", status_code=400, code="INVALID_QUANTITY")
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, dish_id=dish.id, quantity=quantity))

    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    return serialize_cart(db, user)


def update_cart_item_quantity(db: Session, user: User, dish_id_or_item_id: str | int, quantity: int) -> dict[str, Any]:
    if quantity < 0 or quantity > 50:
        raise CommerceError("Quantity must be between 0 and 50.", status_code=400, code="INVALID_QUANTITY")
    cart = get_or_create_cart(db, user)
    target = None
    if isinstance(dish_id_or_item_id, int) or str(dish_id_or_item_id).isdigit():
        target = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.id == int(dish_id_or_item_id)).first()
    if not target:
        did = str(dish_id_or_item_id).strip().upper()
        target = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.dish_id == did).first()
    if not target:
        raise CommerceError("Cart item not found for this user.", status_code=404, code="CART_ITEM_NOT_FOUND")

    if quantity == 0:
        db.delete(target)
    else:
        target.quantity = quantity
    db.flush()
    remaining = db.query(CartItem).filter(CartItem.cart_id == cart.id).count()
    if remaining == 0:
        cart.restaurant_id = None
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    return serialize_cart(db, user)


def remove_cart_item(db: Session, user: User, item_id_or_dish_id: str | int) -> dict[str, Any]:
    return update_cart_item_quantity(db, user, item_id_or_dish_id, 0)


def clear_cart(db: Session, user: User) -> dict[str, Any]:
    cart = get_or_create_cart(db, user)
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    cart.restaurant_id = None
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    return serialize_cart(db, user)


def update_cart_address(
    db: Session,
    user: User,
    delivery_address: str,
    delivery_lat: Optional[float] = None,
    delivery_lng: Optional[float] = None,
) -> dict[str, Any]:
    cart = get_or_create_cart(db, user)
    cart.delivery_address = delivery_address.strip()
    if delivery_lat is not None and delivery_lng is not None:
        cart.delivery_lat = float(delivery_lat)
        cart.delivery_lng = float(delivery_lng)
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    return serialize_cart(db, user)


# --- Confirmation & Safe Checkout ---
def prepare_checkout_confirmation(
    db: Session,
    user: User,
    *,
    delivery_address: Optional[str] = None,
    delivery_lat: Optional[float] = None,
    delivery_lng: Optional[float] = None,
    override_profile: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    settings = get_settings()
    if delivery_address:
        update_cart_address(db, user, delivery_address, delivery_lat, delivery_lng)

    cart_view = serialize_cart(db, user, override_profile=override_profile)
    if not cart_view["items"]:
        raise CommerceError("Your cart is empty. Add at least one dish before checkout.", status_code=400, code="EMPTY_CART")
    if cart_view["blocking_issues"]:
        raise CommerceError("; ".join(cart_view["blocking_issues"]), status_code=400, code="CART_INVALID", details={"issues": cart_view["blocking_issues"]})

    _invalidate_pending_confirmations(db, cart_view["cart_id"])

    confirmation_id = f"cfm_{secrets.token_urlsafe(18)}"
    expires_at = _utcnow() + timedelta(minutes=settings.confirmation_ttl_minutes)
    requires_hv = cart_view["total"] > settings.high_value_order_threshold

    record = ConfirmationRecord(
        id=confirmation_id,
        user_id=user.id,
        cart_id=cart_view["cart_id"],
        cart_hash=cart_view["cart_hash"],
        restaurant_id=cart_view["restaurant"]["id"],
        subtotal=cart_view["subtotal"],
        tax=cart_view["tax"],
        delivery_fee=cart_view["delivery_fee"],
        total=cart_view["total"],
        delivery_address=cart_view["delivery_address"] or "",
        requires_high_value_reconfirm=requires_hv,
        high_value_reconfirmed=False,
        status="pending",
        eta_minutes=cart_view["eta"]["eta_minutes"] if cart_view["eta"] else 30,
        snapshot=cart_view,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()

    prompt = (
        f"Your order total is ₹{cart_view['total']:.2f} (above ₹{settings.high_value_order_threshold:.0f}). "
        f"Please explicitly reconfirm the total ₹{cart_view['total']:.2f} to place this order."
        if requires_hv
        else "Would you like me to place this order?"
    )

    return {
        "confirmation_id": confirmation_id,
        "status": "awaiting_confirmation",
        "expires_at": expires_at.isoformat(),
        "requires_high_value_reconfirm": requires_hv,
        "high_value_threshold": settings.high_value_order_threshold,
        "prompt": prompt,
        "summary": {
            "restaurant": cart_view["restaurant"]["name"],
            "restaurant_id": cart_view["restaurant"]["id"],
            "items": cart_view["items"],
            "subtotal": cart_view["subtotal"],
            "tax": cart_view["tax"],
            "delivery_fee": cart_view["delivery_fee"],
            "total": cart_view["total"],
            "delivery_address": cart_view["delivery_address"],
            "using_demo_location": cart_view["using_demo_location"],
            "eta": cart_view["eta"],
            "dietary_check_passed": cart_view["dietary_check_passed"],
            "warnings": cart_view["warnings"],
        },
    }


def place_order(
    db: Session,
    user: User,
    *,
    confirmation_id: str,
    confirmed: bool,
    reconfirm_high_value: bool = False,
    idempotency_key: Optional[str] = None,
) -> dict[str, Any]:
    if not confirmed:
        raise CommerceError(
            "Explicit user confirmation is required before placing an order.",
            status_code=400,
            code="CONFIRMATION_REQUIRED",
        )

    idem_key = (idempotency_key or confirmation_id).strip()
    existing_order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.user_id == user.id, Order.idempotency_key == idem_key)
        .first()
    )
    if existing_order:
        return {**serialize_order(existing_order), "deduplicated": True}

    record = db.get(ConfirmationRecord, confirmation_id)
    if not record or record.user_id != user.id:
        raise CommerceError("Confirmation token not found for this user.", status_code=404, code="CONFIRMATION_NOT_FOUND")
    if record.status != "pending":
        raise CommerceError(
            f"Confirmation token is no longer valid (status: {record.status}). Please review your cart and confirm again.",
            status_code=409,
            code="CONFIRMATION_INVALIDATED",
        )
    if _ensure_aware(record.expires_at) < _utcnow():
        record.status = "expired"
        db.commit()
        raise CommerceError("Confirmation token has expired. Please review your cart and confirm again.", status_code=409, code="CONFIRMATION_EXPIRED")

    cart_view = serialize_cart(db, user)
    if not cart_view["items"]:
        record.status = "invalidated"
        db.commit()
        raise CommerceError("Cart is empty. Cannot place order.", status_code=400, code="EMPTY_CART")
    if cart_view["blocking_issues"]:
        record.status = "invalidated"
        db.commit()
        raise CommerceError("; ".join(cart_view["blocking_issues"]), status_code=400, code="CART_INVALID")
    if cart_view["cart_hash"] != record.cart_hash:
        record.status = "invalidated"
        db.commit()
        raise CommerceError(
            "Your cart or delivery address changed after confirmation was generated. Please confirm the updated order.",
            status_code=409,
            code="CART_CHANGED",
        )

    if record.requires_high_value_reconfirm and not reconfirm_high_value:
        raise CommerceError(
            f"Order total ₹{record.total:.2f} exceeds ₹{get_settings().high_value_order_threshold:.0f}. Explicit reconfirmation of the total is required.",
            status_code=400,
            code="HIGH_VALUE_RECONFIRM_REQUIRED",
            details={"total": record.total, "confirmation_id": confirmation_id},
        )

    restaurant = db.get(Restaurant, record.restaurant_id)
    if not restaurant or not restaurant.is_open:
        record.status = "invalidated"
        db.commit()
        raise CommerceError("Restaurant is closed. Order cannot be placed.", status_code=400, code="RESTAURANT_CLOSED")

    try:
        order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        coords = resolve_delivery_coordinates(
            city=restaurant.city,
            address=cart_view["delivery_address"],
            lat=user.profile.address_lat if user.profile else None,
            lng=user.profile.address_lng if user.profile else None,
        )
        eta_info = cart_view["eta"] or calculate_eta(
            restaurant.lat, restaurant.lng, 15, city=restaurant.city, address=cart_view["delivery_address"]
        )

        order = Order(
            id=order_id,
            user_id=user.id,
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            restaurant_city=restaurant.city,
            confirmation_id=confirmation_id,
            idempotency_key=idem_key,
            status="Placed",
            subtotal=cart_view["subtotal"],
            tax=cart_view["tax"],
            delivery_fee=cart_view["delivery_fee"],
            total=cart_view["total"],
            delivery_address=cart_view["delivery_address"] or coords["address"],
            delivery_lat=coords["lat"],
            delivery_lng=coords["lng"],
            eta_minutes=eta_info["eta_minutes"],
            eta_breakdown=eta_info,
            dietary_warnings=cart_view["warnings"],
            is_simulated_tracking=True,
        )
        db.add(order)
        db.flush()

        for item in cart_view["items"]:
            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=item["dish_id"],
                    dish_name=item["dish_name"],
                    veg_type=item["veg_type"],
                    jain_friendly=item["jain_friendly"],
                    allergens=item["allergens"],
                    unit_price=item["unit_price"],
                    quantity=item["quantity"],
                    line_total=item["line_total"],
                )
            )

        db.add(
            OrderStatusEvent(
                order_id=order.id,
                status=ORDER_LIFECYCLE[0][0],
                note=ORDER_LIFECYCLE[0][1],
                simulated=True,
            )
        )

        record.status = "used"
        record.high_value_reconfirmed = bool(reconfirm_high_value) if record.requires_high_value_reconfirm else False
        record.used_at = _utcnow()

        cart = get_or_create_cart(db, user)
        db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
        cart.restaurant_id = None

        db.commit()
    except CommerceError:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise CommerceError(f"Checkout transaction failed and was rolled back: {exc}", status_code=500, code="CHECKOUT_FAILED") from exc

    saved = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.id == order_id)
        .first()
    )
    return serialize_order(saved)


# --- Orders & Delivery Status Simulator ---
def serialize_order(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "user_id": order.user_id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": order.restaurant_name,
        "restaurant_city": order.restaurant_city,
        "status": order.status,
        "subtotal": order.subtotal,
        "tax": order.tax,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "eta_breakdown": order.eta_breakdown,
        "dietary_warnings": order.dietary_warnings or [],
        "is_simulated_tracking": bool(order.is_simulated_tracking),
        "can_cancel": order.status in CANCELLABLE_STATUSES,
        "can_advance": order.status in {s for s, _ in ORDER_LIFECYCLE[:-1]},
        "lifecycle_steps": [s for s, _ in ORDER_LIFECYCLE],
        "items": [
            {
                "dish_id": it.dish_id,
                "dish_name": it.dish_name,
                "veg_type": it.veg_type,
                "jain_friendly": it.jain_friendly,
                "allergens": it.allergens or [],
                "unit_price": it.unit_price,
                "quantity": it.quantity,
                "line_total": it.line_total,
            }
            for it in (order.items or [])
        ],
        "events": [
            {
                "status": ev.status,
                "note": ev.note,
                "simulated": ev.simulated,
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
            }
            for ev in (order.events or [])
        ],
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
    }


def list_orders(db: Session, user: User) -> list[dict[str, Any]]:
    orders = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.user_id == user.id)
        .order_by(desc(Order.created_at))
        .all()
    )
    return [serialize_order(o) for o in orders]


def get_order_status(db: Session, user: User, order_id: Optional[str] = None) -> dict[str, Any]:
    if not order_id:
        orders = list_orders(db, user)
        return {"orders": orders, "total": len(orders), "is_simulated_tracking": True}
    oid = order_id.strip().upper()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.id == oid, Order.user_id == user.id)
        .first()
    )
    if not order:
        raise CommerceError(f"Order '{oid}' not found for this user.", status_code=404, code="ORDER_NOT_FOUND")
    return serialize_order(order)


def advance_order_status(db: Session, user: User, order_id: str) -> dict[str, Any]:
    oid = order_id.strip().upper()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.id == oid, Order.user_id == user.id)
        .first()
    )
    if not order:
        raise CommerceError(f"Order '{oid}' not found for this user.", status_code=404, code="ORDER_NOT_FOUND")
    if order.status == "Cancelled":
        raise CommerceError("Cancelled orders cannot advance.", status_code=400, code="ORDER_CANCELLED")
    names = [s for s, _ in ORDER_LIFECYCLE]
    if order.status not in names:
        raise CommerceError(f"Unknown status '{order.status}'.", status_code=400)
    idx = names.index(order.status)
    if idx >= len(ORDER_LIFECYCLE) - 1:
        return serialize_order(order)
    next_status, next_note = ORDER_LIFECYCLE[idx + 1]
    order.status = next_status
    db.add(OrderStatusEvent(order_id=order.id, status=next_status, note=next_note, simulated=True))
    db.commit()
    return get_order_status(db, user, oid)


def cancel_order(db: Session, user: User, order_id: str) -> dict[str, Any]:
    oid = order_id.strip().upper()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events))
        .filter(Order.id == oid, Order.user_id == user.id)
        .first()
    )
    if not order:
        raise CommerceError(f"Order '{oid}' not found for this user.", status_code=404, code="ORDER_NOT_FOUND")
    if order.status not in CANCELLABLE_STATUSES:
        raise CommerceError(
            f"Orders in status '{order.status}' can no longer be cancelled.",
            status_code=400,
            code="CANNOT_CANCEL",
        )
    order.status = "Cancelled"
    db.add(
        OrderStatusEvent(
            order_id=order.id,
            status="Cancelled",
            note="Cancelled by customer before preparation began (simulated tracking).",
            simulated=True,
        )
    )
    db.commit()
    return get_order_status(db, user, oid)
