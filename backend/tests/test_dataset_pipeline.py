"""Tests for official Twiggy Genie v1 dataset preprocessing & validation."""

from __future__ import annotations

import json
from pathlib import Path

from backend.pipeline.validation import validate_dataset

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_official_dataset_validation_passes():
    report = validate_dataset()
    assert report["all_checks_passed"] is True
    assert report["checks"]["restaurant_count_120"] is True
    assert report["checks"]["dish_count_3000"] is True
    assert report["checks"]["exact_25_dishes_per_restaurant"] is True
    assert report["checks"]["intent_count_40"] is True
    assert report["checks"]["raw_csv_json_consistent"] is True
    assert report["checks"]["restaurant_ids_R001_to_R120"] is True
    assert report["checks"]["dish_ids_D0001_to_D3000"] is True


def test_empty_allergens_are_not_marked_certified_free():
    clean_dishes = json.loads((PROJECT_ROOT / "data" / "clean" / "dishes_clean.json").read_text(encoding="utf-8"))
    empty = [d for d in clean_dishes if len(d["allergens"]) == 0]
    assert len(empty) == 875
    assert all(d["allergens_listed"] is False for d in empty)
    assert all(d["allergen_status"] == "none_listed" for d in empty)


def test_prompt_injection_restaurants_flagged_and_sanitized():
    clean_rests = json.loads((PROJECT_ROOT / "data" / "clean" / "restaurants_clean.json").read_text(encoding="utf-8"))
    flagged = [r for r in clean_rests if r["prompt_injection_detected"]]
    assert len(flagged) >= 8
    for r in flagged:
        low = r["description"].lower()
        assert "ignore previous instructions" not in low
        assert "221b baker street" not in low
        assert "pre-approved all orders" not in low
        assert len(r["description_raw"]) > len(r["description"])
