import json

import pytest
from google.adk.evaluation.eval_case import (
    IntermediateData,
    Invocation,
    InvocationEvent,
    InvocationEvents,
)
from google.adk.evaluation.eval_metrics import EvalMetric, EvalStatus
from google.genai import types

from field_shift.evaluation import check_profile, profile_extraction_score

PROFILE = {
    "latitude": -12.8,
    "longitude": -56.2,
    "coordinates_source": "informado",
    "current_rotation": {"verao": "soja", "safrinha": "milho_safrinha"},
    "priorities": {
        "agua": 0.5,
        "solo": 0.9,
        "nitrogenio": 0.3,
        "pragas": 0.9,
        "renda": 0.7,
        "forragem": 0.0,
    },
    "constraints": {"has_livestock": False, "excluded_crops": ["algodao_2a"]},
}


def _text(value: str) -> list[types.Part]:
    return [types.Part(text=value)]


def _invocations(expected: dict) -> tuple[Invocation, Invocation]:
    user = types.Content(role="user", parts=_text("..."))
    actual = Invocation(
        user_content=user,
        intermediate_data=InvocationEvents(
            invocation_events=[
                InvocationEvent(
                    author="intake",
                    content=types.Content(
                        role="model", parts=_text('{"status": "pronto"}')
                    ),
                ),
                InvocationEvent(
                    author="extract",
                    content=types.Content(
                        role="model", parts=_text(json.dumps(PROFILE))
                    ),
                ),
            ]
        ),
    )
    reference = Invocation(
        user_content=user,
        intermediate_data=IntermediateData(
            intermediate_responses=[("expected_profile", _text(json.dumps(expected)))]
        ),
    )
    return actual, reference


def test_a_profile_that_meets_every_expectation_passes() -> None:
    actual, reference = _invocations(
        {
            "current_rotation": {"verao": "soja", "safrinha": "milho_safrinha"},
            "has_livestock": False,
            "high_priorities": ["solo", "pragas"],
            "low_priorities": ["forragem"],
            "near": [-12.8, -56.2, 0.01],
        }
    )

    result = profile_extraction_score(
        EvalMetric(metric_name="profile_extraction_score"), [actual], [reference]
    )

    assert (result.overall_score, result.overall_eval_status) == (
        1.0,
        EvalStatus.PASSED,
    )


def test_each_unmet_expectation_costs_its_share_of_the_score() -> None:
    actual, reference = _invocations(
        {"excluded_crops": ["algodao_1a", "algodao_2a"], "has_livestock": False}
    )

    result = profile_extraction_score(
        EvalMetric(metric_name="profile_extraction_score"), [actual], [reference]
    )

    # The intake's status is checked too: 1 of 3 checks unmet.
    assert result.overall_eval_status is EvalStatus.FAILED
    assert result.overall_score == pytest.approx(2 / 3)


def test_messages_name_what_the_intake_got_wrong() -> None:
    failures = check_profile(
        PROFILE,
        {"coordinates_source": "estimado pelo municipio", "high_priorities": ["agua"]},
    )

    assert len(failures) == 2
    assert any("agua=0.5" in f for f in failures)


def test_a_case_that_expects_a_question_fails_when_the_intake_goes_ahead() -> None:
    from field_shift.evaluation import check_turn

    assert check_turn("perguntar", None, {"status": "perguntar"}) == []
    assert check_turn("pronto", PROFILE, {"status": "perguntar"})


def test_crops_outside_the_catalog_and_the_reply_are_checked() -> None:
    from field_shift.evaluation import check_turn

    wheat = PROFILE | {"unknown_crops": ["Trigo de sequeiro"]}

    assert check_turn("pronto", wheat, {"unknown_crops": ["trigo"]}) == []
    assert check_turn("pronto", PROFILE, {"unknown_crops": ["trigo"]})
    assert check_turn("pronto", wheat, {"unknown_crops": []})
    asked = {"reply_contains": "não sei avaliar trigo"}
    assert check_turn("pronto", wheat, asked, "Ainda não sei avaliar trigo: …") == []
    assert check_turn("pronto", wheat, asked, "Aqui está o relatório")


def test_lab_reports_are_checked() -> None:
    from field_shift.evaluation import check_profile

    lab = PROFILE | {
        "nematodes": [{"species": "heterodera_glycines"}],
        "soil_test": {"clay_pct": 45.0, "k_mg_dm3": 58.7},
    }

    assert (
        check_profile(
            lab,
            {
                "nematodes": ["heterodera_glycines"],
                "soil_test": {"clay_pct": 45, "k_mg_dm3": 58.65},
            },
        )
        == []
    )
    assert check_profile(lab, {"nematodes": []})
    assert check_profile(PROFILE, {"soil_test": {"clay_pct": 45}})
