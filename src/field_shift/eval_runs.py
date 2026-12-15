"""Summarizes an `adk eval --num_runs N` result: how often each case passed,
how much each metric and rubric moved between runs, and which runs crashed
(NASA or Gemini outage) instead of failing on their merits.

    uv run python -m field_shift.eval_runs path/to/*.evalset_result.json
    uv run python -m field_shift.eval_runs --since EPOCH HISTORY_DIR
"""

import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean
from typing import Any

PASSED = 1
GATED = ("profile_extraction_score", "rubric_based_final_response_quality_v1")
"""Metrics with a threshold; the others (tokens, duration) only inform."""


@dataclass
class CaseRuns:
    eval_set_id: str
    eval_id: str
    passed: int = 0
    failed: int = 0
    crashed: int = 0
    scores: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    rubrics: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    seconds: list[float] = field(default_factory=list)

    @property
    def runs(self) -> int:
        return self.passed + self.failed + self.crashed


def load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text())
    return json.loads(data) if isinstance(data, str) else data


def collect(results: list[dict[str, Any]]) -> list[CaseRuns]:
    cases: dict[tuple[str, str], CaseRuns] = {}
    for result in results:
        for case in result["eval_case_results"]:
            key = (case["eval_set_id"], case["eval_id"])
            runs = cases.setdefault(key, CaseRuns(*key))
            metrics = case.get("overall_eval_metric_results") or []
            if not metrics:
                runs.crashed += 1
                continue
            if case["final_eval_status"] == PASSED:
                runs.passed += 1
            else:
                runs.failed += 1
            for metric in metrics:
                name, score = metric["metric_name"], metric.get("score")
                if name == "invocation_duration_v1" and score is not None:
                    runs.seconds.append(score)
                if name not in GATED or score is None:
                    continue
                runs.scores[name].append(score)
                details = metric.get("details") or {}
                for rubric in details.get("rubric_scores") or []:
                    if rubric.get("score") is not None:
                        runs.rubrics[rubric["rubric_id"]].append(rubric["score"])
    return sorted(cases.values(), key=lambda c: (c.eval_set_id, c.eval_id))


def _fmt(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _spread(values: list[float]) -> str:
    if not values:
        return "—"
    low, high = min(values), max(values)
    return _fmt(low) if low == high else f"{_fmt(low)} a {_fmt(high)}"


def report(cases: list[CaseRuns]) -> str:
    lines = [
        "| Conjunto | Caso | Aprovado | Perfil | Rubricas | Duração (s) |",
        "|---|---|---|---|---|---|",
    ]
    for case in cases:
        crashed = f" ({case.crashed} sem resultado)" if case.crashed else ""
        lines.append(
            f"| {case.eval_set_id} | `{case.eval_id}` "
            f"| {case.passed}/{case.runs}{crashed} "
            f"| {_spread(case.scores['profile_extraction_score'])} "
            f"| {_spread(case.scores['rubric_based_final_response_quality_v1'])} "
            f"| {round(mean(case.seconds)) if case.seconds else '—'} |"
        )

    by_rubric: dict[str, list[float]] = defaultdict(list)
    for case in cases:
        for rubric_id, scores in case.rubrics.items():
            by_rubric[rubric_id].extend(scores)
    if by_rubric:
        lines += [
            "",
            "| Rubrica | Média | Rodadas abaixo de 1 |",
            "|---|---|---|",
        ]
        for rubric_id, scores in sorted(
            by_rubric.items(), key=lambda item: mean(item[1])
        ):
            below = sum(score < 1 for score in scores)
            lines.append(
                f"| `{rubric_id}` | {_fmt(mean(scores))} | {below}/{len(scores)} |"
            )

    total = sum(case.runs for case in cases)
    passed = sum(case.passed for case in cases)
    crashed = sum(case.crashed for case in cases)
    lines += [
        "",
        f"**{passed}/{total} rodadas aprovadas**"
        + (f", {crashed} sem resultado (falha de serviço)" if crashed else ""),
    ]
    return "\n".join(lines)


def results_since(history: Path, start: float) -> list[dict[str, Any]]:
    """The results adk wrote to `history` after `start` (epoch seconds)."""
    results = [load(path) for path in history.glob("*.evalset_result.json")]
    return [result for result in results if result["creation_timestamp"] >= start]


def main(args: list[str]) -> None:
    """Either `--since EPOCH HISTORY_DIR` or a list of result files."""
    if args[:1] == ["--since"]:
        results = results_since(Path(args[2]), float(args[1]))
    else:
        results = [load(Path(path)) for path in args]
    print(report(collect(results)))


if __name__ == "__main__":
    main(sys.argv[1:])
