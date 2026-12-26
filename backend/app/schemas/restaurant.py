from pydantic import BaseModel, ConfigDict, Field


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    eta_minutes: int | None = None
    distance_km: float | None = None
    injection_flagged: bool = False


class RestaurantListResponse(BaseModel):
    total: int
    restaurants: list[RestaurantOut] = Field(default_factory=list)
