
from git import Repo

from impactscope.impact.git_analyzer import analyze_changes


def create_repo(path):
    repo = Repo.init(path)

    with repo.config_writer() as config:
        config.set_value("user", "name", "Test User")
        config.set_value("user", "email", "test@example.com")

    return repo


def test_detect_modified_python_file(tmp_path):
    repo = create_repo(tmp_path)

    file_path = tmp_path / "calculator.py"

    file_path.write_text(
        "def calculate():\n"
        "    return 10\n"
    )

    repo.index.add(["calculator.py"])
    base = repo.index.commit("Initial version")

    file_path.write_text(
        "def calculate():\n"
        "    return 20\n"
    )

    repo.index.add(["calculator.py"])
    target = repo.index.commit("Update calculation")

    result = analyze_changes(tmp_path, base.hexsha, target.hexsha)

    assert len(result["changed_files"]) == 1

    changed = result["changed_files"][0]

    assert changed["file_path"] == "calculator.py"
    assert changed["change_type"] == "modified"
    assert changed["added_lines"] == 1
    assert changed["deleted_lines"] == 1


def test_detect_added_python_file(tmp_path):
    repo = create_repo(tmp_path)

    initial = tmp_path / "app.py"
    initial.write_text("def start():\n    pass\n")

    repo.index.add(["app.py"])
    base = repo.index.commit("Initial commit")

    new_file = tmp_path / "calculator.py"
    new_file.write_text(
        "def add():\n"
        "    return 10\n"
    )

    repo.index.add(["calculator.py"])
    target = repo.index.commit("Add calculator")

    result = analyze_changes(tmp_path, base.hexsha, target.hexsha)

    assert len(result["changed_files"]) == 1

    changed = result["changed_files"][0]

    assert changed["file_path"] == "calculator.py"
    assert changed["change_type"] == "added"
    assert changed["added_lines"] == 2


def test_detect_deleted_python_file(tmp_path):
    repo = create_repo(tmp_path)

    file_path = tmp_path / "old_module.py"
    file_path.write_text(
        "def old_function():\n"
        "    return 10\n"
    )

    repo.index.add(["old_module.py"])
    base = repo.index.commit("Initial commit")

    file_path.unlink()

    repo.index.remove(["old_module.py"])
    target = repo.index.commit("Delete old module")

    result = analyze_changes(tmp_path, base.hexsha, target.hexsha)

    assert len(result["changed_files"]) == 1

    changed = result["changed_files"][0]

    assert changed["file_path"] == "old_module.py"
    assert changed["change_type"] == "deleted"
    assert changed["deleted_lines"] == 2


def test_identical_commits_return_no_changes(tmp_path):
    repo = create_repo(tmp_path)

    file_path = tmp_path / "app.py"
    file_path.write_text("def start():\n    pass\n")

    repo.index.add(["app.py"])
    commit = repo.index.commit("Initial commit")

    result = analyze_changes(
        tmp_path,
        commit.hexsha,
        commit.hexsha
    )

    assert result["changed_files"] == []
