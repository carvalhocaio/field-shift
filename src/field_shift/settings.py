from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field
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
        default="gemini-flash-latest", validation_alias="FIELD_SHIFT_MODEL"
    )
    data_mode: DataMode = Field(
        default=DataMode.LIVE, validation_alias="FIELD_SHIFT_DATA_MODE"
    )
    fixtures_dir: Path = Field(
        default=REPO_ROOT / "fixtures" / "http",
        validation_alias="FIELD_SHIFT_FIXTURES_DIR",
    )
    http_timeout_seconds: float = Field(
        default=90.0, gt=0, validation_alias="FIELD_SHIFT_HTTP_TIMEOUT_SECONDS"
    )
    climate_start_year: int = Field(
        default=2005, validation_alias="FIELD_SHIFT_CLIMATE_START_YEAR"
    )
    climate_end_year: int = Field(
        default=2024, validation_alias="FIELD_SHIFT_CLIMATE_END_YEAR"
    )
    ndvi_years: int = Field(default=3, ge=1, validation_alias="FIELD_SHIFT_NDVI_YEARS")


@lru_cache
def get_settings() -> Settings:
    return Settings()
