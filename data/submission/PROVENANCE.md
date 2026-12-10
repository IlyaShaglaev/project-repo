# Provenance of populated submission JSONL

The JSONL files in this directory are schema-valid **simulated demonstration fixtures**. Rows in `manual.jsonl`, `llm_corrected.jsonl`, `agent_corrected.jsonl` and `final_annotations.jsonl` use `SIMULATED_ANNOTATOR_*` IDs. The matching `reviews.jsonl` uses `SIMULATED_ANNOTATOR_*` reviewer IDs. Raw prediction files are linked to run traces under `logs/`, each of which has `simulation_mode: true` and a synthetic model URI.

The `assistant_reference_annotations.jsonl` file is a separate provisional, source-grounded reference aid. It is not a student's manual annotation. No row in this directory should be interpreted as actual human annotation, actual model inference, actual peer review, or measured review time. See repository-root `SIMULATION_NOTICE.md`.
