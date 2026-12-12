"""Export submission/idea.md to dist/idea.html and dist/idea.pdf.

    python scripts/export_idea.py

Stdlib only. Converts the small Markdown subset idea.md uses (headings, paragraphs, lists,
blockquotes, bold, code, links), then prints to PDF with headless Edge or Chrome
(--print-to-pdf). If no browser is found, the HTML is still written: open it and print to PDF.
Check the PDF is 2 pages or fewer (PLAN 10.1).
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "submission" / "idea.md"
OUT_DIR = ROOT / "dist"
FONTS = ROOT / "web" / "vendor" / "fonts"
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "msedge",
]

CSS = """
@font-face { font-family: "Atkinson"; src: url("{fonts}/atkinson-hyperlegible-400.woff2"); }
@font-face { font-family: "Atkinson"; font-weight: 700;
             src: url("{fonts}/atkinson-hyperlegible-700.woff2"); }
@page { size: A4; margin: 14mm 15mm; }
body { font-family: "Atkinson", system-ui, sans-serif; font-size: 10pt; line-height: 1.35;
       color: #14161A; }
h1 { font-size: 16pt; margin: 0 0 2pt; border-bottom: 3pt solid #F2A900; padding-bottom: 3pt; }
h2 { font-size: 11.5pt; margin: 8pt 0 2pt; }
p, ul, ol, blockquote { margin: 0 0 4pt; }
ul, ol { padding-left: 16pt; }
li { margin: 0 0 1pt; }
blockquote { border-left: 3pt solid #F2A900; padding-left: 6pt; color: #444; font-size: 9pt; }
code { font-family: Consolas, monospace; font-size: 9pt; }
a { color: #14161A; }
"""


def inline(text: str) -> str:
    """Escape text and apply bold, code and link markup."""
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', out)


def to_html(md: str) -> str:
    """Convert the Markdown subset used by idea.md to an HTML body."""
    body: list[str] = []
    para: list[str] = []
    lists: list[str] = []  # stack of open list tags

    def flush_para() -> None:
        if para:
            body.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close_lists(depth: int = 0) -> None:
        while len(lists) > depth:
            body.append(f"</li></{lists.pop()}>")

    for raw in md.splitlines():
        line = raw.rstrip()
        item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if not line.strip():
            flush_para()
            continue
        if line.startswith("#"):
            flush_para()
            close_lists()
            level = len(line) - len(line.lstrip("#"))
            body.append(f"<h{level}>{inline(line[level:].strip())}</h{level}>")
        elif line.startswith(">"):
            flush_para()
            close_lists()
            body.append(f"<blockquote>{inline(line.lstrip('> '))}</blockquote>")
        elif item:
            flush_para()
            depth = len(item.group(1)) // 2 + 1
            tag = "ol" if item.group(2)[0].isdigit() else "ul"
            if depth == len(lists) and lists[-1] != tag:
                close_lists(depth - 1)  # list type changed: end it and start a new one
            if depth > len(lists):
                body.append(f"<{tag}><li>")
                lists.append(tag)
            else:
                close_lists(depth)
                body.append("</li><li>")
            body.append(inline(item.group(3)))
        elif lists and raw.startswith(" "):
            body.append(" " + inline(line.strip()))
        else:
            close_lists()
            para.append(line.strip())
    flush_para()
    close_lists()
    # Merge consecutive blockquote lines into one block.
    return "\n".join(body).replace("</blockquote>\n<blockquote>", " ")


def page(md: str) -> str:
    """A full HTML document for printing."""
    title = next((ln.lstrip("# ") for ln in md.splitlines() if ln.startswith("# ")), "BumpAhead")
    css = CSS.replace("{fonts}", FONTS.as_uri())
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f"<title>{html.escape(title)}</title><style>{css}</style></head>"
            f"<body>\n{to_html(md)}\n</body></html>\n")


def print_pdf(src: Path, pdf: Path) -> bool:
    """Print an HTML file to PDF with a headless Chromium browser. False if none is found."""
    exe = next((b for b in BROWSERS if Path(b).exists() or shutil.which(b)), None)
    if exe is None:
        return False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        cmd = [exe, "--headless=new", "--disable-gpu", "--no-first-run",
               f"--user-data-dir={profile}", "--no-pdf-header-footer",
               f"--print-to-pdf={pdf}", src.as_uri()]
        subprocess.run(cmd, timeout=120, capture_output=True, check=False)
    return pdf.exists()


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    out_html = OUT_DIR / "idea.html"
    out_pdf = OUT_DIR / "idea.pdf"
    out_html.write_text(page(SRC.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"wrote {out_html}")
    out_pdf.unlink(missing_ok=True)
    if print_pdf(out_html, out_pdf):
        pages = len(re.findall(rb"/Type\s*/Page[^s]", out_pdf.read_bytes()))
        print(f"wrote {out_pdf} ({pages} pages)")
        if pages > 2:
            print("warning: more than 2 pages; shorten idea.md", file=sys.stderr)
    else:
        print("no headless Edge or Chrome found: open dist/idea.html and print to PDF",
              file=sys.stderr)


if __name__ == "__main__":
    main()
