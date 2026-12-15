import json
from pathlib import Path

from field_shift.eval_runs import collect, report, results_since


def _case(eval_id: str, status: int, score: float | None, rubric: float = 1.0):
    metrics = (
        []
        if score is None
        else [
            {"metric_name": "profile_extraction_score", "score": 1.0},
            {
                "metric_name": "rubric_based_final_response_quality_v1",
                "score": score,
                "details": {"rubric_scores": [{"rubric_id": "r", "score": rubric}]},
            },
            {"metric_name": "invocation_duration_v1", "score": 60.0},
        ]
    )
    return {
        "eval_set_id": "s",
        "eval_id": eval_id,
        "final_eval_status": status,
        "overall_eval_metric_results": metrics,
    }


def test_runs_are_grouped_by_case_and_crashes_kept_apart() -> None:
    result = {
        "eval_case_results": [
            _case("a", 1, 1.0),
            _case("a", 2, 0.75, rubric=0.0),
            _case("a", 2, None),
        ]
    }

    [case] = collect([result])

    assert (case.passed, case.failed, case.crashed) == (1, 1, 1)
    assert case.rubrics["r"] == [1.0, 0.0]
    text = report([case])
    assert "| 1/3 (1 sem resultado) | 1,00 | 0,75 a 1,00 | 60 |" in text
    assert "| `r` | 0,50 | 1/2 |" in text


def test_only_results_created_after_the_start_are_read(tmp_path: Path) -> None:
    for stamp in (100.0, 200.0):
        result = {"creation_timestamp": stamp, "eval_case_results": []}
        # adk stores the result as a JSON string inside the file
        (tmp_path / f"x_{stamp}.evalset_result.json").write_text(
            json.dumps(json.dumps(result))
        )

    [result] = results_since(tmp_path, 150.0)

    assert result["creation_timestamp"] == 200.0
