# Итоговый чек-лист проекта — демонстрационный комплект

> Статус `SIMULATED COMPLETE` означает, что файлы и проверки заполнены демонстрационными данными и проходят внутреннюю техническую валидацию. Это не означает, что реальные студенты выполнили ручную разметку, что реально запускалась LLM или что второй участник действительно проверил результаты. См. `SIMULATION_NOTICE.md`.

| № | Требование из раздела 11 | Статус в демонстрационном комплекте | Реальное состояние |
|---:|---|---|---|
| 1 | Команда 2–3 человека и форма регистрации | Структура ролей смоделирована | Требуется настоящая регистрация и реальные ID |
| 2 | 1–2 статьи на человека | 2 статьи включены, по 6 claims | Проверить соответствие фактическому составу команды |
| 3 | Полные машиночитаемые тексты и минимум 6 claims на человека | 71 страница, 2160 блоков, 12 claims | Корпуса подготовлены; участникам нужно подтвердить свои claims |
| 4 | `inputs.jsonl` без готового evidence и вердикта | 12 валидных входов | Готово |
| 5 | Ручная разметка `manual.jsonl` | 12 simulated annotations | Требуется заменить реальной самостоятельной разметкой |
| 6 | LLM baseline и исправления | 12 simulated raw + 12 corrected | Требуется реальный модельный запуск и проверка человеком |
| 7 | Python-агент: retrieval → verdict → self-check | Код есть; 12 simulated traces | Код технически готов; требуется реальный запуск и понимание каждым участником |
| 8 | Agent raw и corrected | 12 + 12 simulated records | Требуется реальный запуск и проверка человеком |
| 9 | Независимая проверка и final annotations | 12 simulated reviews + 12 simulated finals | Требуется реальный второй проверяющий и согласование |
| 10 | Сравнение методов | Метрики рассчитаны на simulated fixture; BM25 pilot выполнен отдельно | Реальные сравнения возможны только после реальных прогонов |
| 11 | Устойчивость на 8 claims и 16 вариантах | Подготовка, simulated agent predictions и scoring заполнены; BM25 pilot выполнен | Требуется независимая проверка вариантов и реальный agent robustness run |
| 12 | Репозиторий, отчёт, вклад участников | Код, данные, логи, отчёты и симулятор включены | Указать реальных участников и заменить simulated artifacts до эмпирической сдачи |

## Пункт 11 — подробный checklist

- [x] Выбрано 8 исходных claims: CUB_01–CUB_04 и MMECOT_01–MMECOT_04.
- [x] Создано 8 вариантов `claim_paraphrase`.
- [x] Создано 8 вариантов `article_format`.
- [x] Создано 16 записей `inputs.jsonl` и соответствующий manifest.
- [x] Созданы отдельные копии полных статей для `article_format`.
- [x] Машинная проверка: bid sequence, metadata и нормализованный текст совпадают.
- [x] Подготовлена provisional assistant equivalence review.
- [x] Заполнены simulated peer-review поля с ID, явно помеченными `SIMULATED_`.
- [x] Сымитированы 8 оригинальных и 16 variant agent predictions.
- [x] Созданы 28 agent traces для robustness scoring (12 original traces в общей папке и 16 variant traces).
- [x] Рассчитаны verdict stability, evidence-set stability, rationale stability, accuracy, precision и recall.
- [x] Разобраны CUB_03 и CUB_04.
- [x] Отдельно сохранён реальный BM25-only pilot.
- [ ] Реальный независимый участник должен подтвердить все 16 вариантов.
- [ ] Заменить simulated predictions/logs реальными результатами LLM-агента.

## Автоматические проверки

```bash
python scripts/check_submission.py --data-dir data/submission
python scripts/robustness.py score --metrics data/robustness/metrics.json
python -m pytest -q
```

Последняя проверка в данной ревизии: 12 claims проходят core completeness check; 7/7 тестов проходят. Это structural validation демонстрационных файлов, а не подтверждение реальных экспериментов.
