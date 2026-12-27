"""Deterministic backend constraint validator.

Never relies solely on the LLM to enforce dietary, allergen, budget, spice, ETA, or availability rules.
Always distinguishes hard constraints from soft preferences and flags dishes with no listed allergens
transparently (none_listed != certified allergen-free).
"""

from __future__ import annotations

from typing import Any, Optional

from backend.app.models import Dish, Restaurant
from backend.app.services.eta_service import calculate_eta


ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "nuts": "tree_nut",
    "tree_nuts": "tree_nut",
    "tree_nut": "tree_nut",
    "treanut": "tree_nut",
    "cashew": "tree_nut",
    "almond": "tree_nut",
    "milk": "dairy",
    "lactose": "dairy",
    "dairy": "dairy",
    "cheese": "dairy",
    "whey": "dairy",
    "wheat": "gluten",
    "gluten": "gluten",
    "soya": "soy",
    "soy": "soy",
    "eggs": "egg",
    "egg": "egg",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "shellfish": "shellfish",
    "seafood": "shellfish",
}


def normalize_allergen_list(allergens: Optional[list[str]]) -> list[str]:
    if not allergens:
        return []
    out: set[str] = set()
    for item in allergens:
        key = str(item).strip().lower().replace(" ", "_").replace("-", "_")
        if not key:
            continue
        out.add(ALLERGEN_ALIASES.get(key, key))
    return sorted(out)


def check_diet_ok(dish: Dish, diet: Optional[str]) -> bool:
    if not diet:
        return True
    d = diet.strip().lower()
    if d == "jain":
        return dish.veg_type == "veg" and bool(dish.jain_friendly)
    if d in {"veg", "vegetarian"}:
        return dish.veg_type == "veg"
    if d in {"egg", "eggetarian"}:
        return dish.veg_type in {"veg", "egg"}
    return True  # nonveg / any


def check_dish_constraints(
    dish: Dish,
    restaurant: Restaurant,
    *,
    diet: Optional[str] = None,
    exclude_allergens: Optional[list[str]] = None,
    max_price: Optional[float] = None,
    min_spice: Optional[int] = None,
    max_spice: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_eta_minutes: Optional[int] = None,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    delivery_address: Optional[str] = None,
    require_open: bool = True,
) -> dict[str, Any]:
    """Return deterministic pass/fail evaluation, violated hard constraints, warnings, and ETA."""
    violations: list[str] = []
    warnings: list[str] = []
    excluded = normalize_allergen_list(exclude_allergens)
    dish_allergens = normalize_allergen_list(dish.allergens or [])

    if require_open and not restaurant.is_open:
        violations.append(f"Restaurant '{restaurant.name}' is currently closed.")

    if not check_diet_ok(dish, diet):
        if diet and diet.lower() == "jain":
            violations.append(f"Not Jain-friendly (veg_type={dish.veg_type}, jain_friendly={dish.jain_friendly}).")
        else:
            violations.append(f"Violates {diet} preference (dish is {dish.veg_type}).")

    matched_allergens = sorted(set(dish_allergens) & set(excluded))
    if matched_allergens:
        violations.append(f"Contains excluded allergen(s): {', '.join(matched_allergens)}.")
    elif excluded and not dish.allergens_listed:
        warnings.append(
            "No allergens are listed for this dish in the catalog — please confirm with the restaurant if you have a severe allergy."
        )

    if max_price is not None and dish.price > max_price:
        violations.append(f"Price ₹{dish.price:.0f} exceeds limit ₹{max_price:.0f}.")

    if min_spice is not None and dish.spice_level < min_spice:
        violations.append(f"Spice level {dish.spice_level}/5 is below requested minimum {min_spice}/5.")

    if max_spice is not None and dish.spice_level > max_spice:
        violations.append(f"Spice level {dish.spice_level}/5 exceeds maximum {max_spice}/5.")

    if min_rating is not None and dish.rating < min_rating:
        violations.append(f"Rating {dish.rating:.1f} is below minimum {min_rating:.1f}.")

    eta = calculate_eta(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        prep_minutes=dish.prep_minutes,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        city=restaurant.city,
        address=delivery_address,
    )
    if max_eta_minutes is not None and eta["eta_minutes"] > max_eta_minutes:
        violations.append(f"Estimated ETA {eta['eta_minutes']} min exceeds {max_eta_minutes} min limit.")

    if restaurant.prompt_injection_detected:
        warnings.append("Untrusted text pattern detected and neutralized in restaurant description.")

    return {
        "eligible": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
        "eta": eta,
        "allergen_status": dish.allergen_status,
        "allergens_listed": dish.allergens_listed,
    }
