from pydantic import BaseModel, Field


class CartAddRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    dish_id: str = Field(..., min_length=1, max_length=16)
    quantity: int = Field(default=1, ge=1, le=50)
    # Optional safety profile enforced server-side when adding to cart
    diet: str | None = None
    allergens: list[str] = Field(default_factory=list)
    allow_allergen_override: bool = False


class CartUpdateRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    quantity: int = Field(..., ge=0, le=50)


class CartItemOut(BaseModel):
    id: int
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    restaurant_is_open: bool
    veg_type: str
    jain_friendly: bool
    allergens: list[str] = Field(default_factory=list)
    unit_price: int
    quantity: int
    subtotal: int
    prep_minutes: int


class CartSummaryOut(BaseModel):
    session_id: str
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    restaurant_is_open: bool | None = None
    items: list[CartItemOut] = Field(default_factory=list)
    item_count: int = 0
    total_amount: int = 0
    estimated_eta_minutes: int | None = None
    warnings: list[str] = Field(default_factory=list)
