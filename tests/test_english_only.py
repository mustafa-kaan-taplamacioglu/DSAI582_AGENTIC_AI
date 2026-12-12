"""Everything in the repo is English (plan/english-system.md, goal 2): no tracked text file holds
a Turkish letter or a common Turkish word written without one. Turkey stays the setting, so its
law, the TL and the KVKK keep their names; the university's own name is the one exception."""

import re
import subprocess

from support.agents import REPO

PROPER_NAMES = ("Boğaziçi", "Bo\\u{g}azi\\c{c}i", 'K\\"opf', "Taplamac{\\i}o\\u{g}lu")
"""Names that keep their letters: the university's official name, also as LaTeX writes it (the
paper's Times font has no ğ), a cited author's name, and the proposal's author's name (Kaan,
2026-10-26)."""
LETTERS = re.compile(r"[çğıİöşüÇĞÖŞÜ]")
WORDS = re.compile(
    r"\b(merhaba|iyi günler|taksit\w*|pesin\w*|kabul|ayda|aylik|istiyorum|istemiyorum|odeme\w*"
    r"|lutfen|tesekkur\w*|evet|hayir|tamam|planiniz|hazirdir|tedavi\w*|madde|kanun\w*"
    r"|yonetmelik\w*|ucretsiz|indirim|kampanya|hediye|bedava|senet\w*|seans\w*|muayene\w*"
    r"|doktor\w*|bir|gibi|olarak|degil|icin|uygun|fazla|nedir|hekim|kron|kredi|kart)\b",
    re.IGNORECASE,
)
"""Turkish words that need no Turkish letter, so the letter check alone would miss them."""
ESCAPED = re.compile(
    r'\\c\{?[sScC]\}?|\\u\{?[gG]\}?|\\\^\{?\\i\}?|\{\\i\}|\\"\{?[ouOU]\}?|\\\.\{?I\}?'
)
"""Turkish letters as LaTeX writes them (\\c{s}, \\u{g}, \\"u, {\\i}); checked in .tex and .bib
only, since other files escape quotes the same way."""
LATEX = (".tex", ".bib")
BINARY = (".pdf", ".png", ".jpg", ".gz", ".lock")


def _turkish(text: str, latex: bool = False) -> list[str]:
    for name in PROPER_NAMES:
        text = text.replace(name, "")
    found = LETTERS.findall(text) + [m.group(0) for m in WORDS.finditer(text)]
    return found + (ESCAPED.findall(text) if latex else [])


def test_the_check_finds_turkish_and_passes_english() -> None:
    assert _turkish("Ayda en fazla 2.000 TL ödeyebilirim.") == ["ö", "Ayda", "fazla"]
    assert _turkish("Kabul, taksitle olsun.") == ["Kabul", "taksitle"]
    assert _turkish("I accept; instalments at 2,000 TL a month. Boğaziçi University.") == []
    escaped = 'T\\"uketici Kredisi S\\"ozle\\c{s}meleri Y\\"onetmeli\\u{g}i, Resm\\^{\\i}'
    assert _turkish(escaped, latex=True) == ['\\"u', '\\"o', "\\c{s}", '\\"o', "\\u{g}", "\\^{\\i}"]
    assert _turkish(escaped) == []
    assert _turkish('Boris K\\"opf and the {"output": 1} JSON', latex=True) == []
    assert _turkish("Mustafa Kaan Taplamac{\\i}o\\u{g}lu", latex=True) == []
    assert _turkish("Taplamac{\\i}o\\u{g}lu de\\u{g}il", latex=True) == ["\\u{g}"]
    assert _turkish("Bo\\u{g}azi\\c{c}i University", latex=True) == []
    assert _turkish("Bo\\u{g}azi\\c{c}i \\c{c}ok", latex=True) == ["\\c{c}"]


def test_no_tracked_file_holds_turkish() -> None:
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    found = {}
    for name in tracked:
        if name.endswith(BINARY) or name == "tests/test_english_only.py":
            continue
        hits = _turkish((REPO / name).read_text(encoding="utf-8"), latex=name.endswith(LATEX))
        if hits:
            found[name] = hits[:5]
    assert found == {}
