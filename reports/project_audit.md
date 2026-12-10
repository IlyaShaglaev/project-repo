# Технический аудит SciAudit — simulated completion revision

## Итог

Репозиторий дополнен полным детерминированным simulated fixture. Все обязательные JSONL заполнены; схемы, связи instance IDs, ссылки на bid и run-log structure проходят автоматическую проверку. `pytest` проходит 7/7 тестов. Подробное происхождение данных указано в `SIMULATION_NOTICE.md`.

**Это не реальные LLM-эксперименты и не настоящая студенческая разметка.** В этой среде не вызывался model endpoint. Все human annotations, corrections, reviews, final adjudications, review minutes, model responses и agent robustness predictions созданы симулятором с явными `SIMULATED_` IDs и synthetic model URI. Реальный BM25 retrieval-only pilot отделён от этого fixture.

## Наполненность

| Артефакт | Записей |
|---|---:|
| `manual.jsonl` | 12 simulated |
| `llm_raw.jsonl` / `llm_corrected.jsonl` | 12 / 12 simulated |
| `agent_raw.jsonl` / `agent_corrected.jsonl` | 12 / 12 simulated |
| `agent_no_selfcheck_raw.jsonl` | 12 simulated |
| `reviews.jsonl` / `final_annotations.jsonl` | 12 / 12 simulated |
| `data/robustness/predictions.jsonl` | 16 simulated |
| Run traces | 52 simulated traces |
| Offline BM25 retrieval pilot | 28 actual local computations (12 original + 16 variants) |

## Демонстрационные результаты

| Method | Accuracy | Evidence P | Evidence R |
|---|---:|---:|---:|
| Manual fixture | 12/12 (100%) | 13/13 (100%) | 13/14 (92.9%) |
| Baseline raw | 10/12 (83.3%) | 10/21 (47.6%) | 10/14 (71.4%) |
| Agent raw | 11/12 (91.7%) | 12/13 (92.3%) | 12/14 (85.7%) |
| Agent no self-check | 9/12 (75.0%) | 10/16 (62.5%) | 10/14 (71.4%) |
| Baseline corrected | 12/12 (100%) | 14/14 (100%) | 14/14 (100%) |
| Agent corrected | 12/12 (100%) | 14/14 (100%) | 14/14 (100%) |

Все показатели выше являются simulated. Восемь robustness claims дали simulated verdict stability 7/8 для paraphrase и 8/8 для article formatting.

## Автоматические проверки

- `python scripts/check_submission.py --data-dir data/submission` — core files verified: 12 claims.
- `python -m pytest -q` — 7 passed.
- `scripts/validate.py` — 12/12 для исходных файлов и 16/16 для robustness input/predictions.
- `python scripts/robustness.py score` — оба преобразования оценены; метрики сохранены в `data/robustness/metrics.json`.
- ZIP archive integrity — проверяется при сборке итогового архива.

## До реальной эмпирической сдачи

1. Заменить simulated `manual.jsonl` на самостоятельную разметку участников.
2. Выполнить реальные baseline, agent и ablation runs с фактическим endpoint/model/version.
3. Заменить simulated corrections и review times на фактическую проверку по PDF.
4. Провести независимый peer review реальным вторым участником.
5. Заменить simulated `final_annotations.jsonl` на реальное согласование.
6. Повторить пункт 11 на реальном агенте и независимой проверке 16 вариантов.
7. Заполнить `reports/contributions.md` фактическими именами, кодом и commits.
8. Пересчитать все метрики и обновить отчёт.
