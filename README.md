# SciAudit · проверка утверждений по научным статьям

Проект на Python проверяет утверждения из MME-CoT и CUB локальной языковой моделью. На каждую статью приходится шесть утверждений. Все запуски модели идут через `llama.cpp` на компьютере, без API, сервера и ключей.

## Что открыть сначала

- `reports/report.md` — результаты эксперимента, разбор ошибок и ограничения.
- `reports/review_student_01.md` — шесть утверждений из MME-CoT с доказательствами и предложенными исправлениями.
- `reports/review_student_02.md` — такой же набор для шести утверждений из CUB.
- `reports/robustness_review.md` — восемь пар для проверки смысла перефразировок по пункту 11.
- `reports/source_review.md` — повторная сверка всех 12 утверждений с оригинальными PDF, проведённая ассистентом. Записи сохранены в `data/submission/reviews.jsonl`.
- `data/submission/manual.jsonl`, `*_corrected.jsonl` и `final_annotations.jsonl` — по 12 черновых записей для сверки участниками.
- `data/submission/llm_raw.jsonl`, `data/submission/agent_raw.jsonl`, `data/robustness/predictions.jsonl` — результаты фактических локальных прогонов. `logs/` содержит кандидатов поиска, промежуточные ответы и параметры.

Черновики разметки подготовлены с помощью ИИ. Для сдачи зафиксируйте самостоятельную разметку, проверку напарником и реальное время проверки. Затем пересчитайте метрики по согласованному `final_annotations.jsonl`. Значение `human_minutes: 0` в черновике обозначает отсутствие замера.

## Воспроизвести на Windows

Из корня проекта установите зависимости и соберите машиночитаемые статьи. Используйте исходные версии PDF. `data/papers/checksums.sha256` содержит контрольные суммы файлов, использованных в эксперименте. Если PDF уже скачаны, передайте пути к ним сразу.

```powershell
python -m pip install -r requirements.txt
New-Item -ItemType Directory -Force runtime | Out-Null
Invoke-WebRequest 'https://raw.githubusercontent.com/mlresearch/v267/main/assets/jiang25n/jiang25n.pdf' -OutFile 'runtime/jiang25n.pdf'
Invoke-WebRequest 'https://arxiv.org/pdf/2505.16518v3' -OutFile 'runtime/2505.16518v3.pdf'
python scripts/prepare_papers.py --mme runtime/jiang25n.pdf --cub runtime/2505.16518v3.pdf
python scripts/prepare_claims.py
```

Для локальной генерации нужны `llama-completion.exe` из [сборки llama.cpp b13146](https://github.com/ggml-org/llama.cpp/releases/tag/b13146) и веса [Qwen2.5-0.5B-Instruct в формате GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF). Версия и SHA-256 использованных локальных весов видны в `reports/experiment_config.md`. Если используете другую квантизацию, ответы могут отличаться. На компьютере, где выполнен этот эксперимент, оба файла уже есть. Вариант ниже использует CPU. Для Vulkan можно задать `GGML_VK_VISIBLE_DEVICES` по выводу `llama-completion.exe --list-devices` и добавить `-GpuLayers 99`.

```powershell
& .\scripts\experiment.ps1 `
  -LlamaExe 'D:\CodexTemp\sciaudit-local\engine\llama-completion.exe' `
  -Model 'D:\MedScope-Consilium-runtime\model.gguf'
```

Если PowerShell блокирует запуск локального сценария, доступны отдельные команды Python. После определения путей команды работают автономно.

```powershell
$env:SCIAUDIT_EXE = 'D:\CodexTemp\sciaudit-local\engine\llama-completion.exe'
$env:SCIAUDIT_MODEL = 'D:\MedScope-Consilium-runtime\model.gguf'
python run.py --method baseline --input data/submission/inputs.jsonl --output outputs/llm_raw.jsonl
python run.py --method agent --input data/submission/inputs.jsonl --output outputs/agent_raw.jsonl
python run.py --method agent --input data/robustness/inputs.jsonl --output outputs/robustness_predictions.jsonl
```

Отдельные прогоны записываются в `outputs/`, чтобы результаты эксперимента оставались доступны. `scripts/build_review.py` обновляет карточки и метрики по сохранённым ответам. `scripts/prepare_submission_drafts.py` собирает из них черновики и сохраняет записи, которые уже обработали участники. Проверка с `--allow-drafts` проверяет комплектность и формат черновиков. Проверка без этого флага требует подтверждения участниками.

```powershell
python -m unittest discover -s tests -v
python scripts/validate.py --kind paper --path data/papers/SYNTH_P01.json
python scripts/validate.py --kind input --path data/submission/inputs.jsonl
python scripts/validate.py --kind prediction --path data/submission/agent_raw.jsonl --inputs data/submission/inputs.jsonl
python scripts/check_submission.py --allow-drafts
python scripts/score.py --gold data/assisted/reference_annotations.jsonl --pred data/submission/agent_raw.jsonl
```
