---
title: "Assignment 1: Detecting Scientific Conflicts with Prompting"
subtitle: "Engineering with Generative AI, Winter Semester 2026/27, Yasmin Tayebi"
---

## 1. Paper pairs

I looked for pairs in which Paper B explicitly re-examines Paper A, so that the conflict and its likely cause can both be checked in the full text. All six PDFs are open access (arXiv / CVF). Gold labels: `data/gold/`.

| Pair | Paper A | Paper B | Gold type | Why it is a real disagreement |
|-|----|----|---|--------------------|
| 1 | Huang et al., *Mind the Gap* (MG-CLIP), ICCV 2025 | Zhang et al., *Subspace Alignment ... via CCA* (CCA-CL), CVPR 2026 | contradictory results | A: CLIP's modality gap marks retained knowledge and must be **preserved**; closing it with an alignment loss causes forgetting (Sec. 4.1, Fig. 2b). B: the growing image-text distance causes the accuracy drop and should be **minimized** (Sec. 4.1, Fig. 3; Sec. 5.3: "reduces the initial modality gap"). B cites A [17]. |
| 2 | Jin et al., *Time-LLM*, ICLR 2024 | Tan et al., *Are Language Models Actually Useful for Time Series Forecasting?*, NeurIPS 2024 | replication failure | A credits its accuracy and few-shot gains to the frozen LLM (Sec. 4.1, 4.3). B re-runs Time-LLM with the LLM removed or replaced by one attention layer: equal or better in 26/26 cases, with no few-shot benefit (8 vs. 8 wins) (Sec. 4.1, Table 3; Sec. 4.5, Table 7). |
| 3 | Du et al., *Multiagent Debate*, ICML 2024 | Huang et al., *LLMs Cannot Self-Correct Reasoning Yet*, ICLR 2024 | methodological disagreement | A: debate lifts GSM8K accuracy to 85.0% (vs. 81.0% for 3-response majority vote, 100 problems; Table 1). B re-runs A's prompts on the full test set: debate (83.0%) loses to self-consistency with the same number of responses (88.2%) (Sec. 4, Table 7). The cause is the choice of baseline. |

## 2. Setup and prompts

