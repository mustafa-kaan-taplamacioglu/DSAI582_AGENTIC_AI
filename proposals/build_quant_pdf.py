#!/usr/bin/env python3
"""Render a proposals deck (default proposals/ideas_quant.json) into a PDF: A4, two ideas per page, via headless Chrome.

A deck file is a JSON object: "heading" and "legend" (the running header on every page) and
"ideas" (the list of ideas). The build fails, and leaves any existing PDF untouched, when the
heading, the legend or an idea field is missing or empty, when an idea's content does not fit
its half page, when the PDF does not have exactly one page per two ideas, or when an idea's
number lands on the wrong page.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parent.parent
CHROME: Final = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
IDEA_COUNT: Final = 20
IDEAS_PER_PAGE: Final = 2
PAGE_COUNT: Final = IDEA_COUNT // IDEAS_PER_PAGE
# Content must end this many CSS px above the box bottom, to absorb screen-vs-print layout drift.
SLACK_PX: Final = 4

FIELDS: Final[tuple[tuple[str, str], ...]] = (
    ("problem", "Problem formulation"),
    ("planning", "Reasoning / planning"),
    ("tools", "Tool integration"),
    ("feedback", "Execution & feedback loop"),
    ("evaluation", "Evaluation"),
    ("baselines", "Baselines & ablations"),
    ("paper", "Paper: method & results"),
    ("plan", "Plan (project weeks)"),
    ("risks", "Risks & mitigation"),
)

CSS: Final = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1a1a1a;
       font-size: 9.2pt; line-height: 1.24; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
.page { width: 210mm; height: 297mm; padding: 7mm 12mm; display: flex; flex-direction: column;
        gap: 2.5mm; overflow: hidden; break-after: page; }
.page:last-child { break-after: auto; }
.runhead { flex: 0 0 9.5mm; height: 9.5mm; overflow: hidden; font-size: 6.8pt; line-height: 1.25; color: #555;
           border-bottom: 0.4pt solid #bbb; display: grid; grid-template-columns: 1fr auto; column-gap: 4mm; }
.runhead .course { font-weight: 700; color: #1f3a5f; }
.runhead .legend { grid-column: 1 / -1; }
.runhead .pageno { white-space: nowrap; }
.idea { flex: 0 0 134.25mm; height: 134.25mm; overflow: hidden; border: 0.5pt solid #c9ced6; border-radius: 1.5mm; }
.idea-inner { padding: 2.2mm 3mm; }
.head { display: flex; align-items: baseline; gap: 2mm; }
.num { font-weight: 700; font-size: 8.4pt; color: #fff; background: #1f3a5f; border-radius: 1mm;
       padding: 0.3mm 1.5mm; white-space: nowrap; }
.title { font-weight: 700; font-size: 10.6pt; color: #1f3a5f; }
.star { color: #c8102e; }
.tags { display: flex; flex-wrap: wrap; gap: 1mm; margin: 1mm 0 1.2mm 0; }
.tag { font-size: 7pt; background: #eef2f7; color: #33475b; border-radius: 0.8mm; padding: 0.2mm 1.2mm; }
.row { display: grid; grid-template-columns: 24mm 1fr; column-gap: 2.5mm; padding: 0.5mm 0;
       border-top: 0.3pt solid #e3e7ec; }
.label { font-weight: 700; font-size: 7.6pt; color: #1f3a5f; padding-top: 0.3mm; }
"""

# Runs in --dump-dom mode: records "number:content_px:box_px" for every idea box on <body>,
# and whether any running header is taller than its band.
MEASURE_JS: Final = """
const fit = [];
for (const box of document.querySelectorAll('.idea')) {
  const inner = box.querySelector('.idea-inner');
  fit.push(box.dataset.num + ':' + inner.offsetHeight + ':' + box.clientHeight);
}
document.body.setAttribute('data-fit', fit.join(';'));
const headOverflow = [...document.querySelectorAll('.runhead')].some(h => h.scrollHeight > h.clientHeight);
document.body.setAttribute('data-head-overflow', headOverflow ? 'yes' : 'no');
"""


class BuildError(Exception):
    """A check failed; the message says which idea and why."""


@dataclass(frozen=True)
class Idea:
    number: int
    title: str
    star: bool
    tags: tuple[str, ...]
    fields: dict[str, str]


@dataclass(frozen=True)
class Deck:
    heading: str
    legend: str
    ideas: list[Idea]


def parse_deck(raw: object) -> Deck:
    if not isinstance(raw, dict):
        raise BuildError("deck file must contain a JSON object with 'heading', 'legend' and 'ideas'")
    heading = raw.get("heading")
    legend = raw.get("legend")
    if isinstance(heading, str) and heading.strip() and isinstance(legend, str) and legend.strip():
        return Deck(heading, legend, parse_ideas(raw.get("ideas")))
    missing = [
        f"missing or empty '{key}'"
        for key, value in (("heading", heading), ("legend", legend))
        if not isinstance(value, str) or not value.strip()
    ]
    raise BuildError("invalid deck file:\n  " + "\n  ".join(missing))


