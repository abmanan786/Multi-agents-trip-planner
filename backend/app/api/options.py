"""GET /api/options: everything the trip form needs."""

from typing import get_args

from fastapi import APIRouter, Request

from app.schemas import Category, Style
from app.utils import validators as v

router = APIRouter(prefix="/api", tags=["options"])


@router.get("/options", summary="Allowed values for the trip form")
def get_options(request: Request) -> dict:
    data = request.app.state.data
    return {
        "origins": [{"id": c, "name": c.title()} for c in v.ORIGINS],
        "destinations": [
            {"id": d.id, "name": d.name, "latitude": d.latitude, "longitude": d.longitude,
             "best_months": d.best_months, "weather_info": d.weather_info}
            for d in data.destinations.values()],
        "interests": list(get_args(Category)),
        "travel_styles": list(get_args(Style)),
        "days": {"min": v.MIN_DAYS, "max": v.MAX_DAYS},
        "travelers": {"min": v.MIN_TRAVELERS, "max": v.MAX_TRAVELERS},
        "max_interests": 4,
        "currency": "PKR",
        "sample_trips": [
            {"id": s.id, "label": s.label,
             "request": data.build_request(s).model_dump(mode="json", by_alias=True)}
            for s in data.sample_trips],
    }