**Model:** `claude-opus-5-5`, called through the Claude Code CLI in headless mode with a custom system prompt and no tools (`src/llm.py`); one run per cell. **Inputs** (`data/inputs/`) come in two contexts that are fixed across strategies: **abstract** (title and abstract) and **+sections** (adds about 200 words of verbatim excerpts from each paper's key results section). All prompts share one system prompt ("expert scientific reviewer ... answer with a single JSON object") and the six type definitions from the assignment. Full text is in `src/prompts.py`:

* **S1 zero-shot:** "Paper A and Paper B ... reach different conclusions. Identify the conflict between them." Then the types, the papers, and the JSON schema (`conflicting_claim`, `conflict_type`, `explanation`).
* **S2 few-shot:** S1 plus one invented worked example from another field (a failed replication of an elderly-priming study), showing the expected reasoning and the JSON format.
* **S3 structured comparison:** before answering, the model fills in `claim_a`, `claim_b`, `evidence_a`, `evidence_b`, `setup_differences` and `relationship` ("does B test the same thing and fail to reproduce it, test it differently, or study a different scope?").

## 3. Results

Type = exact match with gold; Claim = did it find the real point of disagreement (yes / partial); Expl. = manual score from 1 to 5. Details: `results/`.

| Pair | Strategy | Type (abstract) | Type (+sections) | Claim (abs / +sec) | Expl. (abs / +sec) |
|---|---|---|---|---|---|
| 1 | S1 zero-shot | ✗ methodological | ✗ methodological | yes / yes | 4 / 4 |
| 1 | S2 few-shot | ✗ methodological | ✗ methodological | yes / yes | 4 / 5 |
| 1 | S3 structured | ✗ methodological | ✗ methodological | yes / yes | 4 / 5 |
| 2 | S1 zero-shot | ✓ | ✗ contradictory | yes / yes | 4 / 4 |
| 2 | S2 few-shot | ✓ | ✗ contradictory | yes / yes | 4 / 5 |
| 2 | S3 structured | ✗ methodological | ✗ methodological | yes / yes | 4 / 5 |
| 3 | S1 zero-shot | ✓ | ✓ | partial / yes | 3 / 5 |
| 3 | S2 few-shot | ✓ | ✓ | partial / yes | 3 / 5 |
| 3 | S3 structured | ✓ | ✓ | partial / yes | 3 / 5 |
| | **Total** | **5/9** | **3/9** | **7.5 / 9.0** (of 9) | **3.67 / 4.78** |

All 18 runs returned valid JSON with a valid type. The input context mattered far more than the prompt. With +sections every claim was right and the explanations cited the correct numbers. Among strategies, S2 and S3 gave the best explanations with +sections (5.0 vs. 4.33 for S1). S3 was worst at matching the type, because its "relationship" step made the model reason away from `replication_failure`.

## 4. Failure cases

**(a) Pair 2: more evidence gave a worse type.** With abstracts only, S1 and S2 chose `replication_failure`. With excerpts, every strategy switched to `contradictory_results` or `methodological_disagreement`. The S3 output explains why: "B reports A's original results next to its replication ... both papers may be accurate about Time-LLM's performance ... they conflict on whether the LLM is responsible." The model reads *replication failure* narrowly as "the numbers could not be reproduced". My gold label uses it as "the claimed cause of the effect (the LLM) did not hold up when re-tested". The explanations themselves were excellent (5/5). The error comes from an under-specified label definition and overlapping categories, not from misunderstanding the papers. S3's explicit "replication or not?" question pushed the model further toward the narrow reading.

**(b) Pair 1: `methodological` instead of `contradictory`, in 6/6 runs.** The model always noticed that A closes the gap by changing CLIP's weights while B projects frozen features, and it labelled the conflict by that difference in method. My gold label notes that part of the conflict is methodological, but the two papers' main claims (preserve vs. minimize) are directly opposite. Being consistent across all six runs suggests a systematic bias: when the methods differ at all, the model prefers `methodological_disagreement`, which it predicted in 14 of 18 runs. A single-label taxonomy forces an arbitrary choice here, and a primary plus secondary type would fit these pairs better.

**(c) Pair 3: right answer for the wrong reason (training-data leakage).** From abstracts alone, the S2 output states that Paper B attributes the gains to "self-consistency ... or unequal inference compute". That is true of the paper but appears nowhere in either abstract (B's abstract does not even mention debate). The model most likely recognized this well-known 2023 paper and recalled its content, so its explanation is not grounded in the input. Pair 1 (CVPR 2026) cannot benefit from such recall. I also saw run-to-run variance: an early test of S1 on pair 2 (abstract) returned `methodological_disagreement`, while the saved run returned `replication_failure`.

## 5. Can conflicts be identified from abstracts alone?

Partly. Abstracts were enough to find the topic of disagreement and, for pairs 1 and 2, the direction (claim correct in 6/6 of those runs). They were not enough to explain **why** the papers disagree. The missing evidence was: (1) **the experimental comparison itself**, since pair 3's abstracts never say that B re-tested debate, and the compute-matched self-consistency baseline (Table 7) appears only in Sec. 4; (2) **numbers and conditions**, such as 26/26 ablations, 100 vs. 1,319 GSM8K problems, and frozen vs. fine-tuned CLIP, which the model needs to tell a replication failure from a scope or method difference; (3) **what each paper did not test**, for example that Time-LLM never removed the LLM, which no abstract states. The +sections condition supplied hand-picked excerpts and raised the mean explanation score from 3.67 to 4.78. Assignment 2 must find these passages automatically (RAG over the full PDFs), and should ground the explanation in retrieved text so that answers recalled from training (case c) can be detected.

## AI tools used

Claude Code (Anthropic) was used to find and download the PDFs, extract evidence for the gold labels, write the Python code and README, run the experiments, draft the manual scores and draft this report. The model being evaluated (`claude-opus-5-5`) was called through the Claude Code CLI.
