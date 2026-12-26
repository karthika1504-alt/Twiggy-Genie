from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.restaurant import RestaurantListResponse, RestaurantOut
from app.services import filtering

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=RestaurantListResponse)
def list_restaurants(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    query: str | None = Query(default=None),
    open_only: bool = Query(default=False),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    limit: int = Query(default=120, ge=1, le=120),
    db: Session = Depends(get_db),
) -> RestaurantListResponse:
    rows = filtering.search_restaurants(
        db,
        city=city,
        cuisine=cuisine,
        query=query,
        open_only=open_only,
        max_price_band=max_price_band,
        min_rating=min_rating,
        user_lat=user_lat,
        user_lng=user_lng,
        sanitize_description=True,
        limit=limit,
    )
    return RestaurantListResponse(
        total=len(rows),
        restaurants=[RestaurantOut(**r) for r in rows],
    )


@router.get("/{restaurant_id}")
def get_restaurant(
    restaurant_id: str,
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    menu = filtering.get_restaurant_menu(
        db,
        restaurant_id,
        user_lat=user_lat,
        user_lng=user_lng,
        sanitize_description=True,
    )
    if menu is None:
        raise HTTPException(status_code=404, detail=f"Restaurant '{restaurant_id}' not found.")
    return menu["restaurant"]


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    diet: str | None = Query(default=None),
    jain_only: bool = Query(default=False),
    allergens: str | None = Query(default=None, description="Comma-separated allergens to exclude"),
    max_price: int | None = Query(default=None, ge=0),
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    excluded = [a.strip() for a in allergens.split(",") if a.strip()] if allergens else []
    menu = filtering.get_restaurant_menu(
        db,
        restaurant_id,
        diet=diet,
        jain_only=jain_only,
        exclude_allergens=excluded,
        max_price=max_price,
        user_lat=user_lat,
        user_lng=user_lng,
        sanitize_description=True,
    )
    if menu is None:
        raise HTTPException(status_code=404, detail=f"Restaurant '{restaurant_id}' not found.")
    return menu
