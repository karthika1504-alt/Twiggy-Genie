"""Delivery ETA calculation using Haversine distance + dish prep minutes."""

from __future__ import annotations

import math

# Reference coordinates for the 6 dataset cities (used when user coordinates are omitted)
CITY_COORDS: dict[str, tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

EARTH_RADIUS_KM = 6371.0
AVG_CITY_SPEED_KMH = 22.0  # Realistic urban two-wheeler average speed
DISPATCH_BUFFER_MINUTES = 5


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometers between two lat/lng coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def resolve_user_coords(
    city: str | None = None,
    user_lat: float | None = None,
    user_lng: float | None = None,
) -> tuple[float, float] | None:
    if user_lat is not None and user_lng is not None:
        return (float(user_lat), float(user_lng))
    if city:
        return CITY_COORDS.get(city.strip().lower())
    return None


def calculate_eta(
    restaurant_lat: float,
    restaurant_lng: float,
    prep_minutes: int,
    user_lat: float | None = None,
    user_lng: float | None = None,
    city: str | None = None,
) -> tuple[int, float | None]:
    """Return (eta_minutes, distance_km). ETA = prep_minutes + travel time + dispatch buffer."""
    coords = resolve_user_coords(city=city, user_lat=user_lat, user_lng=user_lng)
    if coords is None:
        # Without user coordinates, assume a nominal 3 km urban trip (~8 min travel)
        nominal_travel = 8
        return int(prep_minutes + nominal_travel + DISPATCH_BUFFER_MINUTES), None

    u_lat, u_lng = coords
    distance_km = round(haversine_km(restaurant_lat, restaurant_lng, u_lat, u_lng), 2)
    # Cap road-factor distance for realistic intra-city estimates
    road_km = distance_km * 1.25
    travel_minutes = math.ceil((road_km / AVG_CITY_SPEED_KMH) * 60.0)
    eta = int(prep_minutes + max(3, travel_minutes) + DISPATCH_BUFFER_MINUTES)
    return eta, distance_km
