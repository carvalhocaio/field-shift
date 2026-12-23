"""Custom `adk eval` metric: did the intake read the farmer's message right?

The LLM-judged rubrics grade the report; this metric grades, deterministically,
the structured profile the intake node extracted, since every downstream number
depends on it. Each eval case states what it expects in its reference invocation
as an intermediate response authored by `expected_profile`, whose text is a
JSON object with any of these keys:

    current_rotation      {"verao": ..., "safrinha": ..., "entressafra": ...}
    has_livestock         true / false
    excluded_crops        crop ids that must all be excluded
    high_priorities       priority names that must weigh >= 0.7
    low_priorities        priority names that must weigh <= 0.3
    coordinates_source    "informado" / "estimado pelo municipio"
    near                  [latitude, longitude, tolerance in degrees]
    boundary_vertices     number of vertices in the field contour
    unknown_crops         crops outside the catalog the profile must list (each
                          a case-insensitive substring); [] means none
    reply_contains        text the agent's reply to this turn must contain
    nematodes             species ids the lab report must yield; [] means none
    soil_test             {field: value} the soil test must yield (within 2%)
    status                "perguntar" (the intake must ask) / "pronto"

The intake node decides ({"status", "pergunta"}) and, when it goes ahead, the
extract node writes the profile; a case that expects a question checks only
`status`, since there is no profile yet.
"""

import json
from typing import Any

from google.adk.evaluation.eval_case import (
    ConversationScenario,
    IntermediateData,
    Invocation,
    InvocationEvents,
)
from google.adk.evaluation.eval_metrics import EvalMetric, EvalStatus
from google.adk.evaluation.evaluator import EvaluationResult, PerInvocationResult

from swath.profile import FieldProfile

HIGH = 0.7
LOW = 0.3
EXPECTATION_AUTHOR = "expected_profile"
INTAKE_AUTHOR = "intake"
EXTRACT_AUTHOR = "extract"


def _texts_by_author(invocation: Invocation | None, author: str) -> list[str]:
    data = invocation.intermediate_data if invocation else None
    pairs: list[tuple[str, list]] = []
    if isinstance(data, IntermediateData):
        pairs = [(a, parts) for a, parts in data.intermediate_responses]
    elif isinstance(data, InvocationEvents):
        pairs = [
            (e.author, e.content.parts or [])
            for e in data.invocation_events
            if e.content
        ]
    return [p.text for a, parts in pairs if a == author for p in parts if p.text]


