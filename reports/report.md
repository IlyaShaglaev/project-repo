# Проверка научных утверждений в статьях с помощью LLM-агента

> **Режим этого комплекта: SIMULATED DEMONSTRATION.** В проекте заполнены все стандартные JSONL и рассчитаны демонстрационные метрики. Модельные ответы, ручная разметка, человеческие исправления, peer review, финальное согласование и время проверки созданы детерминированным симулятором. Это не реальные LLM-вызовы и не фактическая работа участников команды. Реальный offline BM25 retrieval pilot отделён от симуляции и описан отдельно.

## 1. Данные и постановка

В проект включены две публикации и 12 исходных claims — по шесть на статью. CUB используется как development-материал. MME-CoT первоначально планировалась как holdout, но уже была прочитана при проверке источников и включена в retrieval pilot, поэтому не является нетронутой blind holdout.

| Paper ID | Публикация | Страниц | Машиночитаемых блоков | Claims |
|---|---|---:|---:|---:|
| CUB | *CUB: Benchmarking Context Utilisation Techniques for Language Models*, arXiv:2505.16518v3 | 33 | 840 | 6 |
| MMECOT | *MME-CoT: Benchmarking Chain-of-Thought in Large Multimodal Models for Reasoning Quality, Robustness, and Efficiency*, ICML 2025, PMLR 267 | 38 | 1320 | 6 |
| **Итого** |  | **71** | **2160** | **12** |

Полные JSON-корпуса находятся в `data/papers/`. Каждый блок имеет стабильный `bid`, тип, раздел, страницу и текст. Важные таблицы CUB Table 3 и MME-CoT Table 1 дополнительно представлены нормализованными текстовыми блоками. PDF остаётся первоисточником; извлечение многоуровневых таблиц и графиков имеет ограничения.

В `data/submission/inputs.jsonl` нет заранее выбранных evidence и правильных вердиктов. Reference annotations вынесены в отдельный `assistant_reference_annotations.jsonl` и используются как provisional gold для демонстрационного scoring. Все 12 reference claims имеют вердикт `warranted`; это реальное распределение выбранных claims, но оно не позволяет оценить сбалансированную четырёхклассовую классификацию.

## 2. Протокол демонстрационного эксперимента

### 2.1. Manual annotation fixture

`manual.jsonl` содержит 12 структурно корректных записей, созданных на основе provisional reference annotations. Авторы разделены по статьям: `SIMULATED_ANNOTATOR_01` для CUB и `SIMULATED_ANNOTATOR_02` для MME-CoT. В CUB_04 в manual fixture намеренно оставлен один неполный evidence set (пропущен `b0178`), чтобы продемонстрировать исправление при согласовании. По сравнению с final reference fixture manual accuracy равна 12/12, evidence precision — 13/13, recall — 13/14. Суммарное демонстрационное время — 56.9 минуты, среднее — 4.74 минуты на claim. Эти времена сгенерированы для тестирования отчётности и не являются замерами.

### 2.2. LLM baseline fixture

`llm_raw.jsonl` содержит 12 имитированных одношаговых ответов. Модель в логах обозначена `SIMULATED-LLM-EMULATOR-v1`; базовый URL — `simulation://offline-deterministic`. Сымитированы два ошибочных вердикта `insufficient` (CUB_03 и MMECOT_01), а также неполные и избыточные evidence sets. `llm_corrected.jsonl` содержит демонстрационные исправления до reference annotations.

### 2.3. Agent fixture

`agent_raw.jsonl` содержит 12 имитированных результатов трёхэтапного агента:

1. query planning;
2. verification по результатам retrieval;
3. отдельный self-check.

Сымитированная ошибка осталась в CUB_06: агент выдал `overclaimed`, опираясь на недостаточно полный контекст. `agent_corrected.jsonl` содержит демонстрационное исправление. В `agent_no_selfcheck_raw.jsonl` смоделирована абляция без второго поиска и self-check; она имеет больше ошибок.

Все 52 трассы в `logs/` имеют `simulation_mode=true`, одинаковый synthetic model ID и общий code fingerprint. Оценочные token counts в трассах не являются реальным usage.

## 3. Сравнение методов

Метрики рассчитаны `scripts/score.py` относительно `final_annotations.jsonl`. Поскольку все 12 эталонных claims имеют класс `warranted`, accuracy и evidence precision/recall информативнее macro-F1; macro-F1 по наблюдаемым классам приводится только как вспомогательная метрика.

### 3.1. Сводные результаты

