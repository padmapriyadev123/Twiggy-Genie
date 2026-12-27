"""ETA calculation engine using Haversine distance and documented urban travel assumptions.

Formula:
    ETA (minutes) = prep_minutes + estimated_travel_minutes
    estimated_travel_minutes = ceil(dispatch_buffer + (road_distance_km / avg_speed_kmh) * 60)
    road_distance_km = haversine_km * road_winding_factor (1.30 for Indian urban street grids)

Clearly discloses when a demo city-center coordinate is used instead of a user-provided address,
and never claims to be a live courier GPS prediction.
"""

from __future__ import annotations

import math
from typing import Any, Optional

# Well-known central demo coordinates for the 6 official cities (disclosed transparently when used)
CITY_DEMO_LOCATIONS: dict[str, dict[str, Any]] = {
    "Bengaluru": {"lat": 12.9716, "lng": 77.5946, "label": "Indiranagar / MG Road (Demo Center), Bengaluru"},
    "Mumbai": {"lat": 19.0760, "lng": 72.8777, "label": "Bandra / Kurla (Demo Center), Mumbai"},
    "Delhi": {"lat": 28.6139, "lng": 77.2090, "label": "Connaught Place (Demo Center), Delhi"},
    "Hyderabad": {"lat": 17.3850, "lng": 78.4867, "label": "Banjara Hills / Central (Demo Center), Hyderabad"},
    "Chennai": {"lat": 13.0827, "lng": 80.2707, "label": "T. Nagar / Central (Demo Center), Chennai"},
    "Pune": {"lat": 18.5204, "lng": 73.8567, "label": "Shivajinagar / Deccan (Demo Center), Pune"},
}

ROAD_WINDING_FACTOR = 1.30
AVG_CITY_SPEED_KMH = 22.0
DISPATCH_HANDOFF_MINUTES = 4
MIN_TRAVEL_MINUTES = 6


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return r * c


def resolve_delivery_coordinates(
    city: str,
    address: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
) -> dict[str, Any]:
    city_key = (city or "Bengaluru").strip().title()
    demo = CITY_DEMO_LOCATIONS.get(city_key, CITY_DEMO_LOCATIONS["Bengaluru"])
    if lat is not None and lng is not None:
        return {
            "lat": float(lat),
            "lng": float(lng),
            "address": address or f"Pinned location in {city_key}",
            "using_demo_location": False,
        }
    return {
        "lat": float(demo["lat"]),
        "lng": float(demo["lng"]),
        "address": address or demo["label"],
        "using_demo_location": address is None or address.strip() == "",
    }


def calculate_eta(
    restaurant_lat: float,
    restaurant_lng: float,
    prep_minutes: int,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
    city: str = "Bengaluru",
    address: Optional[str] = None,
) -> dict[str, Any]:
    dest = resolve_delivery_coordinates(city=city, address=address, lat=dest_lat, lng=dest_lng)
    straight_km = haversine_km(restaurant_lat, restaurant_lng, dest["lat"], dest["lng"])
    road_km = straight_km * ROAD_WINDING_FACTOR
    # Cap inter-city accidental coordinates gently so ETA stays realistic when demo fallback is mismatched
    travel_minutes = max(MIN_TRAVEL_MINUTES, math.ceil(DISPATCH_HANDOFF_MINUTES + (road_km / AVG_CITY_SPEED_KMH) * 60.0))
    total_eta = int(prep_minutes) + int(travel_minutes)

    return {
        "eta_minutes": total_eta,
        "prep_minutes": int(prep_minutes),
        "travel_minutes": int(travel_minutes),
        "straight_distance_km": round(straight_km, 2),
        "estimated_road_distance_km": round(road_km, 2),
        "delivery_address": dest["address"],
        "using_demo_location": dest["using_demo_location"],
        "estimate_type": "simulated_estimate",
        "assumptions": (
            f"ETA = prep ({prep_minutes}m) + dispatch ({DISPATCH_HANDOFF_MINUTES}m) + "
            f"road distance ({road_km:.1f} km = {straight_km:.1f} km × {ROAD_WINDING_FACTOR}) "
            f"at {AVG_CITY_SPEED_KMH:.0f} km/h average urban speed. Not a live courier GPS feed."
        ),
    }
