"""Authenticated cart and checkout confirmation routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas import (
    CartAddressRequest,
    CartItemAddRequest,
    CartItemUpdateRequest,
    PrepareCheckoutRequest,
)
from backend.app.security import get_current_user
from backend.app.services import commerce

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get("")
def get_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return commerce.serialize_cart(db, current_user)


@router.post("/items")
def add_item(
    payload: CartItemAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.add_to_cart(
            db,
            current_user,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
            replace_existing_restaurant=payload.replace_existing_restaurant,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"message": exc.message, "code": exc.code, **exc.details},
        ) from exc


@router.patch("/items/{item_id}")
def update_item(
    item_id: str,
    payload: CartItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.update_cart_item_quantity(db, current_user, item_id, payload.quantity)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("/items/{item_id}")
def delete_item(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.remove_cart_item(db, current_user, item_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("")
def clear_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return commerce.clear_cart(db, current_user)


@router.put("/address")
def set_address(
    payload: CartAddressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return commerce.update_cart_address(
        db,
        current_user,
        delivery_address=payload.delivery_address,
        delivery_lat=payload.delivery_lat,
        delivery_lng=payload.delivery_lng,
    )


@router.post("/validate")
def validate_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cart = commerce.serialize_cart(db, current_user)
    return {
        "valid": cart["can_checkout"],
        "dietary_check_passed": cart["dietary_check_passed"],
        "warnings": cart["warnings"],
        "blocking_issues": cart["blocking_issues"],
        "total": cart["total"],
        "requires_high_value_reconfirm": cart["requires_high_value_reconfirm"],
        "eta": cart["eta"],
    }


@router.post("/prepare-checkout")
def prepare_checkout(
    payload: PrepareCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.prepare_checkout_confirmation(
            db,
            current_user,
            delivery_address=payload.delivery_address,
            delivery_lat=payload.delivery_lat,
            delivery_lng=payload.delivery_lng,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"message": exc.message, "code": exc.code, **exc.details},
        ) from exc
