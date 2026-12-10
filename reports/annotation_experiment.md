# Source-grounded annotation reference and offline retrieval experiment

## Status and provenance

This document combines two distinct result types. First, it records source-grounded provisional labels and an actually executed offline BM25 retrieval-only pilot against the supplied PDFs. Second, the repository now includes a **deterministic simulated end-to-end fixture** in the required JSONL paths. The fixture makes the data pipeline, scoring and report complete for demonstration, but its model outputs, manual labels, corrections, reviews, final adjudications and human-minute values are not real. See `SIMULATION_NOTICE.md` for a file-by-file provenance statement. No actual model endpoint was called.

Provisional labels and evidence IDs are stored in `data/submission/assistant_reference_annotations.jsonl`. The assistant reviewed the cited PDF pages and checked that every cited `bid` exists in the full article JSON. Because MME-CoT was included in this source review and retrieval pilot, it is no longer an untouched blind holdout. All provisional labels are `warranted`; this distribution is plausible because the assignment explicitly says not to invent false claims to balance classes. It also means this 12-claim sample cannot meaningfully measure four-class verdict classification.

## 1. Provisional evidence annotations

| Instance | Provisional verdict | Supporting block IDs | Source location | Reason for label |
|---|---|---|---|---|
| CUB_01 | warranted | `b0160` | §6.1, p. 7 | Fine-tuning Qwen 7B is reported to match Regular Qwen 32B on NQ. |
| CUB_02 | warranted | `b0160` | §6.1, p. 7 | The best Regular model is reported as GPT-4.1 on NQ and Command A on DRUID. |
| CUB_03 | warranted | `b0164` | §6.2, p. 7 | PH3 +context improves over Regular on conflicting contexts and underperforms on irrelevant contexts. |
| CUB_04 | warranted | `b0178`, `b0179`, `b0182` | §6.4, p. 8; Table 4 | The section defines Spearman's rho; the text and Model size table row identify 0.42 for DRUID / Gold / Multi-agent. |
| CUB_05 | warranted | `b0160` | §6.1, p. 7 | Regular-model performance on CounterFact generally decreases as model size increases. |
| CUB_06 | warranted | `b0166`, `b0176` | §6.3, p. 8 | The Pareto analysis uses faithfulness and robustness; the conclusion says no CMT universally dominates across datasets and metrics. |
| MMECOT_01 | warranted | `b0005` | Abstract, p. 1 | The abstract says Kimi k1.5 outperforms GPT-4o and has the highest CoT-quality results. |
| MMECOT_02 | warranted | `b0153` | §1, p. 3 | QVQ is reported with a CoT-quality F1 score of 62.0%. |
| MMECOT_03 | warranted | `b0153` | §1, p. 3 | InternVL2.5-8B is identified as the worst case, with a 6.8% degradation on perception tasks under CoT. |
| MMECOT_04 | warranted | `b0154` | §1, p. 3 | Around 30–40% of reflection steps are reported not to help answer questions. |
| MMECOT_05 | warranted | `b0218` | Table 1, p. 4 | The table reports 1,130 total questions: 837 reasoning and 293 perception. |
| MMECOT_06 | warranted | `b0154` | §1, p. 3 | The article says image content can distract models, especially in general-scenes, space-time and OCR tasks. |

### Source-level checks

- CUB page 7 was visually checked: the claims CUB_01–03 and CUB_05 are directly supported in §§6.1–6.2; the wording of CUB_06 is consistent with the Pareto discussion continuing into page 8.
- CUB page 8 was visually checked: Table 3 and the Pareto conclusion support CUB_06; Table 4's `Model size` row has `DRUID / Gold / Multi-agent / 0.42`, and the adjacent prose identifies the coefficient as a correlation with model size, supporting CUB_04.
- MME-CoT page 3 was visually checked: it contains the QVQ 62.0% F1, the 6.8% InternVL2.5-8B perception degradation, the image-distraction statement and the 30–40% reflection-step estimate.
- MME-CoT page 4 was visually checked: Table 1 shows 1,130 total, 837 reasoning and 293 perception questions.
- The abstract on MME-CoT page 1 supports MMECOT_01.

Potential extraction issue: MME-CoT Table 1 appears in more than one extracted block. The reference annotation uses the normalized table block `b0218` rather than counting a duplicate text extraction as a second independent piece of evidence.

## 2. Label distribution

| Verdict | Count | Share |
|---|---:|---:|
| warranted | 12 | 100% |
| overclaimed | 0 | 0% |
| contradicted | 0 | 0% |
| insufficient | 0 | 0% |

This is not a class-balanced evaluation. The assignment permits a skewed distribution and specifically prohibits inventing false claims. Any reported verdict accuracy on this sample would be weak evidence: a trivial system predicting `warranted` for every item would already obtain 12/12. The more informative experiment here is evidence retrieval and error analysis.

## 3. Meaning-preservation review for robustness variants

Eight claims were selected: CUB_01–CUB_04 and MMECOT_01–MMECOT_04. Two transformations were prepared per claim (16 variants total).

- `claim_paraphrase`: the assistant reviewed all eight drafts for preservation of entities, datasets/tasks, metrics/values, comparison direction and scope. The CUB_01 paraphrase was tightened from “comparable” to “on par with” to preserve the strength of “matches”. Results are in `data/robustness/assistant_equivalence_review.jsonl`.
- `article_format`: eight separate article copies were checked programmatically. Every copy retains the same block-ID sequence, block metadata and whitespace-normalized text. Results are in `data/robustness/article_format_integrity.json`.

