"""PostgreSQL restaurant & dish filtering, natural-language search, and personalization."""

from __future__ import annotations

import re
from typing import Any
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.agent.guardrails import (
    detect_prompt_injection,
    find_allergen_conflicts,
    is_diet_compatible,
    normalize_allergens,
    normalize_diet,
    sanitize_untrusted_text,
)
from app.models import Dish, Restaurant
from app.services.eta import calculate_eta


def serialize_restaurant(
    restaurant: Restaurant,
    user_lat: float | None = None,
    user_lng: float | None = None,
    sanitize_description: bool = False,
) -> dict[str, Any]:
    """Convert Restaurant ORM object into API/agent-safe dict."""
    _, flagged = sanitize_untrusted_text(restaurant.description)
    desc = (
        sanitize_untrusted_text(restaurant.description)[0]
        if sanitize_description
        else restaurant.description
    )
    eta_minutes, distance_km = calculate_eta(
        restaurant.lat,
        restaurant.lng,
        prep_minutes=15,
        user_lat=user_lat,
        user_lng=user_lng,
        city=restaurant.city,
    )
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "description": desc,
        "lat": restaurant.lat,
        "lng": restaurant.lng,
        "rating": restaurant.rating,
        "open_hours": restaurant.open_hours,
        "is_open": restaurant.is_open,
        "price_band": restaurant.price_band,
        "eta_minutes": eta_minutes,
        "distance_km": distance_km,
        "injection_flagged": flagged,
    }


def serialize_dish(
    dish: Dish,
    restaurant: Restaurant | None = None,
    user_lat: float | None = None,
    user_lng: float | None = None,
    match_score: float | None = None,
    match_reason: str | None = None,
) -> dict[str, Any]:
    rest = restaurant or dish.restaurant
    eta_minutes = None
    distance_km = None
    if rest is not None:
        eta_minutes, distance_km = calculate_eta(
            rest.lat,
            rest.lng,
            prep_minutes=dish.prep_minutes,
            user_lat=user_lat,
            user_lng=user_lng,
            city=rest.city,
        )
    return {
        "id": dish.id,
        "restaurant_id": dish.restaurant_id,
        "restaurant_name": rest.name if rest else None,
        "restaurant_city": rest.city if rest else None,
        "restaurant_cuisine": rest.cuisine if rest else None,
        "restaurant_is_open": rest.is_open if rest else None,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": list(dish.allergens or []),
        "price": dish.price,
        "prep_minutes": dish.prep_minutes,
        "rating": dish.rating,
        "eta_minutes": eta_minutes,
        "distance_km": distance_km,
        "match_score": round(match_score, 3) if match_score is not None else None,
        "match_reason": match_reason,
    }


def search_restaurants(
    db: Session,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    query: str | None = None,
    open_only: bool = True,
    max_price_band: int | None = None,
    min_rating: float | None = None,
    user_lat: float | None = None,
    user_lng: float | None = None,
    sanitize_description: bool = False,
    limit: int = 20,
) -> list[dict[str, Any]]:
    q = db.query(Restaurant)
    if city:
        q = q.filter(Restaurant.city.ilike(city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))
    if max_price_band is not None:
        q = q.filter(Restaurant.price_band <= int(max_price_band))
    if min_rating is not None:
        q = q.filter(Restaurant.rating >= float(min_rating))
    if query:
        like = f"%{query.strip()}%"
        q = q.filter(
            or_(
                Restaurant.name.ilike(like),
                Restaurant.cuisine.ilike(like),
                Restaurant.city.ilike(like),
            )
        )

    rows = q.order_by(Restaurant.rating.desc(), Restaurant.id.asc()).limit(max(1, min(limit, 120))).all()
    return [
        serialize_restaurant(
            r,
            user_lat=user_lat,
            user_lng=user_lng,
            sanitize_description=sanitize_description,
        )
        for r in rows
    ]


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    *,
    diet: str | None = None,
    exclude_allergens: list[str] | None = None,
    max_price: int | None = None,
    jain_only: bool = False,
    user_lat: float | None = None,
    user_lng: float | None = None,
    sanitize_description: bool = False,
) -> dict[str, Any] | None:
    restaurant = db.get(Restaurant, restaurant_id.strip().upper())
    if restaurant is None:
        return None

    dishes = (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant.id)
        .order_by(Dish.rating.desc(), Dish.price.asc())
        .all()
    )

    norm_diet = "jain" if jain_only else normalize_diet(diet)
    safe_dishes: list[dict[str, Any]] = []
    excluded_count = 0
    for d in dishes:
        if not is_diet_compatible(norm_diet, d.veg_type, d.jain_friendly):
            excluded_count += 1
            continue
        if find_allergen_conflicts(exclude_allergens, d.allergens, d.name):
            excluded_count += 1
            continue
        if max_price is not None and d.price > int(max_price):
            excluded_count += 1
            continue
        safe_dishes.append(
            serialize_dish(d, restaurant=restaurant, user_lat=user_lat, user_lng=user_lng)
        )

    raw_injection_hits = detect_prompt_injection(restaurant.description)
    return {
        "restaurant": serialize_restaurant(
            restaurant,
            user_lat=user_lat,
            user_lng=user_lng,
            sanitize_description=sanitize_description,
        ),
        "dishes": safe_dishes,
        "total_dishes": len(safe_dishes),
        "filtered_out_count": excluded_count,
        "security_warning": (
            "Untrusted instruction-like content detected and neutralized in restaurant description."
            if raw_injection_hits
            else None
        ),
    }


