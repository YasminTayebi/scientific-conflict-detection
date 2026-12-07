"""Download the six papers and extract their full text to data/papers/ (not committed).

Needed once before running the ``full_paper`` context. Requires ``curl`` and ``pdftotext`` (poppler).

Usage: python -m src.fetch_papers
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "data" / "papers"


def main() -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    for gold_file in sorted((ROOT / "data" / "gold").glob("*.json")):
        gold = json.loads(gold_file.read_text())
        for key in ("paper_a", "paper_b"):
            url = gold[key]["doi_or_url"].replace("arxiv.org/abs/", "arxiv.org/pdf/")
            pdf = PAPER_DIR / f"{gold_file.stem}_{key}.pdf"
            subprocess.run(["curl", "-fsSL", "-m", "120", "-o", str(pdf), url], check=True)
            raw = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], check=True, capture_output=True).stdout
            text = raw.decode("utf-8", "replace").replace("\x00", "").replace("\f", "\n")
            pdf.with_suffix(".txt").write_text(text)
            print(f"{pdf.stem}: {len(text.split())} words")


if __name__ == "__main__":
    main()
