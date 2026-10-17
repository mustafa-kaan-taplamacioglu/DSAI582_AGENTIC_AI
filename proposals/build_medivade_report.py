#!/usr/bin/env python3
"""Render proposals/medivade_report.html into medivade_fizibilite_raporu.pdf via headless Chrome.

The build fails, and leaves any existing PDF untouched, when the PDF does not have 3 or 4
pages, when a font is not embedded, or when the extracted text lacks the Turkish check
strings (the sign of a wrong charset or a font without Turkish glyphs).
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Final

# Importing build_pdf must not leave a proposals/__pycache__ behind.
sys.dont_write_bytecode = True

from build_pdf import CHROME, REPO_ROOT, BuildError, run

MIN_PAGES: Final = 3
MAX_PAGES: Final = 4
TURKISH_CHECKS: Final = ("Türkiye", "ş", "ğ", "ı", "İ")


def check_pdf(pdf_path: Path) -> int:
    info = run(["pdfinfo", str(pdf_path)])
    match = re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE)
    if match is None:
        raise BuildError("pdfinfo did not report a page count")
    pages = int(match.group(1))
    if not MIN_PAGES <= pages <= MAX_PAGES:
        raise BuildError(f"report has {pages} pages; it must have {MIN_PAGES}–{MAX_PAGES}")
    # pdffonts rows end with: emb sub uni object-number generation
    rows = run(["pdffonts", str(pdf_path)]).splitlines()[2:]
    not_embedded = [row.split()[0] for row in rows if row.split()[-5] != "yes"]
    if not_embedded:
        raise BuildError(f"fonts not embedded: {', '.join(not_embedded)}")
    text = run(["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"])
    missing = [check for check in TURKISH_CHECKS if check not in text]
    if missing:
        raise BuildError(f"extracted text lacks {missing}; check the HTML charset and font")
    return pages


def build(html_path: Path, out_path: Path) -> None:
    if not CHROME.exists():
        raise BuildError(f"Google Chrome not found at {CHROME}")
    if not html_path.is_file():
        raise BuildError(f"report source not found: {html_path}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_pdf = Path(tmp) / "report.pdf"
        run([
            str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}", html_path.resolve().as_uri(),
        ])
        pages = check_pdf(tmp_pdf)
        shutil.copyfile(tmp_pdf, out_path)
    print(f"OK: {out_path} — {pages} pages, fonts embedded, Turkish text intact.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=REPO_ROOT / "proposals" / "medivade_report.html")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "medivade_fizibilite_raporu.pdf")
    args = parser.parse_args()
    try:
        build(args.html, args.out)
    except BuildError as error:
        print(f"BUILD FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
