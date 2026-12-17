"""Export submission/deck.html to dist/deck.pdf with headless Edge or Chrome.

    python scripts/export_deck.py

Stdlib only; uses the same printer as export_idea.py. Checks the PDF has 10 pages or fewer and
is 50 MB or less (PLAN 10.5). If no browser is found, open submission/deck.html in a browser and
print it to PDF with margins set to none.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_idea import OUT_DIR, ROOT, print_pdf  # noqa: E402

SRC = ROOT / "submission" / "deck.html"
MAX_PAGES = 10
MAX_MB = 50


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    pdf = OUT_DIR / "deck.pdf"
    pdf.unlink(missing_ok=True)
    if not print_pdf(SRC, pdf):
        print("no headless Edge or Chrome found: open submission/deck.html and print to PDF",
              file=sys.stderr)
        return
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
    mb = pdf.stat().st_size / 1e6
    print(f"wrote {pdf} ({pages} pages, {mb:.1f} MB)")
    if pages > MAX_PAGES or mb > MAX_MB:
        print(f"warning: the deck must be {MAX_PAGES} pages and {MAX_MB} MB or less",
              file=sys.stderr)


if __name__ == "__main__":
    main()
