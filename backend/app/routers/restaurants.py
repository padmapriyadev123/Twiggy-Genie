"""Restaurant discovery, details, menu, and metadata routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Dish, Restaurant
from backend.app.services import commerce
from backend.app.services.eta_service import CITY_DEMO_LOCATIONS

router = APIRouter(tags=["Restaurants"])


@router.get("/meta")
def get_catalog_meta(db: Session = Depends(get_db)):
    cities = [row[0] for row in db.query(Restaurant.city).distinct().order_by(Restaurant.city).all()]
    cuisines = [row[0] for row in db.query(Restaurant.cuisine).distinct().order_by(Restaurant.cuisine).all()]
    categories = [row[0] for row in db.query(Dish.category).distinct().order_by(Dish.category).all()]
    restaurant_count = db.query(func.count(Restaurant.id)).scalar() or 0
    open_count = db.query(func.count(Restaurant.id)).filter(Restaurant.is_open.is_(True)).scalar() or 0
    dish_count = db.query(func.count(Dish.id)).scalar() or 0
    return {
        "cities": cities,
        "cuisines": cuisines,
        "categories": categories,
        "allergens": ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"],
        "counts": {"restaurants": restaurant_count, "open_restaurants": open_count, "dishes": dish_count},
        "demo_locations": CITY_DEMO_LOCATIONS,
    }


@router.get("/restaurants")
def list_restaurants(
    query: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    cuisine: Optional[str] = Query(default=None),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    price_band: Optional[int] = Query(default=None, ge=1, le=4),
    open_only: bool = Query(default=False),
    sort_by: str = Query(default="rating"),
    limit: int = Query(default=40, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
    dest_lat: Optional[float] = Query(default=None),
    dest_lng: Optional[float] = Query(default=None),
    delivery_address: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return commerce.list_restaurants(
        db,
        query=query,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        price_band=price_band,
        open_only=open_only,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        delivery_address=delivery_address,
    )


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(
    restaurant_id: str,
    dest_lat: Optional[float] = Query(default=None),
    dest_lng: Optional[float] = Query(default=None),
    delivery_address: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    try:
        return commerce.get_restaurant_details(
            db,
            restaurant_id,
            dest_lat=dest_lat,
            dest_lng=dest_lng,
            delivery_address=delivery_address,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    query: Optional[str] = Query(default=None),
    diet: Optional[str] = Query(default=None),
    jain_friendly: Optional[bool] = Query(default=None),
    exclude_allergens: Optional[str] = Query(default=None, description="Comma-separated allergens"),
    max_price: Optional[float] = Query(default=None, ge=0),
    min_spice: Optional[int] = Query(default=None, ge=0, le=5),
    max_spice: Optional[int] = Query(default=None, ge=0, le=5),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    max_prep_minutes: Optional[int] = Query(default=None, ge=1),
    max_eta_minutes: Optional[int] = Query(default=None, ge=1),
    dest_lat: Optional[float] = Query(default=None),
    dest_lng: Optional[float] = Query(default=None),
    delivery_address: Optional[str] = Query(default=None),
    include_ineligible: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    alg_list = [a.strip() for a in exclude_allergens.split(",") if a.strip()] if exclude_allergens else []
    try:
        return commerce.get_menu(
            db,
            restaurant_id,
            query=query,
            diet=diet,
            jain_friendly=jain_friendly,
            exclude_allergens=alg_list,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            min_rating=min_rating,
            max_prep_minutes=max_prep_minutes,
            max_eta_minutes=max_eta_minutes,
            dest_lat=dest_lat,
            dest_lng=dest_lng,
            delivery_address=delivery_address,
            include_ineligible=include_ineligible,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