def parse_ideas(raw: object) -> list[Idea]:
    if not isinstance(raw, list):
        raise BuildError("'ideas' must be a JSON list")
    errors: list[str] = []
    if len(raw) != IDEA_COUNT:
        errors.append(f"expected {IDEA_COUNT} ideas, found {len(raw)}")
    ideas: list[Idea] = []
    for number, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"idea {number}: not a JSON object")
            continue
        title = item.get("title")
        star = item.get("star")
        tags = item.get("tags")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"idea {number}: missing or empty 'title'")
        if not isinstance(star, bool):
            errors.append(f"idea {number}: 'star' must be true or false")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
            errors.append(f"idea {number}: 'tags' must be a non-empty list of non-empty strings")
        fields: dict[str, str] = {}
        for key, _label in FIELDS:
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"idea {number}: missing or empty '{key}'")
            else:
                fields[key] = value
        if isinstance(title, str) and isinstance(star, bool) and isinstance(tags, list):
            ideas.append(Idea(number, title, star, tuple(str(t) for t in tags), fields))
    if errors:
        raise BuildError("invalid ideas file:\n  " + "\n  ".join(errors))
    return ideas


def render_idea(idea: Idea) -> str:
    star = ' <span class="star">★</span>' if idea.star else ""
    tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in idea.tags)
    rows = "".join(
        f'<div class="row"><div class="label">{html.escape(label)}</div>'
        f'<div class="text">{html.escape(idea.fields[key])}</div></div>'
        for key, label in FIELDS
    )
    return (
        f'<section class="idea" data-num="{idea.number}"><div class="idea-inner">'
        f'<div class="head"><span class="num">Idea {idea.number:02d}</span>'
        f'<span class="title">{html.escape(idea.title)}{star}</span></div>'
        f'<div class="tags">{tags}</div>{rows}</div></section>'
    )


def render_html(deck: Deck) -> str:
    pages: list[str] = []
    for page_index in range(PAGE_COUNT):
        pair = deck.ideas[page_index * IDEAS_PER_PAGE : (page_index + 1) * IDEAS_PER_PAGE]
        head = (
            f'<header class="runhead"><span class="course">{html.escape(deck.heading)}</span>'
            f'<span class="pageno">Page {page_index + 1}/{PAGE_COUNT}</span>'
            f'<span class="legend">{html.escape(deck.legend)}</span></header>'
        )
        pages.append(f'<div class="page">{head}{"".join(render_idea(i) for i in pair)}</div>')
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{html.escape(deck.heading)}</title><style>{CSS}</style></head>"
        f'<body>{"".join(pages)}<script>{MEASURE_JS}</script></body></html>'
    )


def run(command: list[str]) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired as error:
        raise BuildError(f"command timed out after {error.timeout:.0f}s: {' '.join(command)}") from error
    if result.returncode != 0:
        raise BuildError(f"command failed ({result.returncode}): {' '.join(command)}\n{result.stderr.strip()}")
    return result.stdout


def check_fit(html_path: Path) -> list[tuple[int, int, int]]:
    dom = run([str(CHROME), "--headless=new", "--disable-gpu", "--dump-dom", html_path.as_uri()])
    match = re.search(r'data-fit="([^"]*)"', dom)
    head = re.search(r'data-head-overflow="(yes|no)"', dom)
    if match is None or not match.group(1) or head is None:
        raise BuildError("Chrome did not return layout measurements (data-fit / data-head-overflow missing)")
    if head.group(1) == "yes":
        raise BuildError("running header is taller than its band; shorten the deck's heading or legend")
    measurements: list[tuple[int, int, int]] = []
    for entry in match.group(1).split(";"):
        number, content, box = (int(part) for part in entry.split(":"))
        measurements.append((number, content, box))
    overflowing = [
        f"idea {n}: content {c}px > available {b - SLACK_PX}px (box {b}px)"
        for n, c, b in measurements
        if c > b - SLACK_PX
    ]
    if overflowing:
        raise BuildError("content does not fit its half page:\n  " + "\n  ".join(overflowing))
    return measurements


def check_pdf(pdf_path: Path) -> None:
    info = run(["pdfinfo", str(pdf_path)])
    pages_match = re.search(r"^Pages:\s+(\d+)$", info, re.MULTILINE)
    if pages_match is None:
        raise BuildError("pdfinfo did not report a page count")
    pages = int(pages_match.group(1))
    if pages != PAGE_COUNT:
        raise BuildError(f"PDF has {pages} pages, expected {PAGE_COUNT}")
    misplaced: list[str] = []
    for page in range(1, PAGE_COUNT + 1):
        text = run(["pdftotext", "-f", str(page), "-l", str(page), str(pdf_path), "-"])
        found = sorted({int(n) for n in re.findall(r"\bIdea (\d{2})\b", text)})
        expected = [IDEAS_PER_PAGE * page - 1, IDEAS_PER_PAGE * page]
        if found != expected:
            misplaced.append(f"page {page}: found ideas {found}, expected {expected}")
    if misplaced:
        raise BuildError("ideas on the wrong page:\n  " + "\n  ".join(misplaced))


def build(ideas_path: Path, out_path: Path) -> None:
    if not CHROME.exists():
        raise BuildError(f"Google Chrome not found at {CHROME}")
    deck = parse_deck(json.loads(ideas_path.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "proposals.html"
        html_path.write_text(render_html(deck), encoding="utf-8")
        measurements = check_fit(html_path)
        tmp_pdf = Path(tmp) / "proposals.pdf"
        run([
            str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}", html_path.as_uri(),
        ])
        check_pdf(tmp_pdf)
        shutil.copyfile(tmp_pdf, out_path)
    print(f"OK: {out_path} — {PAGE_COUNT} pages, {IDEA_COUNT} ideas, all fit.")
    for number, content, box in measurements:
        print(f"  idea {number:02d}: {content}/{box}px used ({100 * content / box:.0f}%)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ideas", type=Path, default=REPO_ROOT / "proposals" / "ideas_quant.json")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "quant_project_ideas.pdf")
    args = parser.parse_args()
    try:
        build(args.ideas, args.out)
    except BuildError as error:
        print(f"BUILD FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
