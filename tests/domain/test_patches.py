from datetime import date

from field_shift.data.hls import FieldScenes, Scene
from field_shift.domain.patches import summarize_patches

SIDE = 10
PIXELS = [(c * 30.0 + 15, -(r * 30.0 + 15)) for r in range(SIDE) for c in range(SIDE)]


def _field(green: int, weak: set[int], dry: int = 2) -> FieldScenes:
    scenes = [
        Scene(
            day=date(2024, 5, 1 + i),
            sensor="S30",
            ndvi=[0.55 if i_px in weak else 0.85 for i_px in range(len(PIXELS))],
        )
        for i in range(green)
    ]
    scenes += [
        Scene(day=date(2024, 8, 1 + i), sensor="L30", ndvi=[0.25] * len(PIXELS))
        for i in range(dry)
    ]
    scenes.append(Scene(day=date(2024, 1, 5), sensor="L30", ndvi=[None] * len(PIXELS)))
    return FieldScenes(tile="T21LWF", pixels=PIXELS, scenes=scenes)


def test_a_corner_that_stays_less_green_is_one_patch_on_that_side() -> None:
    north_east = {r * SIDE + c for r in range(3) for c in range(7, 10)}

    patches = summarize_patches(_field(green=3, weak=north_east), 2024)

    assert patches.clear_scenes == 5  # the cloudy January scene is left out
    assert patches.green_scenes == 3
    assert patches.green_months == [5]
    assert patches.field_ndvi == 0.85
    assert patches.weak_pixels == 9
    assert patches.weak_ha == 0.8
    assert patches.weak_where == "nordeste"
    assert patches.weak_clustered_share == 1.0
    assert patches.monthly_ndvi == {5: 0.85, 8: 0.25}


def test_dots_all_over_the_field_are_scattered() -> None:
    dots = {0, 9, 90, 99, 45}

    patches = summarize_patches(_field(green=3, weak=dots), 2024)

    assert patches.weak_where == "espalhadas pelo talhão"
    assert patches.weak_clustered_share == 0.0


def test_a_uniform_crop_or_too_few_green_scenes() -> None:
    assert summarize_patches(_field(green=3, weak=set()), 2024).weak_pixels == 0
    one = summarize_patches(_field(green=1, weak={0}), 2024)
    assert one.weak_pixels is None
    assert one.green_scenes == 1
