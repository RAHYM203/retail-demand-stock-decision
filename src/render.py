"""Print docs/executive_memo.md to a one-page PDF and take the dashboard screenshot for the README.

Needs Chrome or Chromium, so it is not part of src/run_all.py: python3 src/render.py
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = """@page{size:A4;margin:16mm 18mm}
body{font:10.2pt/1.45 Inter,'Segoe UI',Arial,sans-serif;color:#1b1f23;margin:0}
h1{font-size:23pt;line-height:1.12;letter-spacing:-.02em;margin:0 0 8pt}
h2{font-size:10.2pt;line-height:1.45;margin:0}
p,ul,ol{margin:0 0 6pt}ul,ol{padding-left:13pt}li{margin:0 0 3pt}
section{display:grid;grid-template-columns:32mm 1fr;gap:0 8mm;border-top:.6pt solid #dfe3e6;padding-top:7pt;margin-top:5pt}
header p{color:#596168}header p+p{color:#1b1f23;font-size:11.5pt}
img{display:block;width:142mm;margin:4pt 0 8pt}"""


def block_html(block):
    if block.startswith("1. "):
        return "<ol>" + "".join(f"<li>{x.split('. ', 1)[1]}</li>" for x in block.split("\n")) + "</ol>"
    if block.startswith("- "):
        return "<ul>" + "".join(f"<li>{x[2:]}</li>" for x in block.split("\n")) + "</ul>"
    if block.startswith("!["):
        return f'<img src="{(ROOT / "docs" / re.search(r"[(](.+)[)]", block)[1]).as_uri()}">'
    return "<p>" + block.replace("\n", "<br>") + "</p>"


def html(text):
    """The memo's title and summary on top, then each heading beside its own text."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text.strip())
    top, *sections = text.split("\n\n## ")
    title, *intro = top.split("\n\n")
    out = f"<header><h1>{title[2:]}</h1>" + "".join(map(block_html, intro)) + "</header>"
    for s in sections:
        heading, *blocks = s.split("\n\n")
        out += f"<section><h2>{heading}</h2><div>" + "".join(map(block_html, blocks)) + "</div></section>"
    return f"<!doctype html><meta charset=utf-8><title>Stock memo</title><style>{CSS}</style>" + out


if __name__ == "__main__":
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome"))), None)
    if not chrome:
        raise SystemExit("Chrome or Chromium is needed for this step")
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "memo.html"
        page.write_text(html((ROOT / "docs" / "executive_memo.md").read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'docs' / 'executive_memo.pdf'}", page.as_uri()], check=True, capture_output=True)
    subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", "--virtual-time-budget=4000", "--window-size=1200,900",
                    f"--screenshot={ROOT / 'docs' / 'img' / 'dashboard.png'}", (ROOT / "site" / "index.html").as_uri()], check=True, capture_output=True)