| Метод | Accuracy вердикта | Evidence precision | Evidence recall | Evidence F1 |
|---|---:|---:|---:|---:|
| Manual annotation fixture | 12/12 = 100% | 13/13 = 100% | 13/14 = 92.9% | 96.3% |
| Однопроходный baseline, raw | 10/12 = 83.3% | 10/21 = 47.6% | 10/14 = 71.4% | 57.1% |
| Агент с self-check, raw | 11/12 = 91.7% | 12/13 = 92.3% | 12/14 = 85.7% | 88.9% |
| Агент без self-check, raw | 9/12 = 75.0% | 10/16 = 62.5% | 10/14 = 71.4% | 66.7% |
| LLM + correction | 12/12 = 100% | 14/14 = 100% | 14/14 = 100% | 100% |
| Agent + correction | 12/12 = 100% | 14/14 = 100% | 14/14 = 100% | 100% |

Все значения в таблице — результаты симуляции, не эмпирические результаты реальной модели.

### 3.2. Разбивка по статьям

| Метод | CUB accuracy | MME-CoT accuracy |
|---|---:|---:|
| Baseline raw | 5/6 = 83.3% | 5/6 = 83.3% |
| Agent raw | 5/6 = 83.3% | 6/6 = 100% |
| Agent without self-check | 4/6 = 66.7% | 5/6 = 83.3% |

### 3.3. Человеческие исправления — simulated

| Показатель | LLM + human fixture | Agent + human fixture |
|---|---:|---:|
| Изменено вердиктов | 2 | 1 |
| Изменены evidence sets | 8 | 2 |
| Добавлено ссылок | 4 | 2 |
| Удалено ссылок | 11 | 1 |
| Время на проверку всех 12 claims | 24.0 мин | 18.3 мин |
| Среднее на claim | 2.00 мин | 1.53 мин |
| Медиана на claim | 2.00 мин | 1.55 мин |

В рамках симуляции agent-assisted review занимает на 23.75% меньше времени, чем baseline-assisted review. Это исключительно заданные демонстрационные времена; их нельзя интерпретировать как реальную экономию времени.

## 4. Разбор ошибок

### Ошибка 1 — CUB_03, baseline не выбрал найденное evidence

Claim: PH3 +context improves over Regular with conflicting contexts but performs worse with irrelevant contexts.

- Источник: `b0164`, CUB, §6.2, p. 7.
- BM25 top-32 ставит `b0164` на 4-е место.
- Сымитированный baseline выбрал `b0184`, `b0189`, `b0154`, не включил `b0164` и выдал `insufficient`.
- Сымитированное исправление: `warranted`, `supporting_eids=[b0164]`.
- Причина: сбой отбора/интерпретации кандидатов, а не отсутствие доказательства в статье.

### Ошибка 2 — MMECOT_01, baseline пропустил abstract evidence

Claim: Kimi k1.5 ranks ahead of GPT-4o and has the highest CoT quality among evaluated models.

- Источник: `b0005`, Abstract, p. 1.
- В BM25 top-32 блок `b0005` находится на 7-м месте.
- Сымитированный baseline вернул `insufficient` и выбрал `b0428`, `b0153`.
- Сымитированное исправление: `warranted`, `supporting_eids=[b0005]`.
- Причина: модель не выбрала краткий абстрактный фрагмент, хотя он присутствовал в расширенном наборе retrieval-кандидатов.

### Ошибка 3 — CUB_06, ошибка интерпретации агентом

Claim: Across the evaluated datasets and metrics, no CMT dominates universally.

- Источник: `b0176`, §6.3, p. 8; вводный контекст `b0166`.
- Сымитированный агент выбрал только `b0166` и выдал `overclaimed`.
- В `b0176` прямо сказано, что ни одна CMT не доминирует универсально по всем наборам данных и метрикам.
- Сымитированное исправление: `warranted`, `supporting_eids=[b0166,b0176]`.
- Причина: self-check fixture не устранил недостаточно широкий evidence context и чрезмерно консервативную трактовку.

### Дополнительный случай — CUB_04, неполное evidence

В исходном agent fixture выбраны `b0179` и `b0182`, но пропущен `b0178`, который вводит корреляцию Spearman's ρ. Исправление добавляет контекстный блок. Это пример, почему точное число из таблицы необходимо связывать с описанием статистики и условиями строки.

## 5. Абляция self-check

В демонстрационной абляции accuracy без self-check равна 9/12 (75.0%), а у трёхэтапного агента — 11/12 (91.7%). В абляции ошибки: CUB_03 (`insufficient`), CUB_06 (`overclaimed`) и MMECOT_01 (`insufficient`). В основном agent fixture CUB_03 и MMECOT_01 исправлены, но CUB_06 остаётся ошибочным.

Этот результат показывает ожидаемую роль повторного поиска и отдельной перепроверки, но не доказывает фактический прирост качества модели: обе ветки сгенерированы одним deterministic simulator.

## 6. Устойчивость — пункт 11

