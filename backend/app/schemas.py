"""Pydantic v2 API schemas for Twiggy Genie."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=160)
    city: str = Field(default="Bengaluru")
    diet: str = Field(default="nonveg")
    allergens: list[str] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        val = v.strip().lower()
        if "@" not in val or "." not in val.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return val


class LoginRequest(BaseModel):
    email: str
    password: str


class DemoLoginRequest(BaseModel):
    email: str


class ProfileUpdateRequest(BaseModel):
    diet: Optional[str] = None
    allergens: Optional[list[str]] = None
    city: Optional[str] = None
    default_address: Optional[str] = None
    address_lat: Optional[float] = None
    address_lng: Optional[float] = None
    default_budget: Optional[float] = Field(default=None, ge=0)
    spice_preference: Optional[int] = Field(default=None, ge=0, le=5)


class CartItemAddRequest(BaseModel):
    dish_id: str = Field(..., min_length=2, max_length=16)
    quantity: int = Field(default=1, ge=1, le=50)
    replace_existing_restaurant: bool = False


class CartItemUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class CartAddressRequest(BaseModel):
    delivery_address: str = Field(..., min_length=3, max_length=400)
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None


class PrepareCheckoutRequest(BaseModel):
    delivery_address: Optional[str] = None
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=8, max_length=128)
    confirmed: bool = Field(...)
    reconfirm_high_value: bool = Field(default=False)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None
    city: Optional[str] = None
    delivery_address: Optional[str] = None
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    override_profile: Optional[dict[str, Any]] = None  # Used only for authorized eval/testing


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_demo: bool
    created_at: datetime
    profile: dict[str, Any]


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
