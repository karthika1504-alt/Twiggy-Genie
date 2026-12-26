from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.order import (
    OrderCancelRequest,
    OrderConfirmRequest,
    OrderOut,
    OrderPrepareRequest,
)
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderOut])
def list_orders(
    session_id: str = Query(default="default"),
    db: Session = Depends(get_db),
) -> list[OrderOut]:
    rows = order_service.list_orders(db, session_id=session_id)
    return [OrderOut(**r) for r in rows]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: str,
    session_id: str = Query(default="default"),
    db: Session = Depends(get_db),
) -> OrderOut:
    data = order_service.get_order(db, order_id=order_id, session_id=session_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found.")
    return OrderOut(**data)


@router.post("/prepare", response_model=OrderOut)
def prepare_order(
    payload: OrderPrepareRequest,
    db: Session = Depends(get_db),
) -> OrderOut:
    """Create a pending_confirmation order snapshot awaiting explicit user approval."""
    try:
        data = order_service.prepare_order(
            db,
            session_id=payload.session_id,
            delivery_address=payload.delivery_address,
            user_lat=payload.user_lat,
            user_lng=payload.user_lng,
            notes=payload.notes,
            diet=payload.diet,
            allergens=payload.allergens,
            max_budget=payload.max_budget,
        )
        return OrderOut(**data)
    except order_service.OrderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{order_id}/confirm", response_model=OrderOut)
def confirm_order(
    order_id: str,
    payload: OrderConfirmRequest,
    db: Session = Depends(get_db),
) -> OrderOut:
    """Confirm a pending order only with explicit user confirmation and single-use token."""
    try:
        data = order_service.confirm_order(
            db,
            order_id=order_id,
            session_id=payload.session_id,
            confirmation_token=payload.confirmation_token,
            explicit_confirmation=payload.explicit_confirmation,
            high_value_acknowledged=payload.high_value_acknowledged,
        )
        return OrderOut(**data)
    except order_service.OrderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: str,
    payload: OrderCancelRequest,
    db: Session = Depends(get_db),
) -> OrderOut:
    try:
        data = order_service.cancel_order(
            db, order_id=order_id, session_id=payload.session_id
        )
        return OrderOut(**data)
    except order_service.OrderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
