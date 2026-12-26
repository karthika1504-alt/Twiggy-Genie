from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.dish import DishListResponse, DishOut
from app.services import filtering

router = APIRouter(prefix="/dishes", tags=["dishes"])


@router.get("", response_model=DishListResponse)
def list_dishes(
    query: str | None = Query(default=None),
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    restaurant_id: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    allergens: str | None = Query(default=None, description="Comma-separated allergens to exclude"),
    max_price: int | None = Query(default=None, ge=0),
    min_price: int | None = Query(default=None, ge=0),
    min_spice: int | None = Query(default=None, ge=1, le=5),
    max_spice: int | None = Query(default=None, ge=1, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    open_only: bool = Query(default=True),
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=50),
    db: Session = Depends(get_db),
) -> DishListResponse:
    excluded = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else []
    rows = filtering.search_dishes(
        db,
        query=query,
        city=city,
        cuisine=cuisine,
        restaurant_id=restaurant_id,
        diet=diet,
        jain_only=jain_only,
        exclude_allergens=excluded,
        max_price=max_price,
        min_price=min_price,
        min_spice=min_spice,
        max_spice=max_spice,
        max_eta_minutes=max_eta_minutes,
        open_only=open_only,
        user_lat=user_lat,
        user_lng=user_lng,
        limit=limit,
    )
    return DishListResponse(total=len(rows), dishes=[DishOut(**r) for r in rows])


@router.get("/recommendations", response_model=DishListResponse)
def get_recommendations(
    mood: str | None = Query(default=None),
    city: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    allergens: str | None = Query(default=None),
    budget: int | None = Query(default=None, ge=0),
    spice_preference: int | None = Query(default=None, ge=1, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
) -> DishListResponse:
    excluded = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else []
    rows = filtering.recommend_dishes(
        db,
        mood=mood,
        city=city,
        diet=diet,
        exclude_allergens=excluded,
        budget=budget,
        spice_preference=spice_preference,
        max_eta_minutes=max_eta_minutes,
        user_lat=user_lat,
        user_lng=user_lng,
        limit=limit,
    )
    return DishListResponse(total=len(rows), dishes=[DishOut(**r) for r in rows])
