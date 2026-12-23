from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class DataMode(StrEnum):
    LIVE = "live"
    """Calls NASA and records every response into the fixtures directory."""
    REPLAY = "replay"
    """Serves recorded responses only; a request never recorded fails."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", populate_by_name=True
    )

    agent_model: str = Field(
        default="gemini-flash-latest",
        validation_alias=AliasChoices("SWATH_MODEL", "FIELD_SHIFT_MODEL"),
    )
    model_timeout_seconds: float = Field(
        default=180.0,
        gt=0,
        validation_alias=AliasChoices(
            "SWATH_MODEL_TIMEOUT_SECONDS", "FIELD_SHIFT_MODEL_TIMEOUT_SECONDS"
        ),
    )
    """Time limit for one Gemini call; past it the call is made again."""
    model_attempts: int = Field(
        default=3,
        ge=1,
        validation_alias=AliasChoices(
            "SWATH_MODEL_ATTEMPTS", "FIELD_SHIFT_MODEL_ATTEMPTS"
        ),
    )
    data_mode: DataMode = Field(
        default=DataMode.LIVE,
        validation_alias=AliasChoices("SWATH_DATA_MODE", "FIELD_SHIFT_DATA_MODE"),
    )
    fixtures_dir: Path = Field(
        default=REPO_ROOT / "fixtures" / "http",
        validation_alias=AliasChoices("SWATH_FIXTURES_DIR", "FIELD_SHIFT_FIXTURES_DIR"),
    )
    http_timeout_seconds: float = Field(
        default=90.0,
        gt=0,
        validation_alias=AliasChoices(
            "SWATH_HTTP_TIMEOUT_SECONDS", "FIELD_SHIFT_HTTP_TIMEOUT_SECONDS"
        ),
    )
    climate_start_year: int = Field(
        default=2005,
        validation_alias=AliasChoices(
            "SWATH_CLIMATE_START_YEAR", "FIELD_SHIFT_CLIMATE_START_YEAR"
        ),
    )
    climate_end_year: int = Field(
        default=2024,
        validation_alias=AliasChoices(
            "SWATH_CLIMATE_END_YEAR", "FIELD_SHIFT_CLIMATE_END_YEAR"
        ),
    )
    ndvi_years: int = Field(
        default=3,
        ge=1,
        validation_alias=AliasChoices("SWATH_NDVI_YEARS", "FIELD_SHIFT_NDVI_YEARS"),
    )
    session_uri: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SWATH_SESSION_URI", "FIELD_SHIFT_SESSION_URI"),
    )
    """Where conversations are kept, as `adk web --session_service_uri` takes it
    (sqlite:///path.db, memory://, a SQLAlchemy URL). Unset, the terminal and
    `adk web` share src/swath/.adk/session.db."""
    earthdata_token: SecretStr | None = Field(
        default=None, validation_alias="EARTHDATA_TOKEN"
    )
    """Earthdata Login token for GES DISC (GPM IMERG). Without it, rain comes
    from NASA POWER only; replay mode never needs it."""
    earthdata_username: str | None = Field(
        default=None, validation_alias="EARTHDATA_USERNAME"
    )
    earthdata_password: SecretStr | None = Field(
        default=None, validation_alias="EARTHDATA_PASSWORD"
    )

    @property
    def has_earthdata_login(self) -> bool:
        return bool(
            self.earthdata_username
            and self.earthdata_username.strip()
            and self.earthdata_password
            and self.earthdata_password.get_secret_value().strip()
        )

    @property
    def has_earthdata_credentials(self) -> bool:
        return self.has_earthdata_login or bool(
            self.earthdata_token and self.earthdata_token.get_secret_value().strip()
        )

    earthdata_workers: int = Field(
        default=6,
        ge=1,
        le=16,
        validation_alias=AliasChoices(
            "SWATH_EARTHDATA_WORKERS", "FIELD_SHIFT_EARTHDATA_WORKERS"
        ),
    )
    rate_limit_per_min: int = Field(
        default=30,
        ge=0,
        validation_alias=AliasChoices("SWATH_RATE_LIMIT_PER_MIN"),
    )
    sentry_dsn: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("SWATH_SENTRY_DSN", "SENTRY_DSN"),
    )
    static_dir: Path | None = Field(
        default=None,
        validation_alias=AliasChoices("SWATH_STATIC_DIR"),
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