def check_profile(profile: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    """Returns one message per unmet expectation (empty list: all met)."""
    failures: list[str] = []
    if "current_rotation" in expected:
        got = {
            k: profile["current_rotation"].get(k) for k in expected["current_rotation"]
        }
        if got != expected["current_rotation"]:
            failures.append(f"rotação atual {got} != {expected['current_rotation']}")
    if "has_livestock" in expected:
        got = profile["constraints"]["has_livestock"]
        if got != expected["has_livestock"]:
            failures.append(f"has_livestock {got} != {expected['has_livestock']}")
    missing = set(expected.get("excluded_crops", [])) - set(
        profile["constraints"]["excluded_crops"]
    )
    if missing:
        failures.append(f"culturas não excluídas: {sorted(missing)}")
    weights = profile["priorities"]
    failures += [
        f"prioridade {name}={weights[name]} deveria ser >= {HIGH}"
        for name in expected.get("high_priorities", [])
        if weights[name] < HIGH
    ]
    failures += [
        f"prioridade {name}={weights[name]} deveria ser <= {LOW}"
        for name in expected.get("low_priorities", [])
        if weights[name] > LOW
    ]
    if (
        "coordinates_source" in expected
        and profile["coordinates_source"] != expected["coordinates_source"]
    ):
        failures.append(
            f"coordinates_source {profile['coordinates_source']!r} != "
            f"{expected['coordinates_source']!r}"
        )
    if "boundary_vertices" in expected:
        got_vertices = len(profile.get("boundary") or [])
        if got_vertices != expected["boundary_vertices"]:
            failures.append(
                f"contorno com {got_vertices} vértices != "
                f"{expected['boundary_vertices']}"
            )
    if "unknown_crops" in expected:
        got_crops = [c.lower() for c in profile.get("unknown_crops") or []]
        wanted = [c.lower() for c in expected["unknown_crops"]]
        if not wanted and got_crops:
            failures.append(f"culturas fora do catálogo {got_crops} != []")
        failures += [
            f"{name!r} não está em unknown_crops {got_crops}"
            for name in wanted
            if not any(name in crop for crop in got_crops)
        ]
    if "nematodes" in expected:
        got_nematodes = sorted({n["species"] for n in profile.get("nematodes") or []})
        if got_nematodes != sorted(expected["nematodes"]):
            failures.append(
                f"nematoides {got_nematodes} != {sorted(expected['nematodes'])}"
            )
    for name, value in expected.get("soil_test", {}).items():
        got_val = (profile.get("soil_test") or {}).get(name)
        if got_val is None or abs(got_val - value) > 0.02 * abs(value) + 1e-9:
            failures.append(f"análise de solo {name}={got_val} != {value}")
    if "near" in expected:
        lat, lon, tolerance = expected["near"]
        if (
            abs(profile["latitude"] - lat) > tolerance
            or abs(profile["longitude"] - lon) > tolerance
        ):
            failures.append(
                f"coordenadas ({profile['latitude']}, {profile['longitude']}) "
                f"longe de ({lat}, {lon}) ± {tolerance}°"
            )
    return failures


def _final_text(invocation: Invocation) -> str:
    content = invocation.final_response
    return "".join(p.text or "" for p in (content.parts or [])) if content else ""


def _as_validated(raw: dict[str, Any]) -> dict[str, Any]:
    """The profile as the graph uses it (with a boundary, the point is its
    centroid); the raw output if it does not validate."""
    try:
        return FieldProfile.model_validate(raw).model_dump(mode="json")
    except ValueError:
        return raw


def check_turn(
    status: str,
    profile: dict[str, Any] | None,
    expected: dict[str, Any],
    reply: str = "",
) -> list[str]:
    """Checks the intake decision and the reply, then the extracted profile."""
    expected = dict(expected)
    wanted_status = expected.pop("status", "pronto")
    failures = []
    if status != wanted_status:
        failures.append(f"status {status!r} != {wanted_status!r}")
    wanted_reply = expected.pop("reply_contains", None)
    if wanted_reply is not None and wanted_reply.lower() not in reply.lower():
        failures.append(f"a resposta não contém {wanted_reply!r}")
    if not expected:
        return failures
    if profile is None:
        return [*failures, *(f"sem perfil para checar {k}" for k in expected)]
    return failures + check_profile(profile, expected)


def profile_extraction_score(
    eval_metric: EvalMetric,
    actual_invocations: list[Invocation],
    expected_invocations: list[Invocation] | None,
    conversation_scenario: ConversationScenario | None = None,
) -> EvaluationResult:
    """Fraction of the case's profile expectations the intake met; passes at 1."""
    results = []
    for i, actual in enumerate(actual_invocations):
        expected_inv = expected_invocations[i] if expected_invocations else None
        expectations = _texts_by_author(expected_inv, EXPECTATION_AUTHOR)
        decisions = _texts_by_author(actual, INTAKE_AUTHOR)
        extracted = _texts_by_author(actual, EXTRACT_AUTHOR)
        if not expectations:
            results.append(
                PerInvocationResult(
                    actual_invocation=actual,
                    expected_invocation=expected_inv,
                    eval_status=EvalStatus.NOT_EVALUATED,
                )
            )
            continue
        expected = json.loads(expectations[0])
        if not decisions:
            score = 0.0
        else:
            failures = check_turn(
                json.loads(decisions[-1]).get("status", ""),
                _as_validated(json.loads(extracted[-1])) if extracted else None,
                expected,
                _final_text(actual),
            )
            checks = len(expected) + ("status" not in expected)
            score = max(0.0, 1 - len(failures) / checks)
            if failures:
                print(f"[profile_extraction] {'; '.join(failures)}")
        results.append(
            PerInvocationResult(
                actual_invocation=actual,
                expected_invocation=expected_inv,
                score=score,
                eval_status=EvalStatus.PASSED if score == 1.0 else EvalStatus.FAILED,
            )
        )

    scored = [r for r in results if r.score is not None]
    if not scored:
        return EvaluationResult(per_invocation_results=results)
    scores = [r.score for r in scored if r.score is not None]
    overall = sum(scores) / len(scores)
    return EvaluationResult(
        overall_score=overall,
        overall_eval_status=(
            EvalStatus.PASSED
            if all(r.eval_status is EvalStatus.PASSED for r in scored)
            else EvalStatus.FAILED
        ),
        per_invocation_results=results,
    )
