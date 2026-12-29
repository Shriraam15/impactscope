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
    from .test_selector import run_selected_tests, select_tests
except ImportError:
    from coverage_analyzer import extract_line_contexts, run_coverage
    from risk_calculator import calculate_risk_scores
    from test_mapper import build_function_test_map, map_affected_to_tests
    from test_selector import run_selected_tests, select_tests


def discover_all_tests(repo_path: str | Path) -> list[str]:
    """Collect all pytest node IDs in repo_path without executing them."""
    repo = Path(repo_path).resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo)

    cmd = [sys.executable, "-m", "pytest", "--collect-only", "-q"]
    result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)

    tests: list[str] = []
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if "::" in stripped:
            tests.append(stripped)
    return tests


def parse_failed_tests(pytest_stdout: str) -> list[str]:
    """Extract failed pytest node IDs from pytest stdout."""
    failed: list[str] = []
    for line in pytest_stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("FAILED "):
            # Format: "FAILED tests/test_billing.py::test_calculate_tax - AssertionError"
            node_id = stripped.removeprefix("FAILED ").split(" - ", 1)[0].strip()
            failed.append(node_id)
        elif " FAILED" in stripped and "::" in stripped:
            # Handles verbose lines like "tests/test_billing.py::test_calculate_tax FAILED [ 25%]"
            node_id = stripped.split(" FAILED", 1)[0].strip()
            if node_id not in failed:
                failed.append(node_id)
    return sorted(set(failed))


def run_full_suite(repo_path: str | Path) -> dict:
    """Run the complete pytest suite and record duration and failed tests."""
    repo = Path(repo_path).resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo)

    cmd = [sys.executable, "-m", "pytest", "-v"]

    start = time.perf_counter()
    result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
    duration = time.perf_counter() - start

    return {
        "command": cmd,
        "returncode": result.returncode,
        "passed": result.returncode == 0,
        "duration_seconds": round(duration, 4),
        "failed_tests": parse_failed_tests(result.stdout),
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def compute_benchmark_metrics(
    total_tests: int,
    selected_tests: list[dict],
    selected_result: dict,
    full_result: dict,
) -> dict:
    """Compare targeted vs. full execution and return evaluation metrics."""
    selected_count = len(selected_tests)
    skipped_count = max(0, total_tests - selected_count)

    test_reduction_pct = (
        round((skipped_count / total_tests) * 100, 2) if total_tests > 0 else 0.0
    )

    full_time = full_result["duration_seconds"]
    selected_time = selected_result["duration_seconds"]
    time_saved_sec = round(full_time - selected_time, 4)
    time_saved_pct = (
        round((time_saved_sec / full_time) * 100, 2) if full_time > 0 else 0.0
    )

    failed_selected = set(parse_failed_tests(selected_result["stdout"]))
    failed_full = set(full_result["failed_tests"])
    missed_failures = sorted(failed_full - failed_selected)

    if failed_full:
        caught_count = len(failed_full & failed_selected)
        fault_detection_rate_pct = round((caught_count / len(failed_full)) * 100, 2)
    else:
        fault_detection_rate_pct = None  # No failures in full run to detect

    return {
        "total_tests": total_tests,
        "selected_tests_count": selected_count,
        "skipped_tests_count": skipped_count,
        "test_reduction_pct": test_reduction_pct,
        "full_duration_seconds": full_time,
        "selected_duration_seconds": selected_time,
        "time_saved_seconds": time_saved_sec,
        "time_saved_pct": time_saved_pct,
        "failed_in_full_suite": sorted(failed_full),
        "failed_in_selected_suite": sorted(failed_selected),
        "missed_failures": missed_failures,
        "fault_detection_rate_pct": fault_detection_rate_pct,
    }


def run_benchmark(
    repo_path: str | Path,
    impact_data: dict,
    min_risk: float = 0.0,
    output_json: str | Path | None = None,
) -> dict:
    """Run the full Member 2 pipeline and benchmark targeted vs. full execution."""
    cov_file = run_coverage(repo_path)
    line_map = extract_line_contexts(cov_file, repo_path)
    func_map = build_function_test_map(line_map, repo_path)

    matched = map_affected_to_tests(impact_data, func_map)
    ranked = calculate_risk_scores(matched)
    selected = select_tests(ranked, repo_path, min_risk=min_risk)

    all_tests = discover_all_tests(repo_path)
    selected_result = run_selected_tests(selected, repo_path)
    full_result = run_full_suite(repo_path)

    metrics = compute_benchmark_metrics(
        total_tests=len(all_tests),
        selected_tests=selected,
        selected_result=selected_result,
        full_result=full_result,
    )

    report = {
        "commit_from": impact_data.get("commit_from"),
        "commit_to": impact_data.get("commit_to"),
        "selected_tests": [
            {"node_id": t["node_id"], "risk_score": t["risk_score"]}
            for t in selected
        ],
        "metrics": metrics,
    }

    if output_json:
        Path(output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


if __name__ == "__main__":
    target_repo = Path("sample_repo")
    impact_path = Path("mock_impact.json")
    report_path = Path("benchmark_report.json")

    impact_data = json.loads(impact_path.read_text(encoding="utf-8"))
    report = run_benchmark(target_repo, impact_data, output_json=report_path)
    m = report["metrics"]

    print("\n--- ImpactScope Benchmark Report ---")
    print(f"Total tests:       {m['total_tests']}")
    print(f"Selected tests:    {m['selected_tests_count']}")
    print(f"Skipped tests:     {m['skipped_tests_count']}")
    print(f"Test reduction:    {m['test_reduction_pct']}%")
    print(f"Full duration:     {m['full_duration_seconds']:.4f}s")
    print(f"Selected duration: {m['selected_duration_seconds']:.4f}s")
    print(f"Time saved:        {m['time_saved_seconds']:.4f}s ({m['time_saved_pct']}%)")
    print(f"Failed (full):     {m['failed_in_full_suite']}")
    print(f"Failed (selected): {m['failed_in_selected_suite']}")
    print(f"Missed failures:   {m['missed_failures']}")
    print(f"Fault detection:   {m['fault_detection_rate_pct']}")
    print(f"\nSaved full JSON report to: {report_path}")