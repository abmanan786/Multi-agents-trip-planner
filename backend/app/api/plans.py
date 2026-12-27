"""Endpoints to create, read, list and delete plans."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.schemas import MessageOut, PlanCreated, PlanListItem, PlanStatusOut, TripRequest
from app.services.trip_service import TripService

router = APIRouter(prefix="/api", tags=["plans"])


def get_trip_service(request: Request) -> TripService:
    return request.app.state.trips


Trips = Annotated[TripService, Depends(get_trip_service)]


@router.post("/plan", status_code=status.HTTP_202_ACCEPTED, summary="Start planning a trip")
def create_plan(body: TripRequest, trips: Trips) -> PlanCreated:
    """Returns the plan ID immediately; planning continues in the background."""
    plan_id = trips.create(body)
    return PlanCreated(plan_id=plan_id, status="pending", message="Planning has started")


@router.get("/plans", summary="List saved trips")
def list_plans(trips: Trips) -> list[PlanListItem]:
    return trips.list_all()


@router.get("/plans/{plan_id}", summary="Status, agent progress and final plan")
def get_plan(plan_id: str, trips: Trips) -> PlanStatusOut:
    return trips.get(plan_id)


@router.delete("/plans/{plan_id}", summary="Delete a trip")
def delete_plan(plan_id: str, trips: Trips) -> MessageOut:
    trips.delete(plan_id)
    return MessageOut(message="Trip deleted")
