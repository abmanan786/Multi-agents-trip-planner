"""GET /api/plans/{id}/events: live progress with Server-Sent Events (SSE)."""

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Header, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response, StreamingResponse

from app.api.plans import Trips
from app.exceptions import PlanNotFoundError
from app.schemas import ProgressEvent
from app.services.trip_service import TripService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["events"])

CHECK_SECONDS = 0.3
KEEP_ALIVE_SECONDS = 15


def format_event(event: ProgressEvent) -> str:
    """SSE text format. The id lets a browser continue where it stopped."""
    return f"id: {event.id}\nevent: {event.event_type}\ndata: {event.model_dump_json()}\n\n"


async def stream_events(request: Request, trips: TripService, plan_id: str, last_id: int) -> AsyncIterator[str]:
    """Send saved events until the plan is finished, deleted or the client leaves.

    Every check opens and closes its own short database session, so a stream that
    stays open does not keep any database resource.
    """
    silent = 0.0
    try:
        while not await request.is_disconnected():
            events, finished = await run_in_threadpool(trips.events_after, plan_id, last_id)
            for event in events:
                last_id = event.id
                yield format_event(event)
            if finished:
                return
            silent = 0.0 if events else silent + CHECK_SECONDS
            if silent >= KEEP_ALIVE_SECONDS:
                silent = 0.0
                yield ": keep-alive\n\n"
            await asyncio.sleep(CHECK_SECONDS)
    except PlanNotFoundError:
        return  # the trip was deleted during the stream
    except asyncio.CancelledError:
        logger.debug("SSE client for %s disconnected", plan_id)
        raise
    except Exception:
        logger.exception("SSE stream for %s stopped", plan_id)


@router.get("/plans/{plan_id}/events", summary="Live agent progress (SSE)",
            response_class=StreamingResponse,
            responses={200: {"content": {"text/event-stream": {}}}, 204: {"description": "No more events"}})
async def plan_events(plan_id: str, request: Request, trips: Trips,
                      last_event_id: Annotated[str | None, Header()] = None) -> Response:
    last_id = int(last_event_id) if last_event_id and last_event_id.isdigit() else 0
    # Checked before streaming starts, so an unknown ID still gets a normal 404 answer.
    events, finished = await run_in_threadpool(trips.events_after, plan_id, last_id)
    if finished and not events:
        return Response(status_code=204)  # tells the browser's EventSource to stop reconnecting
    return StreamingResponse(
        stream_events(request, trips, plan_id, last_id), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
