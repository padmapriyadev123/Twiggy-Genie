"""Authenticated orders and simulated delivery lifecycle routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas import PlaceOrderRequest
from backend.app.security import get_current_user
from backend.app.services import commerce

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("")
def list_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = commerce.list_orders(db, current_user)
    return {"orders": orders, "total": len(orders), "is_simulated_tracking": True}


@router.post("", status_code=status.HTTP_201_CREATED)
def place_order(
    payload: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.place_order(
            db,
            current_user,
            confirmation_id=payload.confirmation_id,
            confirmed=payload.confirmed,
            reconfirm_high_value=payload.reconfirm_high_value,
            idempotency_key=payload.idempotency_key,
        )
    except commerce.CommerceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"message": exc.message, "code": exc.code, **exc.details},
        ) from exc


@router.get("/{order_id}")
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.get_order_status(db, current_user, order_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{order_id}/advance")
def advance_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.advance_order_status(db, current_user, order_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.cancel_order(db, current_user, order_id)
    except commerce.CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
