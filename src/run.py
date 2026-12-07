"""Run every prompting strategy on every paper pair and save the JSON outputs.

Usage (from the repository root):
    python -m src.run                                  # all pairs, strategies, contexts
    python -m src.run --strategies zero_shot few_shot  # a subset
    python -m src.run --backend anthropic --model claude-opus-5-5

Outputs: outputs/<context>/<strategy>/<pair>.json
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .llm import DEFAULT_MODEL, complete, default_backend
from .prompts import CONFLICT_TYPES, STRATEGIES, SYSTEM_PROMPT, render_papers

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "inputs"
OUTPUT_DIR = ROOT / "outputs"
PAPER_DIR = ROOT / "data" / "papers"
CONTEXTS = ("abstract", "abstract_plus_sections", "full_paper")
REQUIRED_KEYS = ("conflicting_claim", "conflict_type", "explanation")


def parse_json_reply(text: str) -> dict:
    """Parse the model's reply, tolerating code fences or text around the JSON."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end == -1:
            raise
        return json.loads(cleaned[start : end + 1])


def run_one(pair: dict, strategy: str, context: str, model: str, backend: str) -> dict:
    prompt = STRATEGIES[strategy](render_papers(pair, context))
    saved_prompt = prompt
    if context == "full_paper":  # do not republish the complete papers in outputs/
        for key in ("paper_a", "paper_b"):
            text = pair[key]["full_text"]
            saved_prompt = saved_prompt.replace(text, f"[full text of {key}, {len(text.split())} words]")
    started = time.time()
    raw = complete(SYSTEM_PROMPT, prompt, model=model, backend=backend)
    record = {
        "pair_id": pair["pair_id"],
        "strategy": strategy,
        "context": context,
        "model": model,
        "backend": backend,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "latency_s": round(time.time() - started, 1),
        "prompt": saved_prompt,
        "raw_response": raw,
    }
    try:
        output = parse_json_reply(raw)
        missing = [k for k in REQUIRED_KEYS if k not in output]
        record["output"] = output
        record["valid_json"] = not missing
        record["valid_type"] = output.get("conflict_type") in CONFLICT_TYPES
        if missing:
            record["error"] = f"missing keys: {missing}"
    except json.JSONDecodeError as exc:
        record["output"] = None
        record["valid_json"] = False
        record["valid_type"] = False
        record["error"] = f"could not parse JSON: {exc}"
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pairs", nargs="*", help="pair file stems, e.g. pair1 pair2 (default: all)")
    parser.add_argument("--strategies", nargs="*", choices=list(STRATEGIES), default=list(STRATEGIES))
    parser.add_argument("--contexts", nargs="*", choices=CONTEXTS, default=list(CONTEXTS))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--backend", choices=["anthropic", "claude-cli"], default=None)
    parser.add_argument("--skip-existing", action="store_true", help="do not re-run outputs that already exist")
    args = parser.parse_args()

    backend = args.backend or default_backend()
    pair_files = sorted(INPUT_DIR.glob("*.json"))
    if args.pairs:
        pair_files = [f for f in pair_files if f.stem in args.pairs]

    print(f"backend={backend} model={args.model} pairs={[f.stem for f in pair_files]}")
    for context in args.contexts:
        for strategy in args.strategies:
            for pair_file in pair_files:
                out_path = OUTPUT_DIR / context / strategy / f"{pair_file.stem}.json"
                if args.skip_existing and out_path.exists():
                    print(f"skip  {out_path.relative_to(ROOT)}")
                    continue
                pair = json.loads(pair_file.read_text())
                if context == "full_paper":
                    for key in ("paper_a", "paper_b"):
                        pair[key]["full_text"] = (PAPER_DIR / f"{pair_file.stem}_{key}.txt").read_text()
                record = run_one(pair, strategy, context, args.model, backend)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
                status = "ok " if record["valid_json"] and record["valid_type"] else "BAD"
                ctype = (record["output"] or {}).get("conflict_type")
                print(f"{status} {out_path.relative_to(ROOT)}  type={ctype}  ({record['latency_s']}s)")


if __name__ == "__main__":
    main()
