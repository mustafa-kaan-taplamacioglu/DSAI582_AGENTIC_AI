"""ENG-3: configuration is TOML (D1), so no YAML file may exist in the repository, except the CI
workflows GitHub reads only as YAML (plan/onboarding-platforms.md, D-2)."""

import subprocess
from collections.abc import Iterable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
YAML_SUFFIXES = frozenset({".yaml", ".yml"})
WORKFLOWS = ".github/workflows/"


def repo_files(root: Path) -> list[str]:
    """Tracked files plus untracked files that git does not ignore."""
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.splitlines()


def yaml_paths(paths: Iterable[str]) -> list[str]:
    return sorted(
        p for p in paths if Path(p).suffix.lower() in YAML_SUFFIXES and not p.startswith(WORKFLOWS)
    )


def test_yaml_paths_flags_yaml_and_yml_in_any_case() -> None:
    paths = ["config/engines.yaml", "engines.toml", "data/rules/OLD.YML", "notes.md"]
    assert yaml_paths(paths) == ["config/engines.yaml", "data/rules/OLD.YML"]


def test_only_github_workflows_may_be_yaml() -> None:
    """GitHub reads a CI workflow only as YAML under .github/workflows/
    (plan/onboarding-platforms.md, D-2). It is GitHub's format, not the project's configuration,
    so nothing else may be YAML."""
    paths = [
        ".github/workflows/gate.yml",
        ".github/dependabot.yml",
        "src/.github/workflows/x.yaml",
        "ci/workflows/gate.yml",
    ]
    assert yaml_paths(paths) == [
        ".github/dependabot.yml",
        "ci/workflows/gate.yml",
        "src/.github/workflows/x.yaml",
    ]


def test_repo_has_no_yaml_files() -> None:
    files = repo_files(REPO_ROOT)
    assert "pyproject.toml" in files, "git listed no repo files; the check would pass vacuously"
    assert yaml_paths(files) == []
