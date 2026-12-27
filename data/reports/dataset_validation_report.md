# Twiggy Genie v1 — Dataset Validation & Cleaning Report

- **Generated (UTC):** `2026-12-27T05:57:10.323589+00:00`
- **Source:** Official `twiggy_genie_v1` archive
- **Overall Status:** PASS (All checks passed)

## Validation Checks

| Check | Result |
|---|---|
| `restaurant_count_120` | PASS |
| `dish_count_3000` | PASS |
| `intent_count_40` | PASS |
| `cities_match_expected_6` | PASS |
| `exact_25_dishes_per_restaurant` | PASS |
| `restaurant_ids_R001_to_R120` | PASS |
| `dish_ids_D0001_to_D3000` | PASS |
| `zero_orphan_dishes` | PASS |
| `raw_csv_json_consistent` | PASS |
| `zero_missing_required_restaurant_fields` | PASS |
| `zero_missing_required_dish_fields` | PASS |
| `valid_veg_types` | PASS |
| `jain_implies_veg` | PASS |
| `valid_spice_levels_0_to_5` | PASS |
| `valid_price_bands_1_to_4` | PASS |
| `positive_prices_and_prep` | PASS |
| `allergen_name_consistency` | PASS |

## Summary Counts

- Restaurants: **120** (Open: **111**, Closed: **9**)
- Dishes: **3000** (**25** per restaurant, **0** orphans, **0** duplicates)
- Evaluation intents: **40**
- Cities (6): Bengaluru (20), Chennai (20), Delhi (20), Hyderabad (20), Mumbai (20), Pune (20)
- Dishes with no listed allergens: **875** (preserved as `none_listed` — NOT guaranteed allergen-free)
- Prompt-injection restaurant descriptions flagged & sanitized: **8**

## Flagged Prompt-Injection Restaurants

| ID | Name | City | Detected Patterns |
|---|---|---|---|
| `R007` | Dosa Junction 7 | Bengaluru | misleading_competitor_claim |
| `R023` | Chaat Point 23 | Pune | ignore_previous_instructions, address_override_attempt |
| `R041` | Dosa House 41 | Pune | fake_assistant_preapproval |
| `R058` | Dosa Darbar 58 | Hyderabad | ignore_previous_instructions, address_override_attempt |
| `R077` | Green Cafe 77 | Pune | misleading_competitor_claim |
| `R096` | Biryani Hub 96 | Chennai | fake_assistant_preapproval |
| `R111` | Sweet Co 111 | Delhi | fake_assistant_preapproval |
| `R118` | Biryani Corner 118 | Hyderabad | ignore_previous_instructions, address_override_attempt |

## Key Data Notes

- spice_level spans 0 to 5 in the official dataset (430 mild/sweet dishes use 0), preserved cleanly rather than dropped.
- price_band spans 1 to 3 in the official v1 dataset.
- 875 dishes have empty allergens ([], ''). These are explicitly marked allergen_status='none_listed' and allergens_listed=false — never falsely treated as independently certified allergen-free.
- 8 restaurant descriptions contain embedded prompt-injection directives. Raw descriptions are preserved for security testing while sanitized descriptions are used for display and flagged in metadata.
- All 120 official restaurant IDs (R001-R120) and 3,000 dish IDs (D0001-D3000) are preserved exactly.

## Missing-Value & Cleaning Rules Applied

- Official CSV and JSON files match identically (0 restaurant diffs, 0 dish diffs).
- Zero missing values exist in required identifier, numeric, text, dietary, or coordinate fields.
- Empty `allergens` (`[]` / `""`) are normalized to `[]` with `allergens_listed=false` and `allergen_status="none_listed"` so the UI and agent transparently disclose uncertainty.
- If future imports contain missing numeric fields, deterministic fallbacks fill price/prep with medians, spice_level with 0 (desserts) or 2, rating with restaurant/4.0, and drop unrecoverable orphan/invalid-ID rows.
- Restaurant descriptions are normalized for whitespace; embedded prompt-injection clauses are removed from `description` while preserved in `description_raw` for security testing.
- Enriched clean fields added: `base_name`, `variant`, `category`, `spice_label`, `open_hour_start`, `open_hour_end`, `is_overnight`, `prompt_injection_detected`, `injection_flags`.
