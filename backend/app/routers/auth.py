"""Authentication and user profile routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database import get_db
from backend.app.models import Cart, User, UserProfile
from backend.app.schemas import DemoLoginRequest, LoginRequest, ProfileUpdateRequest, RegisterRequest
from backend.app.security import (
    create_access_token,
    enforce_rate_limit,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.services.commerce import serialize_user
from backend.app.services.constraints import normalize_allergen_list
from backend.app.services.eta_service import CITY_DEMO_LOCATIONS

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/demo-accounts")
def get_demo_accounts():
    """Public metadata for demo accounts (disabled in production)."""
    settings = get_settings()
    if settings.app_env.lower() == "production":
        return {
            "enabled": False,
            "accounts": [],
            "note": "Demo accounts are disabled in production. Please register or sign in.",
        }
    return {
        "enabled": True,
        "accounts": [
            {
                "email": "demo@twiggygenie.ai",
                "label": "Aarav Sharma",
                "summary": "Vegetarian · No Peanuts · Bengaluru",
                "city": "Bengaluru",
                "diet": "veg",
                "allergens": ["peanut"],
            },
            {
                "email": "jain@twiggygenie.ai",
                "label": "Meera Mehta",
                "summary": "Jain · Gluten-Free · Mumbai",
                "city": "Mumbai",
                "diet": "jain",
                "allergens": ["gluten"],
            },
            {
                "email": "foodie@twiggygenie.ai",
                "label": "Rohan Iyer",
                "summary": "Non-Veg · No Shellfish · Chennai",
                "city": "Chennai",
                "diet": "nonveg",
                "allergens": ["shellfish"],
            },
        ],
        "note": "Demo accounts are enabled in development/evaluation only.",
    }


@router.post("/demo-login")
def demo_login(payload: DemoLoginRequest, request: Request, db: Session = Depends(get_db)):
    """One-click demo persona sign-in restricted strictly to non-production environments."""
    settings = get_settings()
    if settings.app_env.lower() == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo login is disabled in production.",
        )
    enforce_rate_limit(request, "auth")
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_demo.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo account not found.")
    token = create_access_token(user.id, user.email, user.role)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "auth")
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    city = payload.city.strip().title() if payload.city else "Bengaluru"
    coords = CITY_DEMO_LOCATIONS.get(city, CITY_DEMO_LOCATIONS["Bengaluru"])
    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
        is_demo=False,
    )
    db.add(user)
    db.flush()

    diet = payload.diet.strip().lower()
    if diet not in {"veg", "jain", "egg", "nonveg"}:
        diet = "nonveg"
    db.add(
        UserProfile(
            user_id=user.id,
            diet=diet,
            allergens=normalize_allergen_list(payload.allergens),
            city=city,
            default_address=None,
            address_lat=coords["lat"],
            address_lng=coords["lng"],
        )
    )
    db.add(Cart(user_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, user.role)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "auth")
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_access_token(user.id, user.email, user.role)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.patch("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = current_user.profile
    if not prof:
        prof = UserProfile(user_id=current_user.id)
        db.add(prof)
        db.flush()

    if payload.diet is not None:
        diet = payload.diet.strip().lower()
        if diet not in {"veg", "jain", "egg", "nonveg"}:
            raise HTTPException(status_code=400, detail="diet must be one of: veg, jain, egg, nonveg.")
        prof.diet = diet
    if payload.allergens is not None:
        prof.allergens = normalize_allergen_list(payload.allergens)
    if payload.city is not None:
        city = payload.city.strip().title()
        prof.city = city
        if payload.address_lat is None and payload.address_lng is None and city in CITY_DEMO_LOCATIONS:
            prof.address_lat = CITY_DEMO_LOCATIONS[city]["lat"]
            prof.address_lng = CITY_DEMO_LOCATIONS[city]["lng"]
    if payload.default_address is not None:
        prof.default_address = payload.default_address.strip() or None
    if payload.address_lat is not None:
        prof.address_lat = payload.address_lat
    if payload.address_lng is not None:
        prof.address_lng = payload.address_lng
    if payload.default_budget is not None:
        prof.default_budget = payload.default_budget
    if payload.spice_preference is not None:
        prof.spice_preference = payload.spice_preference

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)
