"""FastAPI application: start-up, middleware, error handling and routes."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.api import events, options, plans
from app.config import Settings, load_settings
from app.database import Database
from app.exceptions import TripMindError
from app.planner import TripPlanner
from app.services.trip_service import TripService
from app.utils.data_loader import TravelData

# Libraries log warnings only; our own modules also log normal information.
logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("app").setLevel(logging.INFO)
logger = logging.getLogger(__name__)


def error_response(status: int, code: str, message: str, details: list[dict] | None = None) -> JSONResponse:
    """Every error of the API has this same shape."""
    return JSONResponse({"error": {"code": code, "message": message, "details": details or []}}, status)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(TripMindError)
    async def known_error(_: Request, exc: TripMindError):
        return error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in e["loc"] if p != "body") or "request",
                    "message": e["msg"].removeprefix("Value error, ")} for e in exc.errors()]
        return error_response(422, "validation_error", "Please correct the highlighted fields", details)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        return error_response(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_: Request, exc: SQLAlchemyError):
        logger.error("Database error: %s", type(exc).__name__, exc_info=exc)
        return error_response(500, "database_error", "The database is not available. Please try again.")

    @app.exception_handler(Exception)
    async def unknown_error(_: Request, exc: Exception):
        # Details go to the server log only, never to the client.
        logger.error("Unexpected error", exc_info=exc)
        return error_response(500, "internal_error", "Something went wrong. Please try again.")


def create_app(settings: Settings | None = None, planner: TripPlanner | None = None) -> FastAPI:
    """Build the app. Tests pass their own settings (separate database) and planner."""
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        data = TravelData(settings.data_dir)  # stops the start-up if a dataset is broken
        database = Database(settings.database_url)
        database.create_tables()
        trips = TripService(database, planner or TripPlanner(settings, data), settings.max_parallel_plans)
        interrupted = trips.recover_interrupted()
        if interrupted:
            logger.warning("%d interrupted plan(s) marked as failed", interrupted)
        if settings.llm_mode == "live" and not settings.llm_ready:
            logger.warning("LLM_MODE=live but the API key or LLM_MODEL is empty: rules will be used")
        app.state.settings, app.state.data = settings, data
        app.state.database, app.state.trips = database, trips
        logger.info("TripMind AI started in %s mode", settings.llm_mode)
        yield
        trips.shutdown()
        database.close()

    app = FastAPI(
        title="TripMind AI", version="1.0.0", lifespan=lifespan,
        description="Multi-agent AI travel planner. University prototype: all travel data is sample data.")
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"])
    register_error_handlers(app)

    @app.get("/health", tags=["health"], summary="Application health")
    def health(request: Request):
        database_ok = request.app.state.database.is_alive()
        body = {"status": "ok" if database_ok else "degraded", "database": "ok" if database_ok else "error",
                "llm_mode": settings.llm_mode, "llm_ready": settings.llm_ready, "version": app.version}
        return JSONResponse(body, 200 if database_ok else 503)

    for module in (options, plans, events):
        app.include_router(module.router)
    return app


app = create_app()
