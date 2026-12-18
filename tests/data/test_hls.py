from field_shift.data.hls import fetch_field_scenes, ndvi_x1000, parse_granules
from field_shift.data.http import JsonClient
from tests.domain.test_field import SQUARE

BASE = "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/HLSS30.020/X/"


def test_fmask_and_fill_values_hide_a_pixel() -> None:
    assert ndvi_x1000(500, 3500, 0b0100_0000) == 750  # low aerosol is fine
    assert ndvi_x1000(500, 3500, 0b0000_0010) is None  # cloud
    assert ndvi_x1000(500, 3500, 0b0000_1000) is None  # cloud shadow
    assert ndvi_x1000(500, 3500, 255) is None
    assert ndvi_x1000(-9999, 3500, 0) is None


def test_granule_names_give_sensor_tile_and_day() -> None:
    title = "HLS.S30.T21LWF.2024046T135709.v2.0"
    payload = {
        "feed": {
            "entry": [
                {
                    "title": title,
                    "links": [
                        {"href": f"s3://bucket/{title}.B04.tif"},
                        {"href": f"{BASE}{title}.B04.tif"},
                    ],
                }
            ]
        }
    }

    (granule,) = parse_granules(payload, "S30")

    assert (granule.tile, str(granule.day)) == ("T21LWF", "2024-02-15")
    assert granule.base == f"{BASE}{title}."
    assert parse_granules(payload, "L30") == []


async def test_the_recorded_field_has_its_30_m_pixels_in_every_scene(
    replay_settings,
) -> None:
    field = await fetch_field_scenes(
        JsonClient(replay_settings), replay_settings, SQUARE, 2024
    )

    assert field.tile == "T21LWF"
    assert len(field.pixels) == 2625  # 236 ha / 0.09 ha
    assert len(field.scenes) == 53
    assert all(len(s.ndvi) == 2625 for s in field.scenes)


async def test_a_field_smaller_than_a_modis_pixel_still_has_its_own_pixels(
    replay_settings,
) -> None:
    small = [(-12.8, -56.2), (-12.8, -56.1985), (-12.8015, -56.1985), (-12.8015, -56.2)]

    field = await fetch_field_scenes(
        JsonClient(replay_settings), replay_settings, small, 2024
    )

    assert len(field.pixels) == 25  # 2.7 ha, against 5.4 ha for one MODIS pixel
