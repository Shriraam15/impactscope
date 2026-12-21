
import re
from pathlib import Path

from git import Repo


HUNK_PATTERN = re.compile(
    r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@"
)


def extract_line_ranges(patch):
    """Extract changed line ranges from a Git diff."""

    old_ranges = []
    new_ranges = []

    added_lines = 0
    deleted_lines = 0

    if not patch:
        return old_ranges, new_ranges, added_lines, deleted_lines

    for match in HUNK_PATTERN.finditer(patch):
        old_start = int(match.group(1))
        old_count = int(match.group(2) or 1)

        new_start = int(match.group(3))
        new_count = int(match.group(4) or 1)

        if old_count:
            old_ranges.append({
                "start": old_start,
                "end": old_start + old_count - 1
            })

        if new_count:
            new_ranges.append({
                "start": new_start,
                "end": new_start + new_count - 1
            })

        added_lines += new_count
        deleted_lines += old_count

    return old_ranges, new_ranges, added_lines, deleted_lines


def analyze_changes(repo_path, base_commit, target_commit):
    """Analyze Python file changes between two Git commits."""

    repo_path = Path(repo_path)

    if not repo_path.exists():
        raise FileNotFoundError(repo_path)

    repo = Repo(repo_path)

    base = repo.commit(base_commit)
    target = repo.commit(target_commit)

    if base == target:
        return {
            "base_commit": base.hexsha,
            "target_commit": target.hexsha,
            "changed_files": []
        }

    diffs = base.diff(target, create_patch=True)

    changed_files = []

    for diff in diffs:

        old_path = diff.a_path
        new_path = diff.b_path

        file_path = new_path or old_path

        if not file_path or not file_path.endswith(".py"):
            continue

        patch = repo.git.diff(
            base.hexsha,
            target.hexsha,
            "--unified=0",
            "--no-ext-diff",
            "--",
            file_path
        )

        (
            old_ranges,
            new_ranges,
            added_lines,
            deleted_lines
        ) = extract_line_ranges(patch)

        if diff.new_file:
            change_type = "added"
        elif diff.deleted_file:
            change_type = "deleted"
        elif diff.renamed_file:
            change_type = "renamed"
        else:
            change_type = "modified"

        changed_files.append({
            "file_path": file_path,
            "change_type": change_type,
            "old_path": old_path,
            "old_line_ranges": old_ranges,
            "new_line_ranges": new_ranges,
            "added_lines": added_lines,
            "deleted_lines": deleted_lines
        })

    return {
        "base_commit": base.hexsha,
        "target_commit": target.hexsha,
        "changed_files": changed_files
    }
