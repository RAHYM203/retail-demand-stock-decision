"""Rebuild everything in order, then run the tests: python src/run_all.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ("download", "build", "forecast", "simulate", "baselines", "accuracy", "decide", "products", "cost_mix", "robustness", "formula_check", "publish")

if __name__ == "__main__":
    for step in STEPS:
        print("==", step, flush=True)
        subprocess.run([sys.executable, str(ROOT / "src" / f"{step}.py")], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, check=True)
