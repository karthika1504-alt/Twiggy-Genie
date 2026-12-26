from typing import Any
from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    diet: str | None = Field(
        default=None, description="veg | jain | egg | nonveg"
    )
    allergens: list[str] = Field(default_factory=list)
    city: str | None = None
    budget: int | None = Field(default=None, ge=0)
    max_eta_minutes: int | None = Field(default=None, ge=1)
    spice_preference: int | None = Field(default=None, ge=1, le=5)
    user_lat: float | None = None
    user_lng: float | None = None
    delivery_address: str | None = None


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=4000)
    profile: UserProfile = Field(default_factory=UserProfile)
    explicit_confirm_order: bool = False
    confirmation_token: str | None = None
    high_value_acknowledged: bool = False


class ToolTraceEntry(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: str = "ok"
    summary: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    model: str
    interaction_id: str | None = None
    tool_calls: list[ToolTraceEntry] = Field(default_factory=list)
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    cart: dict[str, Any] | None = None
    pending_order: dict[str, Any] | None = None
    confirmed_order: dict[str, Any] | None = None
    requires_confirmation: bool = False
    requires_high_value_confirmation: bool = False
    asks_clarifying_question: bool = False
    security_warnings: list[str] = Field(default_factory=list)
    error: str | None = None
