"""Print docs/executive_memo.md to a one-page PDF and take the dashboard screenshot for the README.

Needs Chrome or Chromium, so it is not part of src/run_all.py: python3 src/render.py
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = """@page{size:A4;margin:17mm 19mm}body{font:10.6pt/1.45 -apple-system,'Segoe UI',Arial,sans-serif;color:#191919;margin:0}
h1{font-size:18pt;line-height:1.2;margin:0 0 9pt}p{margin:0 0 6pt}ul,ol{margin:0 0 7pt;padding-left:15pt}li{margin:0 0 3.5pt}"""


def html(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    out = []
    for block in text.strip().split("\n\n"):
        if block.startswith("# "):
            out.append(f"<h1>{block[2:]}</h1>")
        elif block.startswith("1. "):
            out.append("<ol>" + "".join(f"<li>{x.split('. ', 1)[1]}</li>" for x in block.split("\n")) + "</ol>")
        elif block.startswith("- "):
            out.append("<ul>" + "".join(f"<li>{x[2:]}</li>" for x in block.split("\n")) + "</ul>")
        else:
            out.append("<p>" + block.replace("\n", "<br>") + "</p>")
    return f"<!doctype html><meta charset=utf-8><title>Executive memo</title><style>{CSS}</style>" + "".join(out)


if __name__ == "__main__":
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome"))), None)
    if not chrome:
        raise SystemExit("Chrome or Chromium is needed for this step")
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "memo.html"
        page.write_text(html((ROOT / "docs" / "executive_memo.md").read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'docs' / 'executive_memo.pdf'}", page.as_uri()], check=True, capture_output=True)
    subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", "--virtual-time-budget=4000", "--window-size=1280,960",
                    f"--screenshot={ROOT / 'docs' / 'img' / 'dashboard.png'}", (ROOT / "site" / "index.html").as_uri()], check=True, capture_output=True)
