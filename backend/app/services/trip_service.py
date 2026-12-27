"""Creates, runs, reads and deletes saved trips."""

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sqlalchemy import delete, select

from app.database import Database
from app.exceptions import PlanCancelledError, PlanNotFoundError, TripMindError
from app.models import AgentProgress, PlanEvent, PlanResult, Trip
from app.planner import TripPlanner
from app.schemas import (
    AgentState, PlanListItem, PlanResultOut, PlanStatus, PlanStatusOut, ProgressEvent, TripRequest,
)
from app.services.progress import AGENT_LABELS, DatabaseProgress

logger = logging.getLogger(__name__)
FINISHED = (PlanStatus.COMPLETED, PlanStatus.FAILED)


def as_utc(value: datetime) -> datetime:
    """The database stores naive UTC; the API returns it with a time zone."""
    return value.replace(tzinfo=timezone.utc)


class TripService:
    def __init__(self, database: Database, planner: TripPlanner, max_parallel: int = 2):
        self._db = database
        self._planner = planner
        # Planning is slow blocking work, so it runs in a small thread pool outside the request.
        self._pool = ThreadPoolExecutor(max_workers=max_parallel, thread_name_prefix="planner")

    # ------------------------------------------------------------ create and run
    def create(self, request: TripRequest) -> str:
        """Save the trip and start planning in the background."""
        self._planner.check_request(request)
        plan_id = str(uuid.uuid4())
        with self._db.session() as session:
            session.add(Trip(
                id=plan_id, origin=request.from_, destination=request.to, start_date=request.start_date,
                request=request.model_dump(mode="json", by_alias=True),
                agents=[AgentProgress(name=n, position=i) for i, n in enumerate(AGENT_LABELS)]))
        self._pool.submit(self._run, plan_id, request)
        return plan_id

    def _run(self, plan_id: str, request: TripRequest) -> None:
        """Background job. It must never raise, because nobody would see the error."""
        progress = DatabaseProgress(self._db, plan_id)
        try:
            with self._db.session() as session:
                trip = session.get(Trip, plan_id)
                if trip is None:
                    return
                created_at = as_utc(trip.created_at)
            result = self._planner.create_plan(plan_id, request, progress, created_at)
            progress.complete(result)
        except PlanCancelledError:
            logger.info("Plan %s was deleted while running", plan_id)
        except Exception as exc:
            logger.exception("Planning failed for %s", plan_id)
            message = exc.message if isinstance(exc, TripMindError) else "The plan could not be created. Please try again."
            self._save_failure(progress, plan_id, message)

    def _save_failure(self, progress: DatabaseProgress, plan_id: str, message: str) -> None:
        try:
            with self._db.session() as session:
                trip = session.get(Trip, plan_id)
                if trip is None:
                    return
                trip.error = message
            progress.fail(message)
        except Exception:
            logger.exception("Could not save the failure of %s", plan_id)

    def recover_interrupted(self) -> int:
        """Plans that were running when the server stopped can never finish: mark them failed."""
        message = "Planning was interrupted because the server restarted. Please create the plan again."
        with self._db.session() as session:
            trips = session.scalars(select(Trip).where(Trip.status.in_(["pending", "running"]))).all()
            for trip in trips:
                trip.status, trip.stage, trip.error = "failed", "failed", message
                for agent in trip.agents:
                    if agent.status == "working":
                        agent.status = "failed"
                session.add(PlanEvent(trip_id=trip.id, event_type="plan_failed", status="failed",
                                      message=message, progress_percent=trip.progress_percent))
            return len(trips)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=True, cancel_futures=True)

    # ------------------------------------------------------------ read
    def get(self, plan_id: str) -> PlanStatusOut:
        with self._db.session() as session:
            trip = self._find(session, plan_id)
            agents = [AgentState(name=a.name, label=AGENT_LABELS[a.name], status=a.status,
                                 message=a.message, source=a.source) for a in trip.agents]
            return PlanStatusOut(
                plan_id=trip.id, status=trip.status, stage=trip.stage, progress_percent=trip.progress_percent,
                agents=agents, completed_agents=[a.name for a in agents if a.status == "done"],
                # Validated again on the way out, so a damaged record cannot reach the frontend.
                result=self._read_result(trip.result), error=trip.error,
                created_at=as_utc(trip.created_at), updated_at=as_utc(trip.updated_at))

    @staticmethod
    def _read_result(row: PlanResult | None) -> PlanResultOut | None:
        if row is None:
            return None
        # A saved trip may be older than today, so its request is not checked as a new one.
        return PlanResultOut.model_validate(row.data, context={"saved": True})

    def list_all(self) -> list[PlanListItem]:
        """Saved trips, newest first."""
        query = select(Trip, PlanResult).outerjoin(PlanResult, PlanResult.trip_id == Trip.id)
        with self._db.session() as session:
            rows = session.execute(query.order_by(Trip.created_at.desc())).all()
            return [PlanListItem(
                plan_id=t.id, title=p.title if p else f"Trip to {t.destination.title()}",
                from_=t.origin, to=t.destination, start_date=t.start_date, days=t.request["days"],
                travelers=t.request["travelers"], budget=t.request["budget"],
                total_cost=p.total_cost if p else None, within_budget=p.within_budget if p else None,
                status=t.status, created_at=as_utc(t.created_at)) for t, p in rows]

    def events_after(self, plan_id: str, last_id: int) -> tuple[list[ProgressEvent], bool]:
        """New events and whether the plan is finished. Raises PlanNotFoundError if deleted."""
        with self._db.session() as session:
            # The status is read first: if it says "finished", the last event is already saved.
            finished = self._find(session, plan_id).status in FINISHED
            rows = session.scalars(
                select(PlanEvent).where(PlanEvent.trip_id == plan_id, PlanEvent.id > last_id)
                .order_by(PlanEvent.id)).all()
            events = [ProgressEvent(
                id=e.id, event_type=e.event_type, plan_id=plan_id, agent=e.agent, status=e.status,
                message=e.message, progress_percent=e.progress_percent, timestamp=as_utc(e.created_at))
                for e in rows]
        return events, finished

    # ------------------------------------------------------------ delete
    def delete(self, plan_id: str) -> None:
        """Deletes the trip with its progress and result. A running plan stops at its next step."""
        with self._db.session() as session:
            if session.execute(delete(Trip).where(Trip.id == plan_id)).rowcount == 0:
                raise PlanNotFoundError("No trip was found with this ID")

    @staticmethod
    def _find(session, plan_id: str) -> Trip:
        trip = session.get(Trip, plan_id)
        if trip is None:
            raise PlanNotFoundError("No trip was found with this ID")
        return trip
