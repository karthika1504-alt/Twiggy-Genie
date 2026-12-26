"""Configuration for the Twiggy Genie MCP tool server."""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

BACKEND_API_URL: str = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000/api").rstrip("/")
REQUEST_TIMEOUT_SECONDS: float = float(os.getenv("MCP_REQUEST_TIMEOUT", "15.0"))
MCP_SERVER_PORT: int = int(os.getenv("MCP_SERVER_PORT", "8001"))
