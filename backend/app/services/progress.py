"""Progress of the five agents while a plan is being made.

ProgressTracker keeps everything in memory (evaluation, tests).
DatabaseProgress also saves every change, and both the polling endpoint and
the SSE endpoint read those saved rows.
"""

from sqlalchemy import update

from app.database import Database
from app.exceptions import PlanCancelledError
from app.models import AgentProgress, PlanEvent, PlanResult, Trip, utc_now
from app.schemas import AgentState, PlanResultOut

AGENT_LABELS = {
    "coordinator": "Coordinator Agent",
    "transport_hotel": "Transport and Hotel Agent",
    "activities": "Activities Agent",
    "weather": "Weather Agent",
    "budget": "Budget Agent",
}


class ProgressTracker:
    def __init__(self):
        self.agents = {n: AgentState(name=n, label=label) for n, label in AGENT_LABELS.items()}
        self.events: list[dict] = []
        self.stage = "queued"
        self.percent = 0

    def set_stage(self, stage: str, percent: int) -> None:
        self.stage, self.percent = stage, percent

    def emit(self, event_type: str, message: str, *, status: str = "running",
             agent: str | None = None) -> None:
        self._store({"event_type": event_type, "agent": agent, "status": status,
                     "message": message, "progress_percent": self.percent})

    def agent_started(self, name: str, message: str) -> None:
        self._change(name, "working", message)
        self.emit("agent_started", message, status="working", agent=name)

    def agent_progress(self, name: str, message: str) -> None:
        self._change(name, "working", message)
        self.emit("agent_progress", message, status="working", agent=name)

    def agent_completed(self, name: str, message: str, source: str) -> None:
        self._change(name, "done", message)
        self.agents[name].source = source
        self.emit("agent_completed", message, status="done", agent=name)

    def mark_failed(self) -> None:
        """Agents that were still working when the plan failed are marked failed."""
        for state in self.agents.values():
            if state.status == "working":
                state.status = "failed"

    def _change(self, name: str, status: str, message: str) -> None:
        self.agents[name].status = status
        self.agents[name].message = message

    def _store(self, event: dict) -> None:
        self.events.append(event)


class DatabaseProgress(ProgressTracker):
    """Saves each event, the agent states and the trip status in one transaction."""

    def __init__(self, database: Database, plan_id: str):
        super().__init__()
        self._db = database
        self._plan_id = plan_id
        self._result: PlanResult | None = None

    def _store(self, event: dict) -> None:
        super()._store(event)
        status = {"plan_completed": "completed", "plan_failed": "failed"}.get(event["event_type"], "running")
        with self._db.session() as session:
            changed = session.execute(
                update(Trip).where(Trip.id == self._plan_id).values(
                    status=status, stage=self.stage, progress_percent=self.percent, updated_at=utc_now()))
            if changed.rowcount == 0:
                raise PlanCancelledError(self._plan_id)  # deleted by the user meanwhile
            for state in self.agents.values():
                session.execute(
                    update(AgentProgress)
                    .where(AgentProgress.trip_id == self._plan_id, AgentProgress.name == state.name)
                    .values(status=state.status, message=state.message, source=state.source))
            session.add(PlanEvent(trip_id=self._plan_id, **event))
            if self._result is not None:
                session.add(self._result)

    def complete(self, result: PlanResultOut) -> None:
        """Save the plan and the 'completed' status together, so they can never disagree."""
        self._result = PlanResult(
            trip_id=self._plan_id, title=result.title, total_cost=str(result.budget.total_cost),
            within_budget=result.budget.within_budget, data=result.model_dump(mode="json", by_alias=True))
        self.set_stage("completed", 100)
        self.emit("plan_completed", "Your trip plan is ready", status="completed")

    def fail(self, message: str) -> None:
        self._result = None
        self.mark_failed()
        self.stage = "failed"
        self.emit("plan_failed", message, status="failed")