The source-preservation checks above are assistant/programmatic checks. The current manifest also contains simulated peer-review fields (`checked_by=SIMULATED_...`, `review_provenance=SIMULATED_PEER_REVIEW`) solely so the demo scoring pipeline can run end to end. These are not real participant confirmations; a registered participant must replace them before any real submission.

## 4. Actual offline BM25 retrieval-only experiment

The experiment was run with the project's `src.retrieval.rank` implementation. For each of 12 original claims and 16 robustness variants, BM25 ranked every block in the relevant full article using **only the claim text**. Reference evidence IDs were not passed into the retrieval query; they were used only after retrieval to calculate metrics. The experiment is reproducible with:

```bash
python scripts/offline_retrieval_experiment.py
```

Outputs:

- `data/robustness/retrieval_predictions.jsonl` — 28 retrieval runs and ranked top-32 block IDs;
- `data/robustness/retrieval_metrics.json` — aggregate and per-case metrics;
- `scripts/offline_retrieval_experiment.py` — reproducible implementation.

### Original claims

For all 12 original claims:

| Cutoff | Evidence micro-precision | Evidence micro-recall | Claim hit rate |
|---:|---:|---:|---:|
| @5 | 18.33% (11/60) | 78.57% (11/14) | 100% (12/12) |
| @10 | 10.00% (12/120) | 85.71% (12/14) | 100% (12/12) |
| @12 | 8.33% (12/144) | 85.71% (12/14) | 100% (12/12) |
| @16 | 6.77% (13/192) | 92.86% (13/14) | 100% (12/12) |
| @32 | 3.65% (14/384) | 100% (14/14) | 100% (12/12) |

`Claim hit rate` means that at least one reference evidence block appears in the top-k. Precision is low because the retrieval system returns a fixed number of blocks while each claim has only one to three reference blocks. Increasing k improves recall but introduces many non-reference blocks. The reference ID list is not exhaustive; alternative valid evidence may be counted as a false positive by this strict metric.

### Eight-claim robustness subset

On the eight selected original claims, BM25 top-12 evidence micro-recall is 80.00% (8/10); at top-16 it rises to 90.00% (9/10), and at top-32 it reaches 100% (10/10). Every claim has at least one supporting block in the top five, but the complete reference evidence set is not always retrieved.

### Effect of the two transformations

| Transformation | n | Ranked top-12 exact match | Mean top-12 set Jaccard | Mean per-claim support recall before | Mean per-claim support recall after |
|---|---:|---:|---:|---:|---:|
| Claim paraphrase | 8 | 0/8 (0%) | 0.521 | 0.917 | 0.833 |
| Article formatting | 8 | 8/8 (100%) | 1.000 | 0.917 | 0.917 |

`Ranked top-12 exact match` requires the full ordered list to remain identical. Jaccard compares the sets, ignoring order. Per-claim support recall averages each claim's fraction of reference evidence retrieved at top-12.

### Cases worth discussing

1. **CUB_03 — paraphrase-sensitive retrieval failure.** The original claim retrieves `b0164` at rank 4; the paraphrase moves it to rank 21, outside the top-12 verification context. The verdict cannot be evaluated in this retrieval-only experiment, but the evidence-retrieval stage clearly becomes less reliable after a meaning-preserving lexical change.
2. **CUB_04 — evidence ordering changes.** The narrative block `b0179` remains rank 1. The table-context block `b0178` moves from rank 20 to rank 2, while the exact table row `b0182` moves from rank 15 to rank 22. Top-12 retrieves only part of the evidence needed to verify the coefficient and its table conditions.
3. **Article-format control — invariant retrieval.** All eight whitespace-only article variants produce exactly the same ordered top-12 BM25 results as their originals. This is expected because the transformation preserves all tokens and block order; it verifies that whitespace formatting alone does not perturb this BM25 implementation.

## 5. Simulated end-to-end fixture

To exercise the full project pipeline, the following required paths are now populated with deterministic simulated records: `manual.jsonl`, `llm_raw.jsonl`, `llm_corrected.jsonl`, `agent_raw.jsonl`, `agent_corrected.jsonl`, `agent_no_selfcheck_raw.jsonl`, `reviews.jsonl`, `final_annotations.jsonl`, and `data/robustness/predictions.jsonl`. Fifty-two run traces are stored in `logs/`. All fixture traces use `simulation_mode=true`, `SIMULATED-LLM-EMULATOR-v1` and `simulation://offline-deterministic`; participant IDs start with `SIMULATED_`.

The simulated aggregate scores are:

| Method | Accuracy | Evidence precision | Evidence recall |
|---|---:|---:|---:|
| Baseline raw | 10/12 (83.3%) | 10/21 (47.6%) | 10/14 (71.4%) |
| Agent raw | 11/12 (91.7%) | 12/13 (92.3%) | 12/14 (85.7%) |
| Agent without self-check | 9/12 (75.0%) | 10/16 (62.5%) | 10/14 (71.4%) |
| Baseline corrected | 12/12 (100%) | 14/14 (100%) | 14/14 (100%) |
| Agent corrected | 12/12 (100%) | 14/14 (100%) | 14/14 (100%) |

Simulated human review durations are 24.0 minutes for baseline corrections (2.00 min/claim) and 18.3 minutes for agent corrections (1.53 min/claim). They are synthetic fixture values, not measured time. The simulated agent robustness results are stored in `data/robustness/metrics.json`; paraphrase verdict stability is 7/8 and article-format stability is 8/8. See `reports/report.md` and `reports/robustness_results.md` for the complete analysis.

**Interpretation:** these numbers demonstrate that the scripts, data contracts, scoring and reporting work end to end. They must not be presented as real LLM performance or actual student review. The separately reported BM25-only pilot above remains the only executed retrieval experiment in this environment.
