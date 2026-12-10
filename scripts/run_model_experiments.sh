#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${SCIAUDIT_MODEL:-}" ]]; then
  echo "ERROR: SCIAUDIT_MODEL is not set. Configure an OpenAI-compatible model endpoint first." >&2
  exit 2
fi

python run.py --method baseline --input data/submission/inputs.jsonl --output data/submission/llm_raw.jsonl
python run.py --method agent --input data/submission/inputs.jsonl --output data/submission/agent_raw.jsonl
python run.py --method agent_no_selfcheck --input data/submission/inputs.jsonl --output data/submission/agent_no_selfcheck_raw.jsonl
python run.py --method agent --input data/robustness/inputs.jsonl --output data/robustness/predictions.jsonl

python scripts/validate.py --kind prediction --path data/submission/llm_raw.jsonl --inputs data/submission/inputs.jsonl
python scripts/validate.py --kind prediction --path data/submission/agent_raw.jsonl --inputs data/submission/inputs.jsonl
python scripts/validate.py --kind prediction --path data/submission/agent_no_selfcheck_raw.jsonl --inputs data/submission/inputs.jsonl
python scripts/validate.py --kind prediction --path data/robustness/predictions.jsonl --inputs data/robustness/inputs.jsonl

echo "Model runs completed. Human corrections, reviews, final annotations and manifest checks are still required before scoring."
