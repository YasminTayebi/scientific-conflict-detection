"""Compare model outputs with the gold labels and build the results table.

* Conflict type is checked automatically (exact match with the gold label).
* Conflicting claim (yes / partial / no) and explanation quality (1-5) are manual
  judgements stored in results/manual_scores.json, keyed "<context>/<strategy>/<pair>".

Usage:
    python -m src.evaluate            # writes results/results.csv and results/results_table.md
    python -m src.evaluate --template # adds a blank entry for every output not yet scored
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = ROOT / "data" / "gold"
OUTPUT_DIR = ROOT / "outputs"
RESULTS_DIR = ROOT / "results"
SCORES_FILE = RESULTS_DIR / "manual_scores.json"
CLAIM_POINTS = {"yes": 1.0, "partial": 0.5, "no": 0.0}


def load_outputs() -> list[tuple[str, dict]]:
    rows = []
    for path in sorted(OUTPUT_DIR.glob("*/*/*.json")):
        key = "/".join(path.relative_to(OUTPUT_DIR).with_suffix("").parts)
        rows.append((key, json.loads(path.read_text())))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", action="store_true")
    args = parser.parse_args()

    gold = {p.stem: json.loads(p.read_text()) for p in GOLD_DIR.glob("*.json")}
    outputs = load_outputs()
    scores = json.loads(SCORES_FILE.read_text()) if SCORES_FILE.exists() else {}

    if args.template:
        for key, _ in outputs:
            scores.setdefault(key, {"claim_match": None, "explanation_score": None, "note": ""})
        RESULTS_DIR.mkdir(exist_ok=True)
        SCORES_FILE.write_text(json.dumps(scores, indent=2) + "\n")
        print(f"wrote template entries to {SCORES_FILE.relative_to(ROOT)}")
        return

    table = []
    for key, rec in outputs:
        context, strategy, pair = key.split("/")
        out = rec.get("output") or {}
        manual = scores.get(key, {})
        table.append({
            "pair": pair,
            "context": context,
            "strategy": strategy,
            "gold_type": gold[pair]["conflict_type"],
            "predicted_type": out.get("conflict_type", "INVALID"),
            "type_correct": out.get("conflict_type") == gold[pair]["conflict_type"],
            "claim_match": manual.get("claim_match"),
            "explanation_score": manual.get("explanation_score"),
            "note": manual.get("note", ""),
        })

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)

    lines = ["| Context | Strategy | Pair | Gold type | Predicted type | Type ✓ | Claim | Expl. (1-5) |",
             "|---|---|---|---|---|---|---|---|"]
    for r in sorted(table, key=lambda r: (r["context"], r["strategy"], r["pair"])):
        lines.append(
            f"| {r['context']} | {r['strategy']} | {r['pair']} | {r['gold_type']} | {r['predicted_type']} | "
            f"{'✓' if r['type_correct'] else '✗'} | {r['claim_match'] or '-'} | {r['explanation_score'] or '-'} |"
        )

    groups = defaultdict(list)
    for r in table:
        groups[(r["context"], r["strategy"])].append(r)
    lines += ["", "| Context | Strategy | Type accuracy | Claim score | Mean explanation |", "|---|---|---|---|---|"]
    for (context, strategy), rows in sorted(groups.items()):
        type_acc = sum(r["type_correct"] for r in rows)
        claims = [CLAIM_POINTS[r["claim_match"]] for r in rows if r["claim_match"] in CLAIM_POINTS]
        expl = [r["explanation_score"] for r in rows if isinstance(r["explanation_score"], (int, float))]
        lines.append(
            f"| {context} | {strategy} | {type_acc}/{len(rows)} | "
            f"{sum(claims):.1f}/{len(claims) if claims else '-'} | "
            f"{(sum(expl) / len(expl)) if expl else float('nan'):.2f} |"
        )

    (RESULTS_DIR / "results_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
