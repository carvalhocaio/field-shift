import pytest

from field_shift.domain.field import (
    area_ha,
    centroid,
    contains,
    contains_xy,
    latlon_to_utm,
    sinusoidal_to_latlon,
)
from field_shift.profile import FieldProfile

# ~1.55 x 1.52 km around the demo point
SQUARE = [
    (-12.793, -56.207),
    (-12.793, -56.193),
    (-12.807, -56.193),
    (-12.807, -56.207),
]


def test_area_and_centroid_of_a_square_field() -> None:
    assert area_ha(SQUARE) == pytest.approx(236.3, abs=0.5)
    lat, lon = centroid(SQUARE)
    assert (lat, lon) == pytest.approx((-12.8, -56.2), abs=1e-6)


def test_a_geojson_closing_vertex_does_not_change_anything() -> None:
    assert area_ha([*SQUARE, SQUARE[0]]) == pytest.approx(area_ha(SQUARE))


def test_points_inside_and_outside_an_l_shaped_field() -> None:
    l_shape = [(0, 0), (0, 2), (1, 2), (1, 1), (2, 1), (2, 0)]

    assert contains(l_shape, (0.5, 1.5))
    assert contains(l_shape, (1.5, 0.5))
    assert not contains(l_shape, (1.5, 1.5))


def test_sinusoidal_round_trip_at_the_equator() -> None:
    assert sinusoidal_to_latlon(0.0, 0.0) == (0.0, 0.0)


def test_with_a_boundary_the_profile_point_is_its_centroid() -> None:
    profile = FieldProfile(
        field_name="T",
        latitude=-13.5,  # whatever the model said
        longitude=-55.0,
        coordinates_source="estimado pelo municipio",
        current_rotation={"verao": "soja"},
        priorities={},
        constraints={},
        boundary=SQUARE,
    )

    assert (profile.latitude, profile.longitude) == pytest.approx((-12.8, -56.2))
    assert profile.coordinates_source == "informado"
    assert profile.area_ha == pytest.approx(236.3, abs=0.5)


def test_a_degenerate_boundary_is_dropped_instead_of_failing() -> None:
    profile = FieldProfile(
        field_name="T",
        latitude=-12.8,
        longitude=-56.2,
        coordinates_source="informado",
        current_rotation={"verao": "soja"},
        priorities={},
        constraints={},
        boundary=[(-12.8, -56.2), (-12.8, -56.2), (-12.8, -56.2)],
    )

    assert profile.boundary is None


def test_the_closing_vertex_of_a_geojson_ring_is_dropped() -> None:
    profile = FieldProfile(
        field_name="T",
        latitude=-12.8,
        longitude=-56.2,
        coordinates_source="informado",
        current_rotation={"verao": "soja"},
        priorities={},
        constraints={},
        boundary=[list(v) for v in [*SQUARE, SQUARE[0]]],
    )

    assert len(profile.boundary) == 4


def test_the_offline_pixel_grid_is_the_one_the_modis_service_returns() -> None:
    import json

    from field_shift.data.modis import pixel_centers
    from field_shift.domain.field import modis_pixels_inside
    from field_shift.settings import REPO_ROOT

    recorded = json.loads(
        (
            REPO_ROOT / "fixtures/http/modis_ornl_gov/7ba78a0b283ae254908e.json"
        ).read_text()
    )
    served = [p for p in pixel_centers(recorded) if contains(SQUARE, p)]

    offline = modis_pixels_inside(SQUARE)

    assert len(offline) == len(served) == 39
    for a, b in zip(sorted(offline), sorted(served), strict=True):
        assert a == pytest.approx(b, abs=1e-6)


def test_utm_matches_known_coordinates() -> None:
    # 45 N on the central meridian of zone 31: the textbook northing.
    assert latlon_to_utm((45.0, 3.0), 31) == pytest.approx(
        (500_000, 4_982_950.4), abs=0.1
    )
    # HLS keeps the northern false northing south of the equator.
    assert latlon_to_utm((0.0, -57.0), 21) == pytest.approx((500_000, 0.0))
    east, north = latlon_to_utm((-12.8, -56.2), 21)
    assert north < 0
    assert east == pytest.approx(586_824.6, abs=1)


def test_a_point_is_inside_a_projected_square() -> None:
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert contains_xy(square, 5, 5)
    assert not contains_xy(square, 15, 5)
