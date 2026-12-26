"""Optional HTTP client wrapper to invoke the standalone Twiggy Genie MCP server."""

from __future__ import annotations

from typing import Any
import httpx
from app.config import get_settings


class MCPClientError(RuntimeError):
    """Raised when communicating with the external MCP server fails."""


class TwiggyMCPClient:
    """Lightweight JSON-over-HTTP bridge to `mcp_server/server.py`."""

    def __init__(self, base_url: str | None = None, timeout: float = 15.0) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.mcp_server_url or "").rstrip("/")
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        return bool(self.base_url)

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self.enabled:
            raise MCPClientError("MCP_SERVER_URL is not configured.")
        url = f"{self.base_url}/tools/{tool_name}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, json={"arguments": arguments})
                resp.raise_for_status()
                return resp.json()
        except httpx.HTTPError as exc:
            raise MCPClientError(f"MCP tool '{tool_name}' failed: {exc}") from exc
