"""SQLAlchemy tables."""

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    """SQLite does not store time zones, so naive UTC is saved everywhere."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Trip(Base):
    """One submitted request and its current status."""

    __tablename__ = "trips"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    origin: Mapped[str] = mapped_column(String(40))
    destination: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(Date)
    request: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    stage: Mapped[str] = mapped_column(String(40), default="queued")
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)

    agents: Mapped[list["AgentProgress"]] = relationship(
        cascade="all, delete-orphan", order_by="AgentProgress.position")
    events: Mapped[list["PlanEvent"]] = relationship(cascade="all, delete-orphan")
    result: Mapped["PlanResult | None"] = relationship(cascade="all, delete-orphan", uselist=False)


class AgentProgress(Base):
    """Latest state of one agent. Each trip has exactly five rows."""

    __tablename__ = "agent_progress"
    __table_args__ = (UniqueConstraint("trip_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="idle")
    message: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str | None] = mapped_column(String(10), default=None)


class PlanEvent(Base):
    """History of progress events. The SSE endpoint streams these rows."""

    __tablename__ = "plan_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(30))
    agent: Mapped[str | None] = mapped_column(String(30), default=None)
    status: Mapped[str] = mapped_column(String(20))
    message: Mapped[str] = mapped_column(Text)
    progress_percent: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class PlanResult(Base):
    """Final plan. The full JSON is stored; key figures are copied for the trip list."""

    __tablename__ = "plan_results"

    trip_id: Mapped[str] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    total_cost: Mapped[str] = mapped_column(String(30))  # text keeps the Decimal exact
    within_budget: Mapped[bool]
    data: Mapped[dict] = mapped_column(JSON)
