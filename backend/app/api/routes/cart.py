from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.cart import CartAddRequest, CartSummaryOut, CartUpdateRequest
from app.services import cart_service

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartSummaryOut)
def get_cart(
    session_id: str = Query(default="default"),
    user_lat: float | None = Query(default=None),
    user_lng: float | None = Query(default=None),
    db: Session = Depends(get_db),
) -> CartSummaryOut:
    data = cart_service.get_cart_summary(
        db, session_id=session_id, user_lat=user_lat, user_lng=user_lng
    )
    return CartSummaryOut(**data)


@router.post("/items", response_model=CartSummaryOut)
def add_item(
    payload: CartAddRequest,
    db: Session = Depends(get_db),
) -> CartSummaryOut:
    try:
        data = cart_service.add_to_cart(
            db,
            session_id=payload.session_id,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
            diet=payload.diet,
            allergens=payload.allergens,
            allow_allergen_override=payload.allow_allergen_override,
        )
        return CartSummaryOut(**data)
    except cart_service.CartError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/items/{dish_id}", response_model=CartSummaryOut)
def update_item(
    dish_id: str,
    payload: CartUpdateRequest,
    db: Session = Depends(get_db),
) -> CartSummaryOut:
    try:
        data = cart_service.update_cart_item(
            db,
            session_id=payload.session_id,
            dish_id=dish_id,
            quantity=payload.quantity,
        )
        return CartSummaryOut(**data)
    except cart_service.CartError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/items/{dish_id}", response_model=CartSummaryOut)
def remove_item(
    dish_id: str,
    session_id: str = Query(default="default"),
    db: Session = Depends(get_db),
) -> CartSummaryOut:
    try:
        data = cart_service.remove_cart_item(
            db, session_id=session_id, dish_id=dish_id
        )
        return CartSummaryOut(**data)
    except cart_service.CartError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("", response_model=CartSummaryOut)
def clear_cart(
    session_id: str = Query(default="default"),
    db: Session = Depends(get_db),
) -> CartSummaryOut:
    data = cart_service.clear_cart(db, session_id=session_id)
    return CartSummaryOut(**data)
