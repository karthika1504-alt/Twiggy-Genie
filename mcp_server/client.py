"""HTTP client forwarding MCP tool calls to the Twiggy Genie FastAPI backend."""

from __future__ import annotations

from typing import Any
import httpx
from mcp_server.config import BACKEND_API_URL, REQUEST_TIMEOUT_SECONDS


class BackendAPIClient:
    def __init__(self, base_url: str = BACKEND_API_URL, timeout: float = REQUEST_TIMEOUT_SECONDS) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(f"{self.base_url}{path}", params=clean_params)
            resp.raise_for_status()
            return resp.json()

    def post(self, path: str, json_body: dict[str, Any] | None = None) -> Any:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}{path}", json=json_body or {})
            resp.raise_for_status()
            return resp.json()

    def patch(self, path: str, json_body: dict[str, Any] | None = None) -> Any:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.patch(f"{self.base_url}{path}", json=json_body or {})
            resp.raise_for_status()
            return resp.json()

    def delete(self, path: str, params: dict[str, Any] | None = None) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.delete(f"{self.base_url}{path}", params=clean_params)
            resp.raise_for_status()
            return resp.json()
