from datetime import datetime
from pydantic import BaseModel, Field


class OrderPrepareRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    delivery_address: str = Field(default="", max_length=500)
    user_lat: float | None = None
    user_lng: float | None = None
    notes: str | None = Field(default=None, max_length=500)
    diet: str | None = None
    allergens: list[str] = Field(default_factory=list)
    max_budget: int | None = None


class OrderConfirmRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    confirmation_token: str = Field(..., min_length=8, max_length=128)
    explicit_confirmation: bool = Field(
        default=False,
        description="Must be True; orders are never placed without explicit user confirmation.",
    )
    high_value_acknowledged: bool = Field(
        default=False,
        description="Must be True when total_amount exceeds HIGH_VALUE_ORDER_THRESHOLD (default ₹2000).",
    )


class OrderCancelRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)


class OrderItemSnapshot(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    subtotal: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str] = Field(default_factory=list)


class OrderOut(BaseModel):
    id: str
    session_id: str
    restaurant_id: str
    restaurant_name: str | None = None
    status: str
    items: list[OrderItemSnapshot] = Field(default_factory=list)
    total_amount: int
    eta_minutes: int
    delivery_address: str
    requires_high_value_confirmation: bool = False
    confirmation_token: str | None = None
    notes: str | None = None
    created_at: datetime
    confirmed_at: datetime | None = None
