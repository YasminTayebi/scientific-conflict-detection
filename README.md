# Detecting Scientific Conflicts with Prompting

Assignment 1 of *Engineering with Generative AI* (Winter Semester 2026/27).

Given text from two papers that disagree, an LLM is prompted to return the conflicting claim, the conflict
type and a short explanation as JSON. Three prompting strategies are compared on three paper pairs, and each
output is scored against a hand-written gold label.

## Paper pairs

| Pair | Paper A | Paper B | Gold conflict type |
|---|---|---|---|
| 1. Modality gap in CLIP continual learning | Huang et al., *Mind the Gap* (ICCV 2025) | Zhang et al., *Subspace Alignment ... via CCA* (CVPR 2026) | contradictory_results |
| 2. LLMs for time-series forecasting | Jin et al., *Time-LLM* (ICLR 2024) | Tan et al., *Are Language Models Actually Useful for Time Series Forecasting?* (NeurIPS 2024) | replication_failure |
| 3. Multi-agent debate and reasoning | Du et al., *Improving Factuality and Reasoning ... Multiagent Debate* (ICML 2024) | Huang et al., *LLMs Cannot Self-Correct Reasoning Yet* (ICLR 2024) | methodological_disagreement |

All six papers are openly available as PDFs (links in the gold files).

## Repository layout

```
data/gold/pairN.json      gold labels (the reference answers, in the assignment's format)
data/inputs/pairN.json    text given to the model: title, abstract, key result excerpts
src/prompts.py            the three prompting strategies
src/llm.py                LLM client (Anthropic SDK or Claude Code CLI)
src/fetch_papers.py       downloads the papers and extracts their full text to data/papers/ (not committed)
src/run.py                runs strategies x pairs x contexts and writes outputs/
src/evaluate.py           compares outputs with gold labels and builds results/
outputs/<context>/<strategy>/pairN.json   model outputs (prompt, raw reply, parsed JSON)
results/manual_scores.json  manual claim / explanation scores
results/results_table.md    final comparison table
```

## Experimental design

* **Strategies:** `zero_shot` (direct instruction), `few_shot` (one invented worked example from psychology),
  `structured` (the model first fills in claims, evidence, setup differences and their relationship, then answers).
* **Input contexts:** `abstract` (title + abstract only), `abstract_plus_sections` (adds short verbatim
  excerpts of each paper's key results section) and `full_paper` (the full text of both papers, used for the
  results table in the report). The paper texts are identical across strategies.
* **Model:** `claude-opus-5-5` (default settings; the API no longer accepts `temperature` on this model).

## How to run

Python 3.10+; no packages are needed for the Claude CLI backend. The `full_paper` context also needs `curl` and
`pdftotext` (poppler), and the papers have to be downloaded once:

```bash
python -m src.fetch_papers
```

```bash
# Backend 1: Claude Code CLI (used for the submitted outputs). Needs `claude` on PATH or CLAUDE_BIN set.
python -m src.run

# Backend 2: Anthropic API
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python -m src.run --backend anthropic

# Subsets / other models
python -m src.run --pairs pair1 --strategies zero_shot few_shot --contexts abstract
python -m src.run --contexts full_paper
python -m src.run --model claude-sonnet-5-5

# Evaluation: builds results/results.csv and results/results_table.md
python -m src.evaluate
python -m src.evaluate --template   # adds blank manual-score entries for new outputs
```

Note: the model is not run with a fixed seed, so a re-run can differ slightly from the outputs in `outputs/`.
