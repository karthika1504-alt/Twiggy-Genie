"""Standalone FastAPI tool server exposing Twiggy Genie tools."""

from __future__ import annotations

from typing import Any, Callable
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from mcp_server.client import BackendAPIClient
from mcp_server.tools import cart, discovery, menu, orders

app = FastAPI(title="Twiggy Genie MCP Server", version="1.0.0")
_client = BackendAPIClient()

ToolHandler = Callable[[BackendAPIClient, dict[str, Any]], Any]

TOOL_REGISTRY: dict[str, ToolHandler] = {
    "search_restaurants": discovery.search_restaurants,
    "search_dishes": discovery.search_dishes,
    "get_menu": menu.get_menu,
    "get_cart": cart.get_cart,
    "add_to_cart": cart.add_to_cart,
    "update_cart_item": cart.update_cart_item,
    "remove_cart_item": cart.remove_cart_item,
    "clear_cart": cart.clear_cart,
    "prepare_order": orders.prepare_order,
    "confirm_order": orders.confirm_order,
}


class ToolCallRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "tools": sorted(TOOL_REGISTRY.keys())}


@app.get("/tools")
def list_tools() -> dict[str, Any]:
    return {"tools": sorted(TOOL_REGISTRY.keys())}


@app.post("/tools/{tool_name}")
def invoke_tool(tool_name: str, payload: ToolCallRequest) -> Any:
    handler = TOOL_REGISTRY.get(tool_name)
    if handler is None:
        raise HTTPException(status_code=404, detail=f"Unknown tool '{tool_name}'.")
    try:
        return handler(_client, payload.arguments)
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text) from exc
