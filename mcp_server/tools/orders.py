"""Order preparation tool (never confirms an order without explicit user confirmation)."""

from __future__ import annotations

from typing import Any
from mcp_server.client import BackendAPIClient


def prepare_order(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    return client.post(
        "/orders/prepare",
        json_body={
            "session_id": arguments.get("session_id", "default"),
            "delivery_address": arguments.get("delivery_address", ""),
            "notes": arguments.get("notes"),
            "diet": arguments.get("diet"),
            "allergens": arguments.get("allergens") or [],
        },
    )


def confirm_order(client: BackendAPIClient, arguments: dict[str, Any]) -> Any:
    """Explicit confirmation endpoint — requires explicit_confirmation=True and token."""
    if not arguments.get("explicit_confirmation"):
        raise ValueError("Explicit user confirmation is required before placing an order.")
    order_id = str(arguments["order_id"]).strip()
    return client.post(
        f"/orders/{order_id}/confirm",
        json_body={
            "session_id": arguments.get("session_id", "default"),
            "confirmation_token": arguments["confirmation_token"],
            "explicit_confirmation": True,
            "high_value_acknowledged": bool(arguments.get("high_value_acknowledged", False)),
        },
    )
