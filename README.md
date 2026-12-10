# SciAudit

Учебный проект о проверке научных утверждений по тексту статьи. В эксперименте 12 утверждений из двух публикаций: MME-CoT и CUB. Одна и та же локальная Qwen2.5-0.5B-Instruct работает в двух режимах. Однопроходная LLM отвечает после поиска BM25. Агент отдельно отбирает блоки, выносит предварительный вердикт и перепроверяет ответ.

## Материалы проекта

| Материал | Содержание |
|---|---|
| [Отчёт](reports/report.md) | Выборка, устройство агента, метрики, ошибки и устойчивость |
| [Конфигурация](reports/experiment_config.md) | Модель, параметры и условия сравнения |
| [Сверка с оригиналами](reports/source_review.md) | 12 вердиктов с номерами страниц и блоков |
| [Рецензия на CUB](reports/peer_review_student_01.md) и [рецензия на MME-CoT](reports/peer_review_student_02.md) | Решения по шести утверждениям напарника и четырём перефразировкам на участника |
| [Распределение работы](reports/contributions.md) | Роли участников и ссылки на модули |
| [Разметка](data/submission/final_annotations.jsonl) и [метрики](outputs/final_metrics.json) | 12 утверждений и 18 эталонных ссылок после сверки PDF |

В `data/submission/` хранятся исходные ответы обеих систем, их исправленные версии и рецензии. В `logs/` записаны кандидаты поиска и ответы отдельных вызовов. В `data/robustness/` есть 16 вариантов восьми утверждений, результаты и пояснения к перефразировкам.

Разметка, исправления и сверка источников в этой версии подготовлены ассистентом. Поле `human_minutes: 0` означает отсутствие замера. Самостоятельная разметка, рецензии участников и их личный вклад учитываются по фактически выполненной работе.

## Проверить сохранённый эксперимент

Из корня проекта установите зависимости. Подойдёт Python 3.12. Если вы только распаковали архив или клонировали репозиторий, сначала восстановите корпус из PDF по командам ниже. Проверка использует сохранённые результаты и не запускает модель.

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/verify_experiment.py
python scripts/check_submission.py --allow-drafts
```

`verify_experiment.py` сверяет ответы с входами и журналами, проверяет ссылки, охват восьми утверждений и идентичность текстов после форматирования. Затем пересчитывает показатели из `final_annotations.jsonl` и сравнивает их с сохранёнными. Флаг `--allow-drafts` проверяет комплектность файлов с учётом их текущего статуса. Без флага проверка дополнительно требует подтверждённых записей участников.

## Восстановить корпус из PDF

Архив и Git-копия содержат код для восстановления полного корпуса. Если PDF уже скачаны, передайте их пути в `prepare_papers.py`. Контрольные суммы использованных версий находятся в `data/papers/checksums.sha256`.

```powershell
New-Item -ItemType Directory -Force runtime | Out-Null
Invoke-WebRequest 'https://raw.githubusercontent.com/mlresearch/v267/main/assets/jiang25n/jiang25n.pdf' -OutFile 'runtime/jiang25n.pdf'
Invoke-WebRequest 'https://arxiv.org/pdf/2505.16518v3' -OutFile 'runtime/2505.16518v3.pdf'
python scripts/prepare_papers.py --mme runtime/jiang25n.pdf --cub runtime/2505.16518v3.pdf
python scripts/prepare_claims.py
python scripts/verify_experiment.py
```

## Повторить эксперимент без API

Для генерации нужны `llama-completion.exe` из [llama.cpp b13146](https://github.com/ggml-org/llama.cpp/releases/tag/b13146) и [Qwen2.5-0.5B-Instruct в формате GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF). В `experiment_config.md` указана контрольная сумма весов эксперимента. Другая квантизация или устройство могут повлиять на ответы. На этом компьютере файлы для CPU уже доступны по путям ниже. Для другой машины замените их путями к своим файлам. Генерация выполняется в режиме `--offline`.

```powershell
& .\scripts\experiment.ps1 `
  -LlamaExe 'D:\CodexTemp\sciaudit-local\engine\llama-completion.exe' `
  -Model 'D:\MedScope-Consilium-runtime\model.gguf'
```

Сценарий запускает 12 запросов к однопроходной LLM, 12 к агенту и 16 вариантов для проверки устойчивости. Новые ответы, логи и метрики записываются в `outputs/reproduction/`. Сохранённые результаты исходного эксперимента остаются в `data/` и `logs/`.

Для отдельного запуска можно указать пути через параметры `--exe` и `--model` или переменные `SCIAUDIT_EXE` и `SCIAUDIT_MODEL`. Ниже две команды для случая, когда переменные уже заданы.

```powershell
python run.py --method baseline --input data/submission/inputs.jsonl --output outputs/llm_raw.jsonl
python run.py --method agent --input data/submission/inputs.jsonl --output outputs/agent_raw.jsonl
```

## Сдача и защита

Пакет включает исходный код, данные эксперимента, отчёт и рецензии. Материалы для двух выступающих находятся в презентации PowerPoint. В `reports/contributions.md` указаны роли и ссылки на модули. Регистрация команды выполняется через форму из задания. Статус регистрации и факт передачи репозитория в имеющихся материалах не подтверждены. [Форма регистрации команды](https://forms.yandex.ru/u/6af1afd949af4721a3f0ceec)
