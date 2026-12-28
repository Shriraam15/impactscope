import json
from pathlib import Path

try:
    from .coverage_analyzer import extract_line_contexts, run_coverage
    from .test_mapper import build_function_test_map, map_affected_to_tests
except ImportError:
    from coverage_analyzer import extract_line_contexts, run_coverage
    from test_mapper import build_function_test_map, map_affected_to_tests

# Weights must add up to 1.0
DEFAULT_WEIGHTS = {
    "distance": 0.50,
    "churn": 0.30,
    "failure_history": 0.20,
}

MAX_CHURN_LINES = 20


def load_failure_history(history_path: str | Path | None) -> dict[str, float]:
    """Load {test_id: failure_rate (0.0..1.0)} from JSON if provided."""
    if not history_path:
        return {}
    path = Path(history_path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def score_single_test(
    test_meta: dict,
    failure_rate: float = 0.0,
    weights: dict[str, float] | None = None,
) -> tuple[float, dict[str, float]]:
    """Compute a deterministic risk score (0.0..1.0) and its component breakdown."""
    w = weights or DEFAULT_WEIGHTS

    min_distance = max(0, int(test_meta.get("min_distance", 0)))
    max_lines = max(0, int(test_meta.get("max_lines_changed", 0)))
    clamped_failure = min(max(float(failure_rate), 0.0), 1.0)

    proximity = 1.0 / (1.0 + min_distance)
    churn = min(max_lines / MAX_CHURN_LINES, 1.0)

    score = (
        w["distance"] * proximity
        + w["churn"] * churn
        + w["failure_history"] * clamped_failure
    )

    breakdown = {
        "proximity": round(proximity, 4),
        "churn": round(churn, 4),
        "failure_history": round(clamped_failure, 4),
    }
    return round(score, 4), breakdown


def calculate_risk_scores(
    matched_tests: dict[str, dict],
    failure_history: dict[str, float] | None = None,
    weights: dict[str, float] | None = None,
) -> list[dict]:
    """Score all matched tests and return them sorted from highest to lowest risk."""
    history = failure_history or {}
    ranked: list[dict] = []

    for test_id, meta in matched_tests.items():
        score, breakdown = score_single_test(
            meta,
            failure_rate=history.get(test_id, 0.0),
            weights=weights,
        )
        ranked.append(
            {
                "test_id": test_id,
                "risk_score": score,
                "min_distance": meta.get("min_distance", 0),
                "max_lines_changed": meta.get("max_lines_changed", 0),
                "triggered_by": meta.get("triggered_by", []),
                "breakdown": breakdown,
            }
        )

    # Highest risk first; break ties alphabetically by test_id for repeatable output
    ranked.sort(key=lambda item: (-item["risk_score"], item["test_id"]))
    return ranked


if __name__ == "__main__":
    target_repo = Path("sample_repo")
    impact_path = Path("mock_impact.json")

    cov_file = run_coverage(target_repo)
    line_map = extract_line_contexts(cov_file, target_repo)
    func_map = build_function_test_map(line_map, target_repo)

    impact_data = json.loads(impact_path.read_text(encoding="utf-8"))
    matched = map_affected_to_tests(impact_data, func_map)

    ranked_tests = calculate_risk_scores(matched)

    print("\n--- Prioritized Tests (Highest Risk First) ---")
    for rank, item in enumerate(ranked_tests, start=1):
        print(
            f"{rank}. {item['test_id']} | "
            f"risk={item['risk_score']:.4f} | "
            f"dist={item['min_distance']} | "
            f"lines={item['max_lines_changed']} | "
            f"by={item['triggered_by']}"
        )