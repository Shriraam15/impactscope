import os
import subprocess
import sys
from pathlib import Path

from coverage import CoverageData


def run_coverage(repo_path: str | Path) -> Path:
    """Run pytest under coverage.py inside repo_path and return the .coverage path."""
    repo = Path(repo_path).resolve()
    coverage_file = repo / ".coverage"

    # Remove old data so stale test runs don't pollute the new map
    if coverage_file.exists():
        coverage_file.unlink()

    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo)

    cmd = [sys.executable, "-m", "coverage", "run", "-m", "pytest", "-q"]
    result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)

    if result.returncode != 0:
        print("Warning: some tests failed during coverage run:")
        print(result.stdout)
        print(result.stderr)

    return coverage_file


def extract_line_contexts(
    coverage_file: str | Path,
    repo_path: str | Path,
) -> dict[str, dict[int, list[str]]]:
    """Read a .coverage SQLite file and return {relative_file: {lineno: [tests]}}."""
    repo = Path(repo_path).resolve()
    data = CoverageData(basename=str(coverage_file))
    data.read()

    coverage_map: dict[str, dict[int, list[str]]] = {}

    for abs_file in sorted(data.measured_files()):
        file_path = Path(abs_file).resolve()
        try:
            # Always normalize to forward slashes to match our JSON contract
            rel_file = file_path.relative_to(repo).as_posix()
        except ValueError:
            continue

        raw_contexts = data.contexts_by_lineno(abs_file)
        cleaned: dict[int, list[str]] = {}

        for lineno, contexts in sorted(raw_contexts.items()):
            # Filter out empty "" import/collection contexts
            tests = sorted(ctx for ctx in contexts if ctx)
            if tests:
                cleaned[lineno] = tests

        if cleaned:
            coverage_map[rel_file] = cleaned

    return coverage_map


if __name__ == "__main__":
    target_repo = Path("sample_repo")
    print(f"Running coverage on: {target_repo.resolve()} ...")
    cov_file = run_coverage(target_repo)

    line_map = extract_line_contexts(cov_file, target_repo)

    print("\n--- Line-to-Test Coverage Map ---")
    for file_name, lines in line_map.items():
        print(f"\n{file_name}:")
        for lineno, tests in lines.items():
            print(f"  line {lineno}: {tests}")