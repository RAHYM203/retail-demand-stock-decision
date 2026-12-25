"""Download the three M5 files, check them, and record where they came from.

The organisers share the data through Google Drive and Kaggle, which need a login or a manual download.
This uses a public mirror on Hugging Face at a fixed version. The checksums match a second, separate mirror.
"""
import csv
import datetime
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MIRROR = "https://huggingface.co/datasets/denephew/M5_Forecasting/resolve/727e8b594ced7825091038cb47823bd3dccdd806/"
FILES = {
    "calendar.csv": "d12b5914ef03e66649adf5dd9e996e6602251c22b7a6af8f1f7e3aa12f8860f5",
    "sales_train_evaluation.csv": "4b4a47c44c38380d2a9168216fea8c9ff2f31b1ddb772f8a0995952a038b8aa0",
    "sell_prices.csv": "9da3ad1f8b8ccacdbdc70612191dd375ec24a4ac6625c24b75b3bc60b0bed2ef",
}


def checksum(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = RAW / name
        if not path.exists() or checksum(path) != expected:
            print("downloading", name, flush=True)
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(MIRROR + name, timeout=120) as r, open(path, "wb") as f:
                        shutil.copyfileobj(r, f)
                    break
                except OSError as error:
                    print("  failed:", error)
        if not path.exists() or checksum(path) != expected:
            sys.exit(f"{name} is missing or differs from the expected file. Download it by hand into {RAW}")
    manifest = ROOT / "results" / "source_manifest.csv"
    if not manifest.exists():
        manifest.parent.mkdir(exist_ok=True)
        with open(manifest, "w", newline="") as f:
            out = csv.writer(f)
            out.writerow(["file", "url", "bytes", "sha256", "downloaded"])
            out.writerows([n, MIRROR + n, (RAW / n).stat().st_size, s, datetime.date.today()] for n, s in FILES.items())
    print("all files match their checksums")
