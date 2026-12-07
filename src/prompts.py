"""The three prompting strategies compared in this assignment.

All strategies share the same system prompt, the same list of conflict types and
the same paper texts. Only the instructions around the papers change.
"""

from __future__ import annotations

CONFLICT_TYPES = {
    "contradictory_results": "The studies report opposing findings for the same question.",
    "methodological_disagreement": "Differences in methods, data, or experimental setups lead to different conclusions.",
    "replication_failure": "A later study cannot reproduce a result reported by an earlier study.",
    "definition_scope_mismatch": "The apparent conflict may come from different definitions, populations, or conditions.",
    "effect_size_disagreement": "Both studies find an effect in the same direction but estimate very different magnitudes.",
    "outdated_information": "A claim from an earlier paper is challenged by more recent evidence.",
}

SYSTEM_PROMPT = (
    "You are an expert scientific reviewer. You compare two research papers and identify "
    "where and why they disagree. You only use the text you are given, and you answer "
    "with a single JSON object and nothing else."
)

_TYPES_BLOCK = "\n".join(f"- {name}: {desc}" for name, desc in CONFLICT_TYPES.items())

_OUTPUT_SPEC = """Return exactly one JSON object with these keys:
{
  "conflicting_claim": "<one sentence: the main claim on which the papers disagree>",
  "conflict_type": "<exactly one of: %s>",
  "explanation": "<two to four sentences explaining the disagreement>"
}""" % ", ".join(CONFLICT_TYPES)


def render_papers(pair: dict, context: str) -> str:
    """Format the two papers. ``context`` is 'abstract', 'abstract_plus_sections' or 'full_paper'."""
    parts = []
    for label, key in (("A", "paper_a"), ("B", "paper_b")):
        paper = pair[key]
        text = f"=== PAPER {label} ===\nTitle: {paper['title']}\n"
        if context == "full_paper":
            text += f"Full text:\n{paper['full_text']}"
        else:
            text += f"Abstract: {paper['abstract']}"
        if context == "abstract_plus_sections":
            text += f"\nExcerpts from the main text:\n{paper['key_sections']}"
        parts.append(text + f"\n=== END OF PAPER {label} ===")
    return "\n\n".join(parts)


# --- Strategy 1: zero-shot direct instruction -------------------------------------

def zero_shot(papers: str) -> str:
    return f"""Paper A and Paper B below address the same research question but reach different conclusions.
Identify the conflict between them.

Conflict types:
{_TYPES_BLOCK}

{papers}

{_OUTPUT_SPEC}"""


# --- Strategy 2: few-shot (one worked example) --------------------------------------
# The example is invented and deliberately from a different field (psychology), so it
# shows the expected reasoning and format without leaking anything about our pairs.

_WORKED_EXAMPLE = """=== EXAMPLE ===
PAPER A (2012): "Brief exposure to words related to old age made participants walk more slowly
down a corridor (n=30, p<.05). Priming automatically changes behaviour."
PAPER B (2021): "We repeated the elderly-priming study with the original materials, infrared timing
instead of a hand-held stopwatch, and experimenters blind to condition (n=120). We found no
difference in walking speed. The effect only appeared when experimenters knew the hypothesis."
Answer:
{
  "conflicting_claim": "Priming people with words about old age makes them walk more slowly.",
  "conflict_type": "replication_failure",
  "explanation": "Paper A reports a behavioural priming effect on walking speed. Paper B repeats the same procedure with a larger sample, automated timing and blinded experimenters and finds no effect. Paper B attributes A's result to experimenter expectations and imprecise measurement, so the original finding did not replicate."
}
=== END OF EXAMPLE ==="""


def few_shot(papers: str) -> str:
    return f"""Paper A and Paper B below address the same research question but reach different conclusions.
Identify the conflict between them.

Conflict types:
{_TYPES_BLOCK}

Here is a worked example of the task:
{_WORKED_EXAMPLE}

Now do the same for the following two papers.

{papers}

{_OUTPUT_SPEC}"""


# --- Strategy 3: structured evidence comparison ---------------------------------------

def structured(papers: str) -> str:
    return f"""Paper A and Paper B below address the same research question but reach different conclusions.
Before deciding, compare their evidence step by step.

Conflict types:
{_TYPES_BLOCK}

{papers}

Work through these steps and record each one in the JSON:
1. "claim_a": the main finding of Paper A, in one sentence.
2. "claim_b": the main finding of Paper B, in one sentence.
3. "evidence_a" / "evidence_b": the concrete evidence each paper gives (experiments, numbers, comparisons).
4. "setup_differences": how the methods, baselines, data, or conditions of the two papers differ.
5. "relationship": does B test the same thing as A and fail to reproduce it, test it differently,
   or study a different scope? Use this to choose the conflict type.
Then give the final answer.

Return exactly one JSON object with these keys:
{{
  "claim_a": "...",
  "claim_b": "...",
  "evidence_a": "...",
  "evidence_b": "...",
  "setup_differences": "...",
  "relationship": "...",
  "conflicting_claim": "<one sentence: the main claim on which the papers disagree>",
  "conflict_type": "<exactly one of: {', '.join(CONFLICT_TYPES)}>",
  "explanation": "<two to four sentences explaining the disagreement>"
}}"""


STRATEGIES = {
    "zero_shot": zero_shot,
    "few_shot": few_shot,
    "structured": structured,
}
