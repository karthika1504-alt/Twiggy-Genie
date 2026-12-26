"""Cart management tools preserving dish IDs (e.g., D0001)."""

from __future__ import annotations

from typing import Any
from mcp_server.client import BackendAPIClient


def get_cart(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    return client.get("/cart", params={"session_id": arguments.get("session_id", "default")})


def add_to_cart(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    return client.post(
        "/cart/items",
        json_body={
            "session_id": arguments.get("session_id", "default"),
            "dish_id": arguments["dish_id"],
            "quantity": int(arguments.get("quantity", 1)),
            "diet": arguments.get("diet"),
            "allergens": arguments.get("allergens") or [],
        },
    )


def update_cart_item(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    dish_id = str(arguments["dish_id"]).strip()
    return client.patch(
        f"/cart/items/{dish_id}",
        json_body={
            "session_id": arguments.get("session_id", "default"),
            "quantity": int(arguments["quantity"]),
        },
    )


def remove_cart_item(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    dish_id = str(arguments["dish_id"]).strip()
    return client.delete(
        f"/cart/items/{dish_id}",
        params={"session_id": arguments.get("session_id", "default")},
    )


def clear_cart(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    return client.delete("/cart", params={"session_id": arguments.get("session_id", "default")})
