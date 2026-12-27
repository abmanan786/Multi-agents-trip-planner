"""Application settings. Every value comes from environment variables / .env."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# CrewAI reads these when it is imported, so they are set here, before any import of it.
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

SUPPORTED_MODES = ("mock", "live")
SUPPORTED_PROVIDERS = ("gemini", "groq")
SUPPORTED_WEATHER = ("local", "open_meteo")


@dataclass(frozen=True)
class Settings:
    """Read-only settings object shared by the whole application."""

    llm_mode: str = "mock"
    llm_provider: str = "gemini"
    llm_model: str = ""
    # repr=False keeps the secret out of logs and error messages
    llm_api_key: str = field(default="", repr=False)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 2
    weather_provider: str = "local"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'tripmind.db').as_posix()}"
    data_dir: Path = BACKEND_DIR / "app" / "data"
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
    mock_step_delay: float = 0.8
    max_parallel_plans: int = 2

    @property
    def llm_ready(self) -> bool:
        """True when live mode has everything it needs to call the provider."""
        return self.llm_mode == "live" and bool(self.llm_api_key and self.llm_model)


def _choice(name: str, default: str, allowed: tuple[str, ...]) -> str:
    value = (os.getenv(name) or default).strip().lower()
    if value not in allowed:
        raise ValueError(f"{name} must be one of: {', '.join(allowed)}")
    return value


def _number(name: str, default: float, low: float, high: float) -> float:
    raw = (os.getenv(name) or str(default)).strip()
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")
    return value


def load_settings() -> Settings:
    """Build Settings from backend/.env and the process environment."""
    load_dotenv(BACKEND_DIR / ".env")
    provider = _choice("LLM_PROVIDER", "gemini", SUPPORTED_PROVIDERS)
    key_name = "GEMINI_API_KEY" if provider == "gemini" else "GROQ_API_KEY"
    origins = os.getenv("CORS_ORIGINS") or ",".join(Settings.cors_origins)
    return Settings(
        llm_mode=_choice("LLM_MODE", "mock", SUPPORTED_MODES),
        llm_provider=provider,
        llm_model=(os.getenv("LLM_MODEL") or "").strip(),
        llm_api_key=(os.getenv(key_name) or "").strip(),
        groq_base_url=(os.getenv("GROQ_BASE_URL") or Settings.groq_base_url).strip(),
        llm_timeout_seconds=int(_number("LLM_TIMEOUT_SECONDS", 60, 5, 600)),
        llm_max_retries=int(_number("LLM_MAX_RETRIES", 2, 0, 2)),
        weather_provider=_choice("WEATHER_PROVIDER", "local", SUPPORTED_WEATHER),
        database_url=(os.getenv("DATABASE_URL") or Settings.database_url).strip(),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        mock_step_delay=_number("MOCK_STEP_DELAY", 0.8, 0, 10),
        max_parallel_plans=int(_number("MAX_PARALLEL_PLANS", 2, 1, 8)),
    )
