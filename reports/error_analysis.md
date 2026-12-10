# Error analysis — simulated fixture

> All model outputs and corrections in this report are deterministic simulated records. They are not real LLM responses.

## Case 1 — CUB_03: evidence selection failure in the one-pass baseline

- Claim: PH3 +context improves over Regular under conflicting contexts but underperforms under irrelevant contexts.
- Gold reference: `warranted`, `b0164`.
- BM25 source rank: `b0164` is rank 4 in the original query.
- Simulated baseline: `insufficient`, predicted `b0184`, `b0189`, `b0154`.
- Simulated correction: `warranted`, `b0164`.
- Diagnosis: the relevant block is present among retrieval candidates but is not selected by the one-pass answer. This is a candidate-selection/verification error, not a missing-source error.

## Case 2 — MMECOT_01: abstract evidence not selected

- Claim: Kimi k1.5 outperforms GPT-4o and has the highest CoT-quality results.
- Gold reference: `warranted`, `b0005`.
- BM25 source rank: `b0005` is rank 7.
- Simulated baseline: `insufficient`, predicted `b0428`, `b0153`.
- Simulated correction: `warranted`, `b0005`.
- Diagnosis: the one-pass response is overly dependent on the first few retrieved result passages and fails to use the abstract's direct comparative statement.

## Case 3 — CUB_06: agent verdict error

- Claim: no CMT universally dominates across the evaluated datasets and metrics.
- Gold reference: `warranted`, `b0166` and `b0176`.
- Simulated agent: `overclaimed`, predicted `b0166` only.
- Simulated correction: `warranted`, `b0166`, `b0176`.
- Diagnosis: the initial evidence block introduces the Pareto trade-off but the explicit conclusion appears in the later block. The agent's self-check fixture does not add that conclusion and retains an overly conservative verdict.

## Case 4 — CUB_04: incomplete evidence set

- Claim: Spearman correlation for Multi-agent on DRUID gold contexts is 0.42.
- Gold reference: `b0178`, `b0179`, `b0182`.
- Simulated agent: `b0179`, `b0182`; `b0178` omitted.
- Simulated correction: all three blocks retained.
- Diagnosis: a numeric table row should be linked to the preceding definition of Spearman's rho and the contextual description of the reported conditions.

## Self-check ablation

Simulated accuracy: 9/12 without self-check versus 11/12 with self-check. The two additional correct cases are CUB_03 and MMECOT_01. CUB_06 remains wrong in both branches. This is a controlled fixture demonstrating the expected role of a second retrieval and verification stage, not a measured model effect.
