"""Discovery tools for restaurants and dishes."""

from __future__ import annotations

from typing import Any
from mcp_server.client import BackendAPIClient


def search_restaurants(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    return client.get(
        "/restaurants",
        params={
            "city": arguments.get("city"),
            "cuisine": arguments.get("cuisine"),
            "query": arguments.get("query"),
            "open_only": arguments.get("open_only", True),
            "max_price_band": arguments.get("max_price_band"),
            "min_rating": arguments.get("min_rating"),
            "limit": arguments.get("limit", 10),
        },
    )


def search_dishes(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    allergens = arguments.get("exclude_allergens")
    allergens_param = ",".join(allergens) if isinstance(allergens, list) else allergens
    return client.get(
        "/dishes",
        params={
            "query": arguments.get("query"),
            "city": arguments.get("city"),
            "cuisine": arguments.get("cuisine"),
            "restaurant_id": arguments.get("restaurant_id"),
            "diet": arguments.get("diet"),
            "jain_only": arguments.get("jain_only", False),
            "allergens": allergens_param,
            "max_price": arguments.get("max_price"),
            "min_spice": arguments.get("min_spice"),
            "max_spice": arguments.get("max_spice"),
            "max_eta_minutes": arguments.get("max_eta_minutes"),
            "limit": arguments.get("limit", 10),
        },
    )
