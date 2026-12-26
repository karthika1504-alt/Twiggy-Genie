"""Cart management service with restaurant-open, diet, and allergen guardrails."""

from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.agent.guardrails import find_allergen_conflicts, is_diet_compatible
from app.models import CartItem, Dish, Restaurant
from app.services.eta import calculate_eta


class CartError(ValueError):
    """Domain validation error for cart operations."""


def get_cart_summary(
    db: Session,
    session_id: str = "default",
    *,
    user_lat: float | None = None,
    user_lng: float | None = None,
) -> dict:
    rows = (
        db.query(CartItem)
        .options(joinedload(CartItem.dish), joinedload(CartItem.restaurant))
        .filter(CartItem.session_id == session_id)
        .order_by(CartItem.id.asc())
        .all()
    )

    items: list[dict] = []
    total_amount = 0
    item_count = 0
    max_prep = 0
    rest: Restaurant | None = None
    warnings: list[str] = []

    for row in rows:
        dish = row.dish
        restaurant = row.restaurant
        if dish is None or restaurant is None:
            continue
        rest = restaurant
        subtotal = int(dish.price) * int(row.quantity)
        total_amount += subtotal
        item_count += int(row.quantity)
        max_prep = max(max_prep, int(dish.prep_minutes))
        if not restaurant.is_open:
            warnings.append(f"{restaurant.name} ({restaurant.id}) is currently closed and cannot accept orders.")
        items.append(
            {
                "id": row.id,
                "dish_id": dish.id,
                "dish_name": dish.name,
                "restaurant_id": restaurant.id,
                "restaurant_name": restaurant.name,
                "restaurant_is_open": restaurant.is_open,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "allergens": list(dish.allergens or []),
                "unit_price": dish.price,
                "quantity": row.quantity,
                "subtotal": subtotal,
                "prep_minutes": dish.prep_minutes,
            }
        )

    eta_minutes = None
    if rest is not None and items:
        eta_minutes, _ = calculate_eta(
            rest.lat,
            rest.lng,
            prep_minutes=max_prep,
            user_lat=user_lat,
            user_lng=user_lng,
            city=rest.city,
        )

    return {
        "session_id": session_id,
        "restaurant_id": rest.id if rest else None,
        "restaurant_name": rest.name if rest else None,
        "restaurant_is_open": rest.is_open if rest else None,
        "items": items,
        "item_count": item_count,
        "total_amount": total_amount,
        "estimated_eta_minutes": eta_minutes,
        "warnings": warnings,
    }


def add_to_cart(
    db: Session,
    *,
    session_id: str = "default",
    dish_id: str,
    quantity: int = 1,
    diet: str | None = None,
    allergens: list[str] | None = None,
    allow_allergen_override: bool = False,
) -> dict:
    if quantity < 1 or quantity > 50:
        raise CartError("Quantity must be between 1 and 50.")

    dish = db.get(Dish, dish_id.strip().upper())
    if dish is None:
        raise CartError(f"Dish '{dish_id}' not found.")

    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise CartError(f"Restaurant '{dish.restaurant_id}' not found.")

    if not restaurant.is_open:
        raise CartError(
            f"Cannot add '{dish.name}': {restaurant.name} ({restaurant.id}) is currently closed."
        )

    if diet and not is_diet_compatible(diet, dish.veg_type, dish.jain_friendly):
        raise CartError(
            f"Blocked for dietary preference ({diet}): '{dish.name}' is {dish.veg_type}"
            f"{' (not Jain-friendly)' if diet.lower() == 'jain' else ''}."
        )

    conflicts = find_allergen_conflicts(allergens, dish.allergens, dish.name)
    if conflicts and not allow_allergen_override:
        raise CartError(
            f"Blocked for allergen safety: '{dish.name}' contains/may contain {', '.join(conflicts)}."
        )

    existing_items = (
        db.query(CartItem).filter(CartItem.session_id == session_id).all()
    )
    if existing_items and existing_items[0].restaurant_id != restaurant.id:
        existing_rest = db.get(Restaurant, existing_items[0].restaurant_id)
        existing_name = existing_rest.name if existing_rest else existing_items[0].restaurant_id
        raise CartError(
            f"Your cart already has items from {existing_name} ({existing_items[0].restaurant_id}). "
            "Clear the cart first before ordering from a different restaurant."
        )

    item = (
        db.query(CartItem)
        .filter(CartItem.session_id == session_id, CartItem.dish_id == dish.id)
        .first()
    )
    if item is not None:
        item.quantity = min(50, item.quantity + quantity)
    else:
        item = CartItem(
            session_id=session_id,
            dish_id=dish.id,
            restaurant_id=restaurant.id,
            quantity=quantity,
        )
        db.add(item)

    db.commit()
    return get_cart_summary(db, session_id=session_id)


def update_cart_item(
    db: Session,
    *,
    session_id: str = "default",
    dish_id: str,
    quantity: int,
) -> dict:
    item = (
        db.query(CartItem)
        .filter(
            CartItem.session_id == session_id,
            CartItem.dish_id == dish_id.strip().upper(),
        )
        .first()
    )
    if item is None:
        raise CartError(f"Dish '{dish_id}' is not in the cart.")
    if quantity <= 0:
        db.delete(item)
    else:
        if quantity > 50:
            raise CartError("Quantity cannot exceed 50.")
        item.quantity = quantity
    db.commit()
    return get_cart_summary(db, session_id=session_id)


def remove_cart_item(
    db: Session,
    *,
    session_id: str = "default",
    dish_id: str,
) -> dict:
    return update_cart_item(db, session_id=session_id, dish_id=dish_id, quantity=0)


def clear_cart(db: Session, *, session_id: str = "default") -> dict:
    db.query(CartItem).filter(CartItem.session_id == session_id).delete()
    db.commit()
    return get_cart_summary(db, session_id=session_id)
