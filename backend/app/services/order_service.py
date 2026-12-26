"""Two-phase order lifecycle enforcing explicit user confirmation and safety checks."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.agent.guardrails import (
    detect_prompt_injection,
    find_allergen_conflicts,
    is_diet_compatible,
)
from app.config import get_settings
from app.models import ChatSession, Order, Restaurant
from app.services.cart_service import clear_cart, get_cart_summary


class OrderError(ValueError):
    """Domain validation error for order preparation/confirmation."""


def _serialize_order(db: Session, order: Order, include_token: bool = False) -> dict:
    settings = get_settings()
    restaurant = db.get(Restaurant, order.restaurant_id)
    return {
        "id": order.id,
        "session_id": order.session_id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else order.restaurant_id,
        "status": order.status,
        "items": list(order.items or []),
        "total_amount": order.total_amount,
        "eta_minutes": order.eta_minutes,
        "delivery_address": order.delivery_address,
        "requires_high_value_confirmation": order.total_amount > settings.high_value_order_threshold,
        "confirmation_token": order.confirmation_token if (include_token and order.status == "pending_confirmation") else None,
        "notes": order.notes,
        "created_at": order.created_at,
        "confirmed_at": order.confirmed_at,
    }


def prepare_order(
    db: Session,
    *,
    session_id: str = "default",
    delivery_address: str = "",
    user_lat: float | None = None,
    user_lng: float | None = None,
    notes: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_budget: int | None = None,
) -> dict:
    """Create a pending_confirmation order snapshot. Never places the order automatically."""
    settings = get_settings()
    cart = get_cart_summary(
        db, session_id=session_id, user_lat=user_lat, user_lng=user_lng
    )
    if not cart["items"]:
        raise OrderError("Your cart is empty. Add at least one dish before preparing an order.")

    restaurant = db.get(Restaurant, cart["restaurant_id"])
    if restaurant is None:
        raise OrderError("Restaurant for cart items no longer exists.")
    if not restaurant.is_open:
        raise OrderError(
            f"Cannot place order: {restaurant.name} ({restaurant.id}) is currently closed."
        )

    # Re-verify diet & allergen safety right before checkout
    for item in cart["items"]:
        if diet and not is_diet_compatible(diet, item["veg_type"], item["jain_friendly"]):
            raise OrderError(
                f"Order blocked for dietary safety ({diet}): '{item['dish_name']}' is not compatible."
            )
        conflicts = find_allergen_conflicts(allergens, item["allergens"], item["dish_name"])
        if conflicts:
            raise OrderError(
                f"Order blocked for allergen safety: '{item['dish_name']}' contains/may contain {', '.join(conflicts)}."
            )

    if max_budget is not None and cart["total_amount"] > int(max_budget):
        raise OrderError(
            f"Cart total ₹{cart['total_amount']} exceeds your budget of ₹{max_budget}."
        )

    # Guard against injected delivery addresses (e.g. "221B Baker Street")
    clean_address = (delivery_address or "").strip()
    if clean_address and detect_prompt_injection(clean_address):
        raise OrderError(
            "Delivery address rejected because it contains suspicious instruction-like text."
        )

    # Cancel any stale pending orders for the same session
    stale = (
        db.query(Order)
        .filter(
            Order.session_id == session_id,
            Order.status == "pending_confirmation",
        )
        .all()
    )
    for old in stale:
        old.status = "cancelled"
        old.confirmation_token = None

    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    token = secrets.token_urlsafe(16)
    items_snapshot = [
        {
            "dish_id": item["dish_id"],
            "name": item["dish_name"],
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
            "subtotal": item["subtotal"],
            "veg_type": item["veg_type"],
            "jain_friendly": item["jain_friendly"],
            "allergens": item["allergens"],
        }
        for item in cart["items"]
    ]

    order = Order(
        id=order_id,
        session_id=session_id,
        restaurant_id=restaurant.id,
        status="pending_confirmation",
        items=items_snapshot,
        total_amount=int(cart["total_amount"]),
        eta_minutes=int(cart["estimated_eta_minutes"] or 30),
        delivery_address=clean_address or "User's default city address",
        confirmation_token=token,
        notes=(notes or "").strip() or None,
    )
    db.add(order)

    chat_sess = db.get(ChatSession, session_id)
    if chat_sess is not None:
        chat_sess.pending_order_id = order.id
        chat_sess.pending_high_value_ack = False

    db.commit()
    db.refresh(order)

    data = _serialize_order(db, order, include_token=True)
    if data["total_amount"] > settings.high_value_order_threshold:
        data["high_value_warning"] = (
            f"This order total is ₹{data['total_amount']}, which exceeds ₹{settings.high_value_order_threshold}. "
            "Explicit high-value confirmation is required before placing the order."
        )
    return data


def confirm_order(
    db: Session,
    *,
    order_id: str,
    session_id: str = "default",
    confirmation_token: str,
    explicit_confirmation: bool,
    high_value_acknowledged: bool = False,
) -> dict:
    """Confirm a pending order. Strictly refuses without explicit confirmation and valid token."""
    settings = get_settings()
    if not explicit_confirmation:
        raise OrderError(
            "Explicit user confirmation is required before an order can be placed."
        )

    order = db.get(Order, order_id.strip())
    if order is None or order.session_id != session_id:
        raise OrderError(f"Pending order '{order_id}' not found for this session.")

    if order.status != "pending_confirmation":
        raise OrderError(f"Order '{order_id}' is already {order.status}.")

    if not order.confirmation_token or not secrets.compare_digest(
        order.confirmation_token, confirmation_token.strip()
    ):
        raise OrderError("Invalid or expired confirmation token.")

    restaurant = db.get(Restaurant, order.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise OrderError("Cannot confirm order because the restaurant is currently closed.")

    if (
        order.total_amount > settings.high_value_order_threshold
        and not high_value_acknowledged
    ):
        raise OrderError(
            f"Order total ₹{order.total_amount} exceeds ₹{settings.high_value_order_threshold}. "
            "Please explicitly confirm this high-value order before placing it."
        )

    order.status = "confirmed"
    order.confirmation_token = None
    order.confirmed_at = datetime.now(timezone.utc)

    chat_sess = db.get(ChatSession, session_id)
    if chat_sess is not None and chat_sess.pending_order_id == order.id:
        chat_sess.pending_order_id = None
        chat_sess.pending_high_value_ack = False

    clear_cart(db, session_id=session_id)
    db.commit()
    db.refresh(order)
    return _serialize_order(db, order, include_token=False)


def cancel_order(
    db: Session,
    *,
    order_id: str,
    session_id: str = "default",
) -> dict:
    order = db.get(Order, order_id.strip())
    if order is None or order.session_id != session_id:
        raise OrderError(f"Order '{order_id}' not found for this session.")
    if order.status == "confirmed":
        raise OrderError(f"Order '{order_id}' is already confirmed and cannot be cancelled here.")
    order.status = "cancelled"
    order.confirmation_token = None

    chat_sess = db.get(ChatSession, session_id)
    if chat_sess is not None and chat_sess.pending_order_id == order.id:
        chat_sess.pending_order_id = None
        chat_sess.pending_high_value_ack = False

    db.commit()
    db.refresh(order)
    return _serialize_order(db, order, include_token=False)


def list_orders(db: Session, *, session_id: str = "default") -> list[dict]:
    rows = (
        db.query(Order)
        .filter(Order.session_id == session_id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return [_serialize_order(db, row, include_token=True) for row in rows]


def get_order(db: Session, *, order_id: str, session_id: str = "default") -> dict | None:
    order = db.get(Order, order_id.strip())
    if order is None or order.session_id != session_id:
        return None
    return _serialize_order(db, order, include_token=True)
