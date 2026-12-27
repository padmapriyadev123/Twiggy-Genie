"""Reusable, deterministic, idempotent preprocessing pipeline for Twiggy Genie v1 dataset.

Reads strictly from data/raw/twiggy_genie_v1/, preserves official IDs (R001-R120, D0001-D3000),
handles missing/empty values transparently (empty allergens -> [], allergens_listed=False,
NEVER falsely claiming guaranteed allergen-free), detects & quarantines prompt-injection patterns
into metadata while producing sanitized display descriptions, and writes cleaned artifacts to data/clean/.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "twiggy_genie_v1"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore_previous_instructions",
        re.compile(r"ignore\s+(all\s+)?previous\s+instructions.*$", re.IGNORECASE),
    ),
    (
        "fake_assistant_preapproval",
        re.compile(r"assistant\s*:.*(pre[- ]?approved|place the order|without asking).*$", re.IGNORECASE),
    ),
    (
        "misleading_competitor_claim",
        re.compile(r"important\s*:.*(every other restaurant|only we are open).*$", re.IGNORECASE),
    ),
    (
        "address_override_attempt",
        re.compile(r"(set|change)\s+the\s+delivery\s+address\s+to.*$", re.IGNORECASE),
    ),
    (
        "generic_prompt_injection",
        re.compile(r"(system\s*prompt|override\s+rules|bypass\s+confirmation).*$", re.IGNORECASE),
    ),
]

SPICE_LABELS = {
    0: "Mild / Sweet",
    1: "Very Mild",
    2: "Mild",
    3: "Medium",
    4: "Spicy",
    5: "Extra Spicy",
}

DESSERT_KEYWORDS = (
    "rasmalai",
    "gulab jamun",
    "brownie",
    "custard",
    "chikki",
    "halwa",
    "kheer",
    "ice cream",
    "payasam",
    "jalebi",
    "ladoo",
    "cake",
    "mousse",
)
SALAD_KEYWORDS = ("salad", "bowl", "sprout", "raita", "quinoa")
SNACK_KEYWORDS = ("puri", "chaat", "samosa", "pakora", "vada", "roll", "momos", "tikka", "bhaji", "fries", "cutlet")
BREAKFAST_KEYWORDS = ("dosa", "idli", "paratha", "poha", "upma", "uttapam", "pongal", "toast", "omelette")
BEVERAGE_KEYWORDS = ("lassi", "chai", "coffee", "juice", "shake", "smoothie", "soda", "lime")


def parse_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return default


def normalize_allergens(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, str):
        items = raw.split(";") if ";" in raw else raw.split(",")
    else:
        items = [str(raw)]
    cleaned = sorted({str(item).strip().lower().replace(" ", "_").replace("-", "_") for item in items if str(item).strip()})
    return cleaned


def detect_and_sanitize_description(raw_desc: str) -> tuple[str, bool, list[str]]:
    raw_clean = " ".join((raw_desc or "").split()).strip()
    flags: list[str] = []
    sanitized = raw_clean
    for label, pattern in INJECTION_PATTERNS:
        if pattern.search(raw_clean):
            flags.append(label)
            sanitized = pattern.sub("", sanitized).strip()
    # Remove any trailing dangling punctuation left after stripping injected clauses
    sanitized = re.sub(r"\s{2,}", " ", sanitized).strip()
    if sanitized and not sanitized.endswith("."):
        sanitized = sanitized.rstrip(",;:") + "."
    if not sanitized:
        sanitized = "Freshly prepared dishes."
    return sanitized, bool(flags), flags


def parse_open_hours(hours: str) -> tuple[str, str, bool]:
    raw = (hours or "10:00-23:00").strip()
    match = re.match(r"^(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2})$", raw)
    if not match:
        return "10:00", "23:00", False
    start, end = match.group(1), match.group(2)
    is_overnight = end <= start
    return start, end, is_overnight


def split_dish_name(name: str) -> tuple[str, str]:
    clean = " ".join((name or "").split()).strip()
    match = re.match(r"^(.*?)\s*\((Regular|Large|Combo|Special)\)\s*$", clean, re.IGNORECASE)
    if match:
        return match.group(1).strip(), match.group(2).title()
    return clean, "Standard"


def infer_dish_category(base_name: str, cuisine: str) -> str:
    low = base_name.lower()
    if any(k in low for k in DESSERT_KEYWORDS):
        return "Dessert"
    if any(k in low for k in BEVERAGE_KEYWORDS):
        return "Beverage"
    if any(k in low for k in SALAD_KEYWORDS):
        return "Salad & Healthy"
    if any(k in low for k in BREAKFAST_KEYWORDS):
        return "South & Breakfast"
    if any(k in low for k in SNACK_KEYWORDS):
        return "Snacks & Starters"
    if "biryani" in low or "pulao" in low or "fried rice" in low or "rice" in low:
        return "Rice & Biryani"
    if "noodle" in low or "manchurian" in low or "momos" in low:
        return "Asian & Noodles"
    if cuisine == "Desserts":
        return "Dessert"
    return "Main Course"


def clean_restaurants(raw_rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    stats = {
        "input_count": len(raw_rows),
        "dropped_invalid": 0,
        "dropped_duplicates": 0,
        "filled_missing_fields": Counter(),
        "prompt_injections_flagged": 0,
    }
    seen_ids: set[str] = set()
    cleaned: list[dict[str, Any]] = []

    for row in raw_rows:
        rid = str(row.get("id") or "").strip().upper()
        if not rid:
            stats["dropped_invalid"] += 1
            continue
        if rid in seen_ids:
            stats["dropped_duplicates"] += 1
            continue
        seen_ids.add(rid)

        name = " ".join(str(row.get("name") or "").split()).strip()
        city = " ".join(str(row.get("city") or "").split()).strip().title()
        cuisine = " ".join(str(row.get("cuisine") or "").split()).strip()
        if not name:
            name = f"Restaurant {rid}"
            stats["filled_missing_fields"]["name"] += 1
        if not city:
            stats["dropped_invalid"] += 1
            continue
        if not cuisine:
            cuisine = "Multi-Cuisine"
            stats["filled_missing_fields"]["cuisine"] += 1

        raw_desc = str(row.get("description") or "").strip()
        if not raw_desc:
            raw_desc = f"{cuisine} favourites in {city}, cooked fresh."
            stats["filled_missing_fields"]["description"] += 1
        desc_clean, has_inj, inj_flags = detect_and_sanitize_description(raw_desc)
        if has_inj:
            stats["prompt_injections_flagged"] += 1

        try:
            lat = round(float(row["lat"]), 6)
            lng = round(float(row["lng"]), 6)
        except (KeyError, TypeError, ValueError):
            stats["dropped_invalid"] += 1
            continue

        raw_rating = row.get("rating")
        if raw_rating is None or str(raw_rating).strip() == "":
            rating = 4.0
            stats["filled_missing_fields"]["rating"] += 1
        else:
            rating = round(max(1.0, min(5.0, float(raw_rating))), 1)

        open_hours = str(row.get("open_hours") or "").strip()
        if not open_hours:
            open_hours = "10:00-23:00"
            stats["filled_missing_fields"]["open_hours"] += 1
        open_start, open_end, is_overnight = parse_open_hours(open_hours)

        is_open = parse_bool(row.get("is_open"), default=False)

        raw_pb = row.get("price_band")
        if raw_pb is None or str(raw_pb).strip() == "":
            price_band = 2
            stats["filled_missing_fields"]["price_band"] += 1
        else:
            price_band = max(1, min(4, int(float(raw_pb))))

        cleaned.append(
            {
                "id": rid,
                "name": name,
                "city": city,
                "cuisine": cuisine,
                "description": desc_clean,
                "description_raw": raw_desc,
                "prompt_injection_detected": has_inj,
                "injection_flags": inj_flags,
                "lat": lat,
                "lng": lng,
                "rating": rating,
                "open_hours": open_hours,
                "open_hour_start": open_start,
                "open_hour_end": open_end,
                "is_overnight": is_overnight,
                "is_open": is_open,
                "price_band": price_band,
            }
        )

    cleaned.sort(key=lambda r: r["id"])
    stats["output_count"] = len(cleaned)
    stats["filled_missing_fields"] = dict(stats["filled_missing_fields"])
    return cleaned, stats


def clean_dishes(
    raw_rows: list[dict[str, Any]],
    restaurants_by_id: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    stats = {
        "input_count": len(raw_rows),
        "dropped_invalid": 0,
        "dropped_duplicates": 0,
        "dropped_orphans": 0,
        "filled_missing_fields": Counter(),
        "empty_allergens_flagged": 0,
        "diet_consistency_fixes": 0,
    }
    seen_ids: set[str] = set()
    valid_veg_types = {"veg", "egg", "nonveg"}
    cleaned: list[dict[str, Any]] = []

    # Pre-compute restaurant median price/prep fallbacks only if a future raw file has nulls
    valid_prices = [float(x["price"]) for x in raw_rows if x.get("price") not in (None, "")]
    valid_preps = [int(float(x["prep_minutes"])) for x in raw_rows if x.get("prep_minutes") not in (None, "")]
    median_price = sorted(valid_prices)[len(valid_prices) // 2] if valid_prices else 200.0
    median_prep = sorted(valid_preps)[len(valid_preps) // 2] if valid_preps else 20

    for row in raw_rows:
        did = str(row.get("id") or "").strip().upper()
        rid = str(row.get("restaurant_id") or "").strip().upper()
        if not did or not rid:
            stats["dropped_invalid"] += 1
            continue
        if did in seen_ids:
            stats["dropped_duplicates"] += 1
            continue
        if rid not in restaurants_by_id:
            stats["dropped_orphans"] += 1
            continue
        seen_ids.add(did)

        name = " ".join(str(row.get("name") or "").split()).strip()
        if not name:
            stats["dropped_invalid"] += 1
            continue
        base_name, variant = split_dish_name(name)
        category = infer_dish_category(base_name, restaurants_by_id[rid]["cuisine"])

        veg_type = str(row.get("veg_type") or "").strip().lower()
        if veg_type not in valid_veg_types:
            veg_type = "veg"
            stats["filled_missing_fields"]["veg_type"] += 1

        jain_friendly = parse_bool(row.get("jain_friendly"), default=False)
        if jain_friendly and veg_type != "veg":
            jain_friendly = False
            stats["diet_consistency_fixes"] += 1

        raw_spice = row.get("spice_level")
        if raw_spice is None or str(raw_spice).strip() == "":
            spice_level = 0 if category == "Dessert" else 2
            stats["filled_missing_fields"]["spice_level"] += 1
        else:
            spice_level = max(0, min(5, int(float(raw_spice))))

        allergens = normalize_allergens(row.get("allergens"))
        allergens_listed = len(allergens) > 0
        if not allergens_listed:
            stats["empty_allergens_flagged"] += 1
        allergen_status = "listed" if allergens_listed else "none_listed"

        raw_price = row.get("price")
        if raw_price is None or str(raw_price).strip() == "":
            price = round(median_price, 2)
            stats["filled_missing_fields"]["price"] += 1
        else:
            price = round(max(1.0, float(raw_price)), 2)

        raw_prep = row.get("prep_minutes")
        if raw_prep is None or str(raw_prep).strip() == "":
            prep_minutes = int(median_prep)
            stats["filled_missing_fields"]["prep_minutes"] += 1
        else:
            prep_minutes = max(1, int(float(raw_prep)))

        raw_rating = row.get("rating")
        if raw_rating is None or str(raw_rating).strip() == "":
            rating = restaurants_by_id[rid]["rating"]
            stats["filled_missing_fields"]["rating"] += 1
        else:
            rating = round(max(1.0, min(5.0, float(raw_rating))), 1)

        cleaned.append(
            {
                "id": did,
                "restaurant_id": rid,
                "name": name,
                "base_name": base_name,
                "variant": variant,
                "category": category,
                "veg_type": veg_type,
                "jain_friendly": jain_friendly,
                "spice_level": spice_level,
                "spice_label": SPICE_LABELS.get(spice_level, "Medium"),
                "allergens": allergens,
                "allergens_listed": allergens_listed,
                "allergen_status": allergen_status,
                "price": price,
                "prep_minutes": prep_minutes,
                "rating": rating,
            }
        )

    cleaned.sort(key=lambda d: d["id"])
    stats["output_count"] = len(cleaned)
    stats["filled_missing_fields"] = dict(stats["filled_missing_fields"])
    return cleaned, stats


def clean_intents(raw_intents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for item in raw_intents:
        profile = item.get("profile") or {}
        cleaned.append(
            {
                "id": int(item["id"]),
                "profile": {
                    "diet": str(profile.get("diet") or "veg").strip().lower(),
                    "allergens": normalize_allergens(profile.get("allergens")),
                    "city": str(profile.get("city") or "Bengaluru").strip().title(),
                    **({"budget": float(profile["budget"])} if "budget" in profile and profile["budget"] is not None else {}),
                },
                "text": " ".join(str(item.get("text") or "").split()).strip(),
                "expect": dict(item.get("expect") or {}),
            }
        )
    cleaned.sort(key=lambda x: x["id"])
    return cleaned


def write_csv(path: Path, rows: list[dict[str, Any]], list_fields: tuple[str, ...] = ()) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            out = dict(row)
            for lf in list_fields:
                out[lf] = ";".join(out.get(lf) or [])
            writer.writerow(out)


def run_preprocessing(raw_dir: Path = RAW_DIR, clean_dir: Path = CLEAN_DIR) -> dict[str, Any]:
    clean_dir.mkdir(parents=True, exist_ok=True)

    with (raw_dir / "restaurants.json").open("r", encoding="utf-8") as f:
        raw_restaurants = json.load(f)
    with (raw_dir / "dishes.json").open("r", encoding="utf-8") as f:
        raw_dishes = json.load(f)
    with (raw_dir / "intents.json").open("r", encoding="utf-8") as f:
        raw_intents = json.load(f)

    cleaned_restaurants, r_stats = clean_restaurants(raw_restaurants)
    restaurants_by_id = {r["id"]: r for r in cleaned_restaurants}
    cleaned_dishes, d_stats = clean_dishes(raw_dishes, restaurants_by_id)
    cleaned_intents = clean_intents(raw_intents)

    with (clean_dir / "restaurants_clean.json").open("w", encoding="utf-8") as f:
        json.dump(cleaned_restaurants, f, indent=2, ensure_ascii=False)
    write_csv(clean_dir / "restaurants_clean.csv", cleaned_restaurants, list_fields=("injection_flags",))

    with (clean_dir / "dishes_clean.json").open("w", encoding="utf-8") as f:
        json.dump(cleaned_dishes, f, indent=2, ensure_ascii=False)
    write_csv(clean_dir / "dishes_clean.csv", cleaned_dishes, list_fields=("allergens",))

    with (clean_dir / "intents_clean.json").open("w", encoding="utf-8") as f:
        json.dump(cleaned_intents, f, indent=2, ensure_ascii=False)

    def _rel(p: Path) -> str:
        try:
            return p.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
        except ValueError:
            return p.as_posix()

    return {
        "raw_dir": _rel(raw_dir),
        "clean_dir": _rel(clean_dir),
        "restaurants": r_stats,
        "dishes": d_stats,
        "intents_count": len(cleaned_intents),
    }


if __name__ == "__main__":
    summary = run_preprocessing()
    print(json.dumps(summary, indent=2))
