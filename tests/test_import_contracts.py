"""DAT-5: arm code never imports the ground truth (static AST check).

Agents, graphs, baselines, the LLM layer, tools and the Pi bridge get only task inputs. Only
the simulator (through the runner), oracle, checker and stats may read `medivade.groundtruth`.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
ARM_PACKAGES = ("agents", "graphs", "baselines", "llm", "tools", "pi", "instructions", "improve")
GROUNDTRUTH = "medivade.groundtruth"


def module_name(path: Path, src: Path) -> tuple[str, bool]:
    """Dotted module name of a source file, and whether it is a package `__init__`."""
    parts = path.relative_to(src).with_suffix("").parts
    if parts[-1] == "__init__":
        return ".".join(parts[:-1]), True
    return ".".join(parts), False


def imported_modules(source: str, module: str, is_package: bool) -> set[str]:
    """Every module a source file imports statically or by a constant dynamic import."""
    package = module.split(".") if is_package else module.split(".")[:-1]
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = ".".join(package[: len(package) - (node.level - 1)])
                target = f"{base}.{node.module}" if node.module else base
            else:
                target = node.module or ""
            found.add(target)
            found.update(f"{target}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Call) and node.args:
            func = node.func
            is_dynamic = (isinstance(func, ast.Name) and func.id == "__import__") or (
                isinstance(func, ast.Attribute) and func.attr == "import_module"
            )
            first = node.args[0]
            if is_dynamic and isinstance(first, ast.Constant) and isinstance(first.value, str):
                found.add(first.value)
    return found


def reaches(modules: set[str], target: str) -> bool:
    return any(m == target or m.startswith(target + ".") for m in modules)


def violations(src: Path, packages: tuple[str, ...], forbidden: str) -> list[str]:
    bad: list[str] = []
    for package in packages:
        for path in sorted((src / "medivade" / package).rglob("*.py")):
            module, is_package = module_name(path, src)
            if reaches(imported_modules(path.read_text(), module, is_package), forbidden):
                bad.append(str(path.relative_to(src)))
    return bad


@pytest.mark.parametrize(
    "source",
    [
        "import medivade.groundtruth",
        "from medivade.groundtruth.loader import load",
        "from medivade import groundtruth",
        "from ..groundtruth import load",
        "import importlib\nimportlib.import_module('medivade.groundtruth')",
        "__import__('medivade.groundtruth.loader')",
    ],
)
def test_ground_truth_imports_are_detected(source: str) -> None:
    modules = imported_modules(source, "medivade.agents.intake", is_package=False)
    assert reaches(modules, GROUNDTRUTH)


@pytest.mark.parametrize(
    "source",
    [
        "from medivade.domain import Plan",
        "import medivade.groundtruth_notes",
        "from . import prompts",
    ],
)
def test_other_imports_are_not_flagged(source: str) -> None:
    modules = imported_modules(source, "medivade.agents.intake", is_package=False)
    assert not reaches(modules, GROUNDTRUTH)


def test_relative_import_from_package_init_resolves_to_its_own_package() -> None:
    modules = imported_modules("from .. import groundtruth", "medivade.agents", is_package=True)
    assert reaches(modules, GROUNDTRUTH)


def test_arm_code_never_imports_ground_truth() -> None:
    assert violations(SRC, ARM_PACKAGES, GROUNDTRUTH) == []


@pytest.mark.parametrize(
    "forbidden", ["medivade.runner", "medivade.evaluation", "medivade.study", "medivade.cli"]
)
def test_the_improver_never_imports_what_reaches_the_ground_truth(forbidden: str) -> None:
    """Amendment A8: the contract sees direct imports only, and these modules import the ground
    truth, so the Improver's package may not import them either."""
    assert violations(SRC, ("improve",), forbidden) == []
