"""Groundwater storage at one cell, from GLDAS 2.2 with GRACE data assimilation.

GRACE and GRACE-FO weigh the water stored on land, measuring changes in gravity,
but they see blocks of roughly 300 km and cannot tell groundwater from soil
moisture. The GLDAS Catchment model (CLSM 2.2) assimilates their totals and
splits them into layers on a 0.25 degree grid, so its groundwater storage
(GWS) is the GRACE signal brought down to a scale and a layer a farm can use.
Daily since February 2003, from Giovanni.
"""

from datetime import date

from field_shift.data.giovanni import (
    EarthdataTokenMissingError,
    fetch_timeseries,
    timeseries_url,
)
from field_shift.data.http import JsonClient
from field_shift.settings import Settings

__all__ = ["EarthdataTokenMissingError", "fetch_groundwater"]

FIELD = "GLDAS_CLSM025_DA1_D_2_2_GWS_tavg"
"""Giovanni's data field id for GLDAS CLSM 2.2 daily groundwater storage (mm)."""
UNIT = "mm"
GRID_STEP = 0.25


def cell_center(latitude: float, longitude: float) -> tuple[float, float]:
    """Centre of the 0.25 degree cell holding the point."""

    def center(value: float, origin: float) -> float:
        return round(origin + (int((value - origin) / GRID_STEP) + 0.5) * GRID_STEP, 3)

    return center(latitude, -90.0), center(longitude, -180.0)


def groundwater_url(
    latitude: float, longitude: float, start_year: int, end_year: int
) -> str:
    return timeseries_url(
        FIELD, *cell_center(latitude, longitude), start_year, end_year
    )


async def fetch_groundwater(
    client: JsonClient,
    settings: Settings,
    latitude: float,
    longitude: float,
    start_year: int,
    end_year: int,
) -> dict[date, float]:
    """Groundwater storage (mm of water) per day at the point's cell."""
    url = groundwater_url(latitude, longitude, start_year, end_year)
    return await fetch_timeseries(client, settings, url, UNIT)
