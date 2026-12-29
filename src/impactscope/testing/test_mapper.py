import ast
import json
from pathlib import Path

try:
    from .coverage_analyzer import extract_line_contexts, run_coverage
except ImportError:
    from coverage_analyzer import extract_line_contexts, run_coverage


def get_function_line_ranges(file_path: Path) -> list[tuple[str, int, int]]:
    """Parse a Python file and return [(func_name, start_line, end_line), ...]."""
    source = file_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(file_path))

    ranges: list[tuple[str, int, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_line = node.end_lineno if node.end_lineno is not None else node.lineno
            ranges.append((node.name, node.lineno, end_line))

    return ranges


def find_enclosing_function(
    lineno: int,
    func_ranges: list[tuple[str, int, int]],
) -> str | None:
    """Return the function name whose line span contains lineno (or None)."""
    for name, start, end in func_ranges:
        if start <= lineno <= end:
            return name
    return None


def build_function_test_map(
    line_coverage: dict[str, dict[int, list[str]]],
    repo_path: str | Path,
) -> dict[str, list[str]]:
    """Convert {file: {lineno: [tests]}} into {file::func_name: [sorted_tests]}."""
    repo = Path(repo_path).resolve()
    func_test_map: dict[str, set[str]] = {}

    for rel_file, lines in line_coverage.items():
        abs_file = repo / rel_file
        if not abs_file.exists():
            continue

        func_ranges = get_function_line_ranges(abs_file)

        for lineno, tests in lines.items():
            func_name = find_enclosing_function(lineno, func_ranges)
            if func_name is None:
                # Top-level module code (e.g., imports or constants outside a function)
                continue

            func_id = f"{rel_file}::{func_name}"
            func_test_map.setdefault(func_id, set()).update(tests)

    return {func_id: sorted(tests) for func_id, tests in sorted(func_test_map.items())}


def map_affected_to_tests(
    impact_data: dict,
    func_test_map: dict[str, list[str]],
) -> dict[str, dict]:
    """Match affected functions from impact JSON to tests, preserving impact metadata."""
    modified_lines = {
        item["id"]: item.get("lines_changed", 0)
        for item in impact_data.get("modified_functions", [])
    }

    matched_tests: dict[str, dict] = {}

    for affected in impact_data.get("affected_functions", []):
        func_id = affected["id"]
        distance = affected.get("distance", 0)
        impact_type = affected.get("impact_type", "indirect")
        lines_changed = modified_lines.get(func_id, 0)

        for test_id in func_test_map.get(func_id, []):
            entry = matched_tests.setdefault(
                test_id,
                {
                    "triggered_by": [],
                    "min_distance": distance,
                    "impact_types": [],
                    "max_lines_changed": lines_changed,
                },
            )
            if func_id not in entry["triggered_by"]:
                entry["triggered_by"].append(func_id)
            if distance < entry["min_distance"]:
                entry["min_distance"] = distance
            if impact_type not in entry["impact_types"]:
                entry["impact_types"].append(impact_type)
            if lines_changed > entry["max_lines_changed"]:
                entry["max_lines_changed"] = lines_changed

    return matched_tests


if __name__ == "__main__":
    target_repo = Path("sample_repo")
    impact_path = Path("mock_impact.json")

    print("1) Running coverage analysis...")
    cov_file = run_coverage(target_repo)
    line_map = extract_line_contexts(cov_file, target_repo)

    print("2) Building function-to-test map...")
    func_map = build_function_test_map(line_map, target_repo)

    print("\n--- Function-to-Test Map ---")
    for func_id, tests in func_map.items():
        print(f"  {func_id} -> {tests}")

    print("\n3) Matching against mock_impact.json...")
    impact_data = json.loads(impact_path.read_text(encoding="utf-8"))
    selected = map_affected_to_tests(impact_data, func_map)

    print("\n--- Affected Tests (for Risk Calculator) ---")
    print(json.dumps(selected, indent=2))