#!/usr/bin/env bash
set -euo pipefail
python scripts/build_simulated_completion.py
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/manual.jsonl --inputs data/submission/inputs.jsonl > outputs/simulated_manual_metrics.json
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/llm_raw.jsonl --inputs data/submission/inputs.jsonl --corrected data/submission/llm_corrected.jsonl > outputs/simulated_baseline_metrics.json
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/agent_raw.jsonl --inputs data/submission/inputs.jsonl --corrected data/submission/agent_corrected.jsonl > outputs/simulated_agent_metrics.json
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/agent_no_selfcheck_raw.jsonl --inputs data/submission/inputs.jsonl > outputs/simulated_ablation_metrics.json
python scripts/robustness.py score --metrics data/robustness/metrics.json
python scripts/finalize_simulated_metrics.py
python scripts/check_submission.py --data-dir data/submission
python -m pytest -q