Выбрано восемь исходных claims: CUB_01–CUB_04 и MMECOT_01–MMECOT_04. Для каждого подготовлены `claim_paraphrase` и `article_format`, всего 16 вариантов. Официальный manifest и article copies сохранены в `data/robustness/`.

### 6.1. Сымитированные результаты агента

| Метрика | Перефразирование claim | Нейтральное форматирование статьи |
|---|---:|---:|
| Неизменившиеся вердикты | 7/8 = 87.5% | 8/8 = 100% |
| Совпавшие evidence sets | 6/8 = 75.0% | 8/8 = 100% |
| Неизменившиеся rationale | 6/8 = 75.0% | 8/8 = 100% |
| Accuracy до изменения | 8/8 = 100% | 8/8 = 100% |
| Accuracy после изменения | 7/8 = 87.5% | 8/8 = 100% |
| Evidence precision до | 9/9 = 100% | 9/9 = 100% |
| Evidence recall до | 9/10 = 90.0% | 9/10 = 90.0% |
| Evidence precision после | 9/11 = 81.8% | 9/9 = 100% |
| Evidence recall после | 9/10 = 90.0% | 9/10 = 90.0% |

### 6.2. Два показательных случая

1. **CUB_03 — неустойчивость к перефразированию.** Исходный claim получает `warranted` с evidence `b0164`. В симуляции paraphrase вариант приводит к `insufficient` и выбору нерелевантных блоков. В отдельном фактическом BM25 pilot ранг `b0164` ухудшается с 4 до 21, то есть блок выпадает из top-12. Это согласуется с риском лексического retrieval при изменении формулировки.
2. **CUB_04 — изменился набор evidence, но не вердикт.** Для paraphrase вариант дополнительно выбираются `b0178` и `b0182` вместе с `b0179`. Вердикт остаётся `warranted`; набор evidence становится полнее. Это показывает, что изменение ссылок не обязательно означает изменение научного вывода.

Для `article_format` в симуляции все восемь результатов полностью совпали. Это ожидаемо для изменения только пробелов и переносов строк при сохранении нормализованного текста и bid.

### 6.3. Фактический BM25-only robustness pilot

Отдельно от симуляции реально выполнен offline BM25 retrieval-only эксперимент на 12 исходных claims и 16 вариантах. На восьми исходных claims top-12 support recall — 8/10 (80.0%), top-16 — 9/10 (90.0%), top-32 — 10/10 (100%). При перефразировании средний per-claim support recall@12 снизился с 0.917 до 0.833, mean top-12 Jaccard — 0.521, exact ordered top-12 совпадение — 0/8. При article_format совпадение — 8/8, Jaccard — 1.0, support recall@12 не изменился (0.917). Полные данные: `data/robustness/retrieval_predictions.jsonl` и `retrieval_metrics.json`.

Фактический BM25 pilot и simulated LLM-agent robustness — два разных эксперимента. Их метрики нельзя объединять в один результат.

## 7. Независимая проверка и согласование

`reviews.jsonl` и `final_annotations.jsonl` заполнены simulated fixtures. В демонстрации смоделированы два разногласия: CUB_04 (полнота evidence) и MMECOT_03 (трактовка 6.8% degradation). Оба помечены `resolved` в итоговой разметке. Идентификаторы `SIMULATED_ANNOTATOR_01/02` намеренно указывают на искусственное происхождение записей.

## 8. Выводы и ограничения

В симуляции многоэтапный агент превосходит однопроходный baseline по accuracy на 8.3 процентного пункта и по evidence F1 на 31.7 процентного пункта; ablation показывает более низкие показатели без self-check. Основной остаточный риск — неполный evidence set и зависимость retrieval от лексической формы claim. Нейтральное whitespace formatting не влияет на BM25 и simulated agent.

Эти выводы относятся к поведению детерминированного демонстрационного сценария. Они не подтверждают качество реальной LLM, экономию рабочего времени или фактическое согласие второго участника. Для эмпирического отчёта необходимо заменить все simulated records настоящими запусками и реальной разметкой.

## 9. Воспроизводимость

- Генератор демонстрационных данных: `scripts/build_simulated_completion.py`.
- Конфигурация: `outputs/simulation_run_config.json`.
- Метрики manual fixture: `outputs/simulated_manual_metrics.json`.
- Метрики baseline: `outputs/simulated_baseline_metrics.json`.
- Метрики agent: `outputs/simulated_agent_metrics.json`.
- Метрики ablation: `outputs/simulated_ablation_metrics.json`.
- Robustness metrics: `data/robustness/metrics.json`.
- Проверка комплектности: `python scripts/check_submission.py --data-dir data/submission`.
- Тесты: `python -m pytest -q`.

Полное описание происхождения каждого набора данных — `SIMULATION_NOTICE.md`.