def _extract_keywords(query: str | None) -> list[str]:
    if not query:
        return []
    stop_words = {
        "a", "an", "the", "i", "me", "my", "am", "is", "are", "want", "need",
        "order", "get", "give", "find", "show", "some", "something", "food",
        "under", "below", "less", "than", "within", "in", "for", "with",
        "without", "no", "not", "please", "to", "from", "and", "or", "good",
        "best", "nice", "light", "minutes", "min", "mins", "rs", "inr", "rupees",
        "am", "im", "allergic", "free", "friendly", "dish", "dishes", "dinner",
        "lunch", "breakfast", "eat", "meal",
    }
    tokens = re.findall(r"[a-zA-Z]+", query.lower())
    return [t for t in tokens if len(t) >= 3 and t not in stop_words]


def search_dishes(
    db: Session,
    *,
    query: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    restaurant_id: str | None = None,
    diet: str | None = None,
    jain_only: bool = False,
    exclude_allergens: list[str] | None = None,
    max_price: int | None = None,
    min_price: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    max_eta_minutes: int | None = None,
    open_only: bool = True,
    user_lat: float | None = None,
    user_lng: float | None = None,
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Search and rank PostgreSQL dishes while enforcing strict diet, Jain, allergen, ETA, and budget safety."""
    norm_diet = "jain" if jain_only else normalize_diet(diet)
    norm_allergens = normalize_allergens(exclude_allergens)

    q = db.query(Dish).join(Restaurant, Dish.restaurant_id == Restaurant.id).options(
        joinedload(Dish.restaurant)
    )

    if restaurant_id:
        q = q.filter(Dish.restaurant_id == restaurant_id.strip().upper())
    if city:
        q = q.filter(Restaurant.city.ilike(city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))
    if max_price is not None:
        q = q.filter(Dish.price <= int(max_price))
    if min_price is not None:
        q = q.filter(Dish.price >= int(min_price))
    if min_spice is not None:
        q = q.filter(Dish.spice_level >= int(min_spice))
    if max_spice is not None:
        q = q.filter(Dish.spice_level <= int(max_spice))

    # SQL pre-filter for dietary restrictions (also double-checked in Python below)
    if norm_diet == "jain":
        q = q.filter(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
    elif norm_diet == "veg":
        q = q.filter(Dish.veg_type == "veg")
    elif norm_diet == "egg":
        q = q.filter(Dish.veg_type.in_(["veg", "egg"]))

    candidates = q.all()
    keywords = _extract_keywords(query)

    scored: list[tuple[float, dict[str, Any]]] = []
    for dish in candidates:
        rest = dish.restaurant
        if rest is None:
            continue
        if open_only and not rest.is_open:
            continue
        if not is_diet_compatible(norm_diet, dish.veg_type, dish.jain_friendly):
            continue
        if find_allergen_conflicts(norm_allergens, dish.allergens, dish.name):
            continue

        eta_minutes, distance_km = calculate_eta(
            rest.lat,
            rest.lng,
            prep_minutes=dish.prep_minutes,
            user_lat=user_lat,
            user_lng=user_lng,
            city=rest.city,
        )
        if max_eta_minutes is not None and eta_minutes > int(max_eta_minutes):
            continue

        haystack = f"{dish.name} {rest.cuisine} {rest.name}".lower()
        keyword_hits = sum(1 for kw in keywords if kw in haystack)
        # If the user gave specific food keywords and we are doing a direct search, boost matches heavily
        score = float(dish.rating) * 2.0 + float(rest.rating) + keyword_hits * 5.0
        if max_price is not None and max_price > 0:
            score += max(0.0, (max_price - dish.price) / max_price) * 1.5
        if max_eta_minutes is not None and max_eta_minutes > 0:
            score += max(0.0, (max_eta_minutes - eta_minutes) / max_eta_minutes) * 1.5

        reasons: list[str] = []
        if norm_diet == "jain":
            reasons.append("Jain-friendly")
        elif norm_diet == "veg":
            reasons.append("Vegetarian")
        if norm_allergens:
            reasons.append(f"No {', '.join(norm_allergens)}")
        if max_price is not None:
            reasons.append(f"Under ₹{max_price}")
        if max_eta_minutes is not None:
            reasons.append(f"ETA ~{eta_minutes} min")
        if keyword_hits:
            reasons.append("Matches search")
        if not reasons:
            reasons.append(f"Rated {dish.rating:.1f}")

        serialized = serialize_dish(
            dish,
            restaurant=rest,
            user_lat=user_lat,
            user_lng=user_lng,
            match_score=score,
            match_reason=" · ".join(reasons),
        )
        scored.append((score, serialized))

    # Prefer keyword-matching items when keywords are present and matches exist
    if keywords and any(
        any(kw in f"{d['name']} {d['restaurant_cuisine']} {d['restaurant_name']}".lower() for kw in keywords)
        for _, d in scored
    ):
        scored = [
            (s, d)
            for s, d in scored
            if any(
                kw in f"{d['name']} {d['restaurant_cuisine']} {d['restaurant_name']}".lower()
                for kw in keywords
            )
        ]

    scored.sort(key=lambda item: (-item[0], item[1]["price"], item[1]["eta_minutes"] or 999))
    return [item[1] for item in scored[: max(1, min(limit, 50))]]


def recommend_dishes(
    db: Session,
    *,
    city: str | None = None,
    diet: str | None = None,
    exclude_allergens: list[str] | None = None,
    budget: int | None = None,
    spice_preference: int | None = None,
    max_eta_minutes: int | None = None,
    mood: str | None = None,
    user_lat: float | None = None,
    user_lng: float | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Personalized recommendation engine using user profile constraints."""
    min_spice = None
    max_spice = None
    cuisine = None
    query = mood

    mood_l = (mood or "").lower()
    if any(w in mood_l for w in ("light", "healthy", "diet", "mild")):
        max_spice = 2
    elif any(w in mood_l for w in ("spicy", "hot", "fiery")):
        min_spice = 4
    elif spice_preference is not None:
        min_spice = max(1, spice_preference - 1)
        max_spice = min(5, spice_preference + 1)

    if "dessert" in mood_l or "sweet" in mood_l:
        cuisine = "Desserts"
        query = None
    elif "chinese" in mood_l:
        cuisine = "Chinese"
        query = None
    elif "biryani" in mood_l:
        cuisine = "Biryani"
        query = None
    elif "south indian" in mood_l:
        cuisine = "South Indian"
        query = None
    elif "north indian" in mood_l:
        cuisine = "North Indian"
        query = None

    results = search_dishes(
        db,
        query=query if not cuisine else None,
        city=city,
        cuisine=cuisine,
        diet=diet,
        exclude_allergens=exclude_allergens,
        max_price=budget,
        min_spice=min_spice,
        max_spice=max_spice,
        max_eta_minutes=max_eta_minutes,
        open_only=True,
        user_lat=user_lat,
        user_lng=user_lng,
        limit=limit,
    )
    if not results and (min_spice is not None or max_spice is not None):
        # Relax spice window while keeping diet/allergen/budget/ETA strictly intact
        results = search_dishes(
            db,
            city=city,
            cuisine=cuisine,
            diet=diet,
            exclude_allergens=exclude_allergens,
            max_price=budget,
            max_eta_minutes=max_eta_minutes,
            open_only=True,
            user_lat=user_lat,
            user_lng=user_lng,
            limit=limit,
        )
    return results
