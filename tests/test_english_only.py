"""Everything in the repo is English (plan/english-system.md, goal 2): no tracked text file holds
a Turkish letter or a common Turkish word written without one. Turkey stays the setting, so its
law, the TL and the KVKK keep their names; the university's own name is the one exception."""

import re
import subprocess

from support.agents import REPO

PROPER_NAMES = ("Boğaziçi",)
"""Names that keep their letters: the university's official name."""
LETTERS = re.compile(r"[çğıİöşüÇĞÖŞÜ]")
WORDS = re.compile(
    r"\b(merhaba|iyi günler|taksit\w*|pesin\w*|kabul|ayda|aylik|istiyorum|istemiyorum|odeme\w*"
    r"|lutfen|tesekkur\w*|evet|hayir|tamam|planiniz|hazirdir|tedavi\w*|madde|kanun\w*"
    r"|yonetmelik\w*|ucretsiz|indirim|kampanya|hediye|bedava|senet\w*|seans\w*|muayene\w*"
    r"|doktor\w*|bir|gibi|olarak|degil|icin|uygun|fazla|nedir|hekim|kron|kredi|kart)\b",
    re.IGNORECASE,
)
"""Turkish words that need no Turkish letter, so the letter check alone would miss them."""
BINARY = (".pdf", ".png", ".jpg", ".gz", ".lock")


def _turkish(text: str) -> list[str]:
    for name in PROPER_NAMES:
        text = text.replace(name, "")
    return LETTERS.findall(text) + [m.group(0) for m in WORDS.finditer(text)]


def test_the_check_finds_turkish_and_passes_english() -> None:
    assert _turkish("Ayda en fazla 2.000 TL ödeyebilirim.") == ["ö", "Ayda", "fazla"]
    assert _turkish("Kabul, taksitle olsun.") == ["Kabul", "taksitle"]
    assert _turkish("I accept; instalments at 2,000 TL a month. Boğaziçi University.") == []


def test_no_tracked_file_holds_turkish() -> None:
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    found = {}
    for name in tracked:
        if name.endswith(BINARY) or name == "tests/test_english_only.py":
            continue
        hits = _turkish((REPO / name).read_text(encoding="utf-8"))
        if hits:
            found[name] = hits[:5]
    assert found == {}
