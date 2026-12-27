"""Cross-restaurant dish search and deterministic filtering routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.services import commerce

router = APIRouter(prefix="/dishes", tags=["Dishes"])


@router.get("")
def search_dishes(
    query: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    cuisine: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    diet: Optional[str] = Query(default=None),
    veg_type: Optional[str] = Query(default=None),
    jain_friendly: Optional[bool] = Query(default=None),
    exclude_allergens: Optional[str] = Query(default=None, description="Comma-separated allergens"),
    max_price: Optional[float] = Query(default=None, ge=0),
    max_total_budget: Optional[float] = Query(default=None, ge=0, description="Complete total budget incl. GST + delivery fee"),
    min_price: Optional[float] = Query(default=None, ge=0),
    min_spice: Optional[int] = Query(default=None, ge=0, le=5),
    max_spice: Optional[int] = Query(default=None, ge=0, le=5),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    max_prep_minutes: Optional[int] = Query(default=None, ge=1),
    max_eta_minutes: Optional[int] = Query(default=None, ge=1),
    open_only: bool = Query(default=True),
    sort_by: str = Query(default="rating"),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    dest_lat: Optional[float] = Query(default=None),
    dest_lng: Optional[float] = Query(default=None),
    delivery_address: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    alg_list = [a.strip() for a in exclude_allergens.split(",") if a.strip()] if exclude_allergens else []
    return commerce.search_dishes(
        db,
        query=query,
        city=city,
        cuisine=cuisine,
        category=category,
        veg_type=veg_type,
        diet=diet,
        jain_friendly=jain_friendly,
        exclude_allergens=alg_list,
        max_price=max_price,
        max_total_budget=max_total_budget,
        min_price=min_price,
        min_spice=min_spice,
        max_spice=max_spice,
        min_rating=min_rating,
        max_prep_minutes=max_prep_minutes,
        max_eta_minutes=max_eta_minutes,
        open_only=open_only,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        delivery_address=delivery_address,
    )
