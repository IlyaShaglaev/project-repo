# Пункт 11. Сверка перефразировок

Для каждой пары проверьте названия, числа, метрики и область применимости. Результат проверки запишите в `data/robustness/manifest.jsonl` напротив `claim_paraphrase`. Поля `semantic_equivalence_checked` и `checked_by` заполняет участник, который проверил пару. Для варианта форматирования скрипт проверяет, что изменились только пробелы и переносы.

## mme_01

- Исходное утверждение — MME-CoT contains 1,130 questions and 3,865 key-step annotations.
- Перефразировка — There are 3,865 annotated key steps across the 1,130 questions in MME-CoT.

## mme_02

- Исходное утверждение — Kimi k1.5 achieves a CoT Quality F1 score of 64.2 on MME-CoT.
- Перефразировка — On MME-CoT, the chain-of-thought quality F1 for Kimi k1.5 is 64.2.

## mme_03

- Исходное утверждение — QVQ-72B exceeds its base model Qwen2-VL-72B by 5.8 points in CoT Quality F1 on MME-CoT.
- Перефразировка — The MME-CoT CoT Quality F1 of QVQ-72B is 5.8 points higher than that of its base model, Qwen2-VL-72B.

## mme_04

- Исходное утверждение — InternVL2.5-8B has a stability score of -6.8 points on MME-CoT perception tasks.
- Перефразировка — For perception on MME-CoT, the stability metric reported for InternVL2.5-8B is negative 6.8 points.

## cub_01

- Исходное утверждение — The CUB NQ test split contains 4,945 samples.
- Перефразировка — CUB includes 4,945 NQ examples in its test partition.

## cub_02

- Исходное утверждение — In the CUB DRUID test split, 56.1% of contexts are conflicting and 0.4% are irrelevant.
- Перефразировка — Conflicting contexts make up 56.1% of the DRUID test data in CUB, whereas 0.4% are irrelevant.

## cub_03

- Исходное утверждение — On CounterFact, Qwen 32B with Prompting has faithfulness 100.0 and robustness 80.67 in the Pareto frontier analysis.
- Перефразировка — The CounterFact Pareto frontier lists Qwen 32B with Prompting at 100.0 faithfulness and 80.67 robustness.

## cub_04

- Исходное утверждение — On the DRUID Pareto frontier, Qwen 1.5B with COIECD reaches robustness 100.0 at faithfulness 46.33.
- Перефразировка — For DRUID, the Pareto analysis reports 46.33 faithfulness and 100.0 robustness for Qwen 1.5B using COIECD.
