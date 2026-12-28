import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    from .coverage_analyzer import extract_line_contexts, run_coverage
    from .risk_calculator import calculate_risk_scores
    from .test_mapper import build_function_test_map, map_affected_to_tests
except ImportError:
    from coverage_analyzer import extract_line_contexts, run_coverage
    from risk_calculator import calculate_risk_scores
    from test_mapper import build_function_test_map, map_affected_to_tests


def context_to_pytest_node_id(context_name: str, repo_path: str | Path) -> str:
    """Convert a coverage.py dynamic context string into a pytest node ID.

    Examples:
        'tests.test_billing.test_calculate_tax|run' -> 'tests/test_billing.py::test_calculate_tax'
        'tests/test_billing.py::test_calculate_tax' -> 'tests/test_billing.py::test_calculate_tax'
    """
    # Strip any trailing phase tag like |setup, |run, |teardown
    cleaned = context_name.split("|", 1)[0].strip()

    # Already a pytest node ID
    if "::" in cleaned:
        return cleaned

    repo = Path(repo_path).resolve()
    parts = cleaned.split(".")

    # Walk from longest prefix to find the matching .py test file on disk
    for i in range(len(parts) - 1, 0, -1):
        candidate = repo.joinpath(*parts[:i]).with_suffix(".py")
        if candidate.exists():
            rel_file = candidate.relative_to(repo).as_posix()
            symbol = "::".join(parts[i:])
            return f"{rel_file}::{symbol}"

    # Fallback: treat everything before the last dot as a module path
    if len(parts) >= 2:
        rel_file = "/".join(parts[:-1]) + ".py"
        return f"{rel_file}::{parts[-1]}"

    return cleaned


def select_tests(
    ranked_tests: list[dict],
    repo_path: str | Path,
    min_risk: float = 0.0,
    max_tests: int | None = None,
) -> list[dict]:
    """Filter, deduplicate, and attach runnable pytest node IDs in risk order."""
    selected: list[dict] = []
    seen_node_ids: set[str] = set()

    for item in ranked_tests:
        if item["risk_score"] < min_risk:
            continue

        node_id = context_to_pytest_node_id(item["test_id"], repo_path)
        if node_id in seen_node_ids:
            continue

        seen_node_ids.add(node_id)
        entry = dict(item)
        entry["node_id"] = node_id
        selected.append(entry)

        if max_tests is not None and len(selected) >= max_tests:
            break

    return selected


def run_selected_tests(
    selected_tests: list[dict],
    repo_path: str | Path,
) -> dict:
    """Execute only the selected pytest node IDs and return timing + result details."""
    repo = Path(repo_path).resolve()
    node_ids = [item["node_id"] for item in selected_tests]

    if not node_ids:
        return {
            "command": [],
            "node_ids": [],
            "returncode": 0,
            "passed": True,
            "duration_seconds": 0.0,
            "stdout": "No tests selected.",
            "stderr": "",
        }

    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo)

    cmd = [sys.executable, "-m", "pytest", "-v", *node_ids]

    start = time.perf_counter()
    result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
    duration = time.perf_counter() - start

    return {
        "command": cmd,
        "node_ids": node_ids,
        "returncode": result.returncode,
        "passed": result.returncode == 0,
        "duration_seconds": round(duration, 4),
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


if __name__ == "__main__":
    target_repo = Path("sample_repo")
    impact_path = Path("mock_impact.json")

    cov_file = run_coverage(target_repo)
    line_map = extract_line_contexts(cov_file, target_repo)
    func_map = build_function_test_map(line_map, target_repo)

    impact_data = json.loads(impact_path.read_text(encoding="utf-8"))
    matched = map_affected_to_tests(impact_data, func_map)
    ranked = calculate_risk_scores(matched)

    selected = select_tests(ranked, target_repo, min_risk=0.0)

    print("\n--- Selected Pytest Targets (Prioritized) ---")
    for rank, item in enumerate(selected, start=1):
        print(f"{rank}. {item['node_id']} (risk={item['risk_score']:.4f})")

    print(f"\nRunning {len(selected)} selected tests...")
    run_result = run_selected_tests(selected, target_repo)

    print("\n--- Execution Summary ---")
    print(f"Passed:   {run_result['passed']}")
    print(f"Duration: {run_result['duration_seconds']:.4f}s")
    print("\n--- Pytest Output ---")
    print(run_result["stdout"])
    if run_result["stderr"]:
        print("STDERR:", run_result["stderr"])