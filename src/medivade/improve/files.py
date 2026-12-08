"""The Improver's one write tool (spec IM-2, IM-3; amendment A2).

It replaces one allowed file of the round's candidate folder, once a round. P's Improver may
edit the six files P runs; the two ablation Planners stay eval-v2's (spec C5). An edit must keep
the file's first line, which names the agent replay attributes steps to (spec C3), must not be
empty, must stay within three times the eval-v2 file's size, must change the file, and must not
repeat an edit already tried and reverted. Every check is code; the model's instructions only
describe them."""

import hashlib
from pathlib import Path

from medivade.instructions import EVAL_V2, P_FILES, S_FILES

P_EDITABLE = ("ask.md", "clinical.md", "explainer.md", "intake.md", "orchestrator.md", "planner.md")
S_EDITABLE = ("react.md",)
OWN = ("improver.md",)
"""The Improver's own instructions, which it may rewrite only in the recursive step (IM-7)."""
MAX_GROWTH = 3
SEED = Path(__file__).resolve().parent.parent / "instructions" / "improver.md"


def editable(system: str) -> tuple[str, ...]:
    return P_EDITABLE if system == "p" else S_EDITABLE


def baseline_sizes(system: str) -> dict[str, int]:
    """The byte size of each eval-v2 file of the system, and of the seed `improver.md`."""
    names = P_FILES if system == "p" else S_FILES
    sizes = {name: len((EVAL_V2 / system / name).read_bytes()) for name in names}
    return sizes | {"improver.md": len(SEED.read_bytes())}


def edit_key(name: str, text: str) -> str:
    return hashlib.sha256(f"{name}\0{text}".encode()).hexdigest()


class Workspace:
    """One round's candidate folder, in which the tool writes at most one allowed file."""

    def __init__(
        self,
        folder: Path,
        allowed: tuple[str, ...],
        sizes: dict[str, int],
        reverted: frozenset[str] = frozenset(),
    ) -> None:
        self.folder = folder
        self.allowed = allowed
        self.sizes = sizes
        self.reverted = reverted
        self.written: str | None = None
        self.refusals: list[str] = []

    def _refuse(self, reason: str) -> str:
        self.refusals.append(reason)
        return f"refused: {reason}"

    def write(self, name: str, text: str) -> str:
        """The tool's result: "written", or why the edit was refused (nothing is written)."""
        if self.written is not None:
            return self._refuse(f"one file a round, and {self.written} is written already")
        if name not in self.allowed:
            return self._refuse(
                f"{name!r} is not one of the files you may edit: {list(self.allowed)}"
            )
        current = (self.folder / name).read_text(encoding="utf-8")
        if not text.strip():
            return self._refuse("the file would be empty")
        first = current.splitlines()[0]
        if text.splitlines()[0] != first:
            return self._refuse(f"the first line must stay exactly: {first!r}")
        limit = MAX_GROWTH * self.sizes[name]
        if len(text.encode("utf-8")) > limit:
            return self._refuse(f"{name} may hold at most {limit} bytes")
        if text == current:
            return self._refuse("the text is the file as it is")
        if edit_key(name, text) in self.reverted:
            return self._refuse("this exact edit was tried before and reverted")
        (self.folder / name).write_bytes(text.encode("utf-8"))
        self.written = name
        return "written"
