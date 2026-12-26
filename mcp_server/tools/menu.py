"""Menu lookup tool preserving restaurant IDs (e.g., R001)."""

from __future__ import annotations

from typing import Any
from mcp_server.client import BackendAPIClient


def get_menu(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    restaurant_id = str(arguments["restaurant_id"]).strip()
    allergens = arguments.get("exclude_allergens")
    allergens_param = ",".join(allergens) if isinstance(allergens, list) else allergens
    return client.get(
        f"/restaurants/{restaurant_id}/menu",
        params={
            "diet": arguments.get("diet"),
            "jain_only": arguments.get("jain_only", False),
            "allergens": allergens_param,
            "max_price": arguments.get("max_price"),
        },
    )
