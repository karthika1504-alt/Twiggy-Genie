"""Idempotent database seeder preserving exact Twiggy Genie v1 dataset IDs."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Dish, Restaurant

logger = logging.getLogger(__name__)


def init_db() -> None:
    """Create all tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)


def seed_database(db: Session, dataset_dir: Path | None = None) -> dict[str, int]:
    """Load restaurants.json (R001-R120) and dishes.json (D0001-D3000) idempotently."""
    settings = get_settings()
    base_dir = Path(dataset_dir) if dataset_dir else settings.dataset_dir
    restaurants_path = base_dir / "restaurants.json"
    dishes_path = base_dir / "dishes.json"

    if not restaurants_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {restaurants_path}")
    if not dishes_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {dishes_path}")

    with restaurants_path.open("r", encoding="utf-8") as f:
        restaurants_raw = json.load(f)
    with dishes_path.open("r", encoding="utf-8") as f:
        dishes_raw = json.load(f)

    existing_restaurant_ids = {
        row[0] for row in db.query(Restaurant.id).all()
    }
    restaurants_added = 0
    restaurants_updated = 0

    for item in restaurants_raw:
        rid = str(item["id"])
        if rid in existing_restaurant_ids:
            rest = db.get(Restaurant, rid)
            if rest is not None:
                rest.name = item["name"]
                rest.city = item["city"]
                rest.cuisine = item["cuisine"]
                rest.description = item.get("description", "")
                rest.lat = float(item["lat"])
                rest.lng = float(item["lng"])
                rest.rating = float(item["rating"])
                rest.open_hours = item.get("open_hours", "")
                rest.is_open = bool(item.get("is_open", True))
                rest.price_band = int(item.get("price_band", 2))
                restaurants_updated += 1
        else:
            db.add(
                Restaurant(
                    id=rid,
                    name=item["name"],
                    city=item["city"],
                    cuisine=item["cuisine"],
                    description=item.get("description", ""),
                    lat=float(item["lat"]),
                    lng=float(item["lng"]),
                    rating=float(item["rating"]),
                    open_hours=item.get("open_hours", ""),
                    is_open=bool(item.get("is_open", True)),
                    price_band=int(item.get("price_band", 2)),
                )
            )
            restaurants_added += 1

    db.flush()

    existing_dish_ids = {row[0] for row in db.query(Dish.id).all()}
    dishes_added = 0
    dishes_updated = 0

    for item in dishes_raw:
        did = str(item["id"])
        allergens = [str(a).strip().lower() for a in (item.get("allergens") or []) if str(a).strip()]
        if did in existing_dish_ids:
            dish = db.get(Dish, did)
            if dish is not None:
                dish.restaurant_id = str(item["restaurant_id"])
                dish.name = item["name"]
                dish.veg_type = str(item["veg_type"]).strip().lower()
                dish.jain_friendly = bool(item.get("jain_friendly", False))
                dish.spice_level = int(item.get("spice_level", 2))
                dish.allergens = allergens
                dish.price = int(item["price"])
                dish.prep_minutes = int(item.get("prep_minutes", 20))
                dish.rating = float(item.get("rating", 4.0))
                dishes_updated += 1
        else:
            db.add(
                Dish(
                    id=did,
                    restaurant_id=str(item["restaurant_id"]),
                    name=item["name"],
                    veg_type=str(item["veg_type"]).strip().lower(),
                    jain_friendly=bool(item.get("jain_friendly", False)),
                    spice_level=int(item.get("spice_level", 2)),
                    allergens=allergens,
                    price=int(item["price"]),
                    prep_minutes=int(item.get("prep_minutes", 20)),
                    rating=float(item.get("rating", 4.0)),
                )
            )
            dishes_added += 1

    db.commit()
    summary = {
        "restaurants_added": restaurants_added,
        "restaurants_updated": restaurants_updated,
        "dishes_added": dishes_added,
        "dishes_updated": dishes_updated,
        "total_restaurants": len(restaurants_raw),
        "total_dishes": len(dishes_raw),
    }
    logger.info("Seed complete: %s", summary)
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    with SessionLocal() as session:
        result = seed_database(session)
        print(json.dumps(result, indent=2))
