"""Application settings — single source of truth for env-driven config.

Reads `.env` from the repo root via `pydantic-settings`. Every other module
should `from apps.api.config import get_settings` instead of touching
`os.environ` directly. That keeps the env contract documented in one place
and lets tests override via dependency overrides instead of monkey-patching.

The fields here mirror `.env.example`. When you add a new env var:
  1. Add it to `.env.example` with a comment explaining what it does.
  2. Add a typed field here (with the same default as `.env.example`).
  3. Reference `get_settings()` from the consumer, not `os.environ[...]`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- 1. Environment / runtime ---------------------------------------------
    app_env: Literal["development", "staging", "production"] = "development"
    api_port: int = 8000
    web_port: int = 3000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # --- 2. LLM backend dispatch ----------------------------------------------
    llm_backend: Literal["fake", "recorded", "gigachat"] = "fake"
    llm_concurrency: int = 1
    pipeline_wallclock_seconds: float = 300.0
    judge_parallelism: int = 1
    judge_batch_mode: bool = False
    gigachat_timeout_s: float = 120.0
    gigachat_max_retries: int = 3
    gigachat_min_interval_s: float = 1.5
    gigachat_max_tokens: int = 6144
    gigachat_max_tokens_generator: int = 16384

    # --- 3. Database ----------------------------------------------------------
    # Async URL: hot path (FastAPI handlers). Sync URL: Alembic + scripts.
    # Defaults match .env.example so tests can construct Settings without env.
    database_url: str = "postgresql+asyncpg://teacherflow:teacherflow@localhost:5432/teacherflow"
    alembic_database_url: str = "postgresql://teacherflow:teacherflow@localhost:5432/teacherflow"

    # --- 4. Redis -------------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"

    # --- 5. Auth / JWT --------------------------------------------------------
    jwt_secret: str = Field(
        default="INSECURE_DEV_SECRET_CHANGE_IN_PRODUCTION",
        description="Secret key for signing JWT tokens. Generate via `openssl rand -base64 32`.",
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # --- 6. Public URLs / CORS -------------------------------------------------
    public_api_url: str = "http://localhost:8000"
    public_web_url: str = "http://localhost:3000"
    public_share_url: str = "http://localhost:3000/share"
    media_root: str = "data/media"
    cors_allow_origins: str = Field(
        default="http://localhost:3000",
        description="Comma-separated list of origins allowed by CORS middleware.",
    )

    # --- 7. Rate limits (in-process, plan §4) ---------------------------------
    rate_limit_enabled: bool = True
    rate_limit_generate_per_hour: int = 20
    rate_limit_api_per_minute: int = 100

    # --- 8. Subject catalog rollout (plan phase 8) ----------------------------
    subject_catalog_enabled: bool = Field(
        default=True,
        description="Expose GET /subjects/catalog and validate tasks against catalog.",
    )
    subjects_all_enabled: bool = Field(
        default=False,
        description=(
            "When false, API/UI only offer demo subjects (math, english). "
            "Set SUBJECTS_ALL_ENABLED=1 in dev .env or prod after rollout sign-off."
        ),
    )
    subjects_report_only_goldset: bool = Field(
        default=True,
        description="Non-blocking goldset dirs fail as report-only, not CI gate.",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings singleton. Tests can clear via `get_settings.cache_clear()`."""
    return Settings()
