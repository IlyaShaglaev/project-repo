# Robustness experiment — simulated agent fixture

> The agent predictions and reviewer IDs in this report are simulated. The offline BM25 retrieval-only pilot is a separate, actually executed computation.

## Dataset

Eight source claims: CUB_01–CUB_04 and MMECOT_01–MMECOT_04. Each has one `claim_paraphrase` and one `article_format` variant (16 total). Formatted article copies preserve block ID order, metadata and normalized block text.

## Simulated agent metrics

| Metric | claim_paraphrase | article_format |
|---|---:|---:|
| Verdict unchanged | 7/8 (87.5%) | 8/8 (100%) |
| Evidence set unchanged | 6/8 (75.0%) | 8/8 (100%) |
| Rationale unchanged | 6/8 (75.0%) | 8/8 (100%) |
| Accuracy before | 8/8 (100%) | 8/8 (100%) |
| Accuracy after | 7/8 (87.5%) | 8/8 (100%) |
| Evidence precision before → after | 9/9 (100%) → 9/11 (81.8%) | 9/9 (100%) → 9/9 (100%) |
| Evidence recall before → after | 9/10 (90.0%) → 9/10 (90.0%) | 9/10 (90.0%) → 9/10 (90.0%) |

## Cases

- CUB_03 paraphrase changes the simulated verdict from `warranted` to `insufficient`; the BM25 pilot independently shows the reference block moving from rank 4 to rank 21.
- CUB_04 paraphrase keeps `warranted` but changes the selected evidence set, adding `b0178` and retaining `b0179`/`b0182`.
- All article-format variants preserve predictions, as expected from whitespace-only changes.

## Actual BM25-only pilot (separate from simulated agent outputs)

- Original eight-claim support recall@12: 8/10 (80.0%).
- Paraphrase support recall@12 average: 0.917 → 0.833.
- Paraphrase top-12 Jaccard: 0.521; exact ordered top-12 match: 0/8.
- Article-format top-12 exact match: 8/8; Jaccard: 1.000; support recall unchanged at 0.917.

Detailed per-case predictions are in `data/robustness/retrieval_predictions.jsonl`; simulated agent predictions are in `data/robustness/predictions.jsonl`; the scored simulated agent comparison is in `data/robustness/metrics.json`.
