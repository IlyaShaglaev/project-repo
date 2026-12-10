#!/usr/bin/env python3
"""Attach explicit simulation provenance and create a checksum inventory."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def dump(path, obj):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

provenance = {
    'simulation_mode': True,
    'generator': 'scripts/build_simulated_completion.py',
    'model_id': 'SIMULATED-LLM-EMULATOR-v1',
    'human_annotations_and_times': 'simulated',
    'peer_reviews': 'simulated',
    'note': 'Demonstration fixture only; not real model inference or student annotation.'
}
for path in [
    'outputs/simulated_manual_metrics.json',
    'outputs/simulated_baseline_metrics.json',
    'outputs/simulated_agent_metrics.json',
    'outputs/simulated_ablation_metrics.json',
    'data/robustness/metrics.json',
]:
    data = load(path)
    data['provenance'] = provenance
    dump(path, data)

summary = {
    'provenance': {'simulation_mode': True, 'generator': 'scripts/build_simulated_completion.py', 'seed': 20261210},
    'manual': load('outputs/simulated_manual_metrics.json'),
    'baseline': load('outputs/simulated_baseline_metrics.json'),
    'agent': load('outputs/simulated_agent_metrics.json'),
    'agent_no_selfcheck': load('outputs/simulated_ablation_metrics.json'),
    'robustness': load('data/robustness/metrics.json'),
}
dump('outputs/simulated_experiment_metrics.json', summary)

included = [
    'data/submission/manual.jsonl','data/submission/llm_raw.jsonl','data/submission/llm_corrected.jsonl',
    'data/submission/agent_raw.jsonl','data/submission/agent_corrected.jsonl','data/submission/agent_no_selfcheck_raw.jsonl',
    'data/submission/reviews.jsonl','data/submission/final_annotations.jsonl','data/robustness/predictions.jsonl',
    'data/robustness/manifest.jsonl','data/robustness/metrics.json','outputs/simulated_manual_metrics.json',
    'outputs/simulated_baseline_metrics.json',
    'outputs/simulated_agent_metrics.json','outputs/simulated_ablation_metrics.json','outputs/simulated_experiment_metrics.json',
    'outputs/simulation_run_config.json','reports/report.md','reports/error_analysis.md','reports/robustness_results.md',
    'reports/checklist.md','reports/annotation_experiment.md','reports/project_audit.md','reports/contributions.md','README.md','SIMULATION_NOTICE.md','data/submission/PROVENANCE.md'
]
for directory in ['logs/llm_raw','logs/agent_raw','logs/agent_no_selfcheck_raw','logs/predictions']:
    included.extend(str(p.relative_to(ROOT)) for p in sorted((ROOT / directory).glob('*.json')))
files = [{'path': path, 'sha256': sha(path), 'bytes': (ROOT / path).stat().st_size} for path in included]
manifest = {
    'simulation_mode': True,
    'generator': 'scripts/build_simulated_completion.py',
    'finalizer': 'scripts/finalize_simulated_metrics.py',
    'seed': 20261210,
    'model_id': 'SIMULATED-LLM-EMULATOR-v1',
    'base_url': 'simulation://offline-deterministic',
    'counts': {
        'source_claims': 12, 'manual_annotations': 12, 'baseline_raw': 12, 'baseline_corrected': 12,
        'agent_raw': 12, 'agent_corrected': 12, 'agent_no_selfcheck': 12,
        'reviews': 12, 'final_annotations': 12, 'robustness_variants': 16, 'run_traces': len(files) - len(included) + len([p for p in files if p['path'].startswith('logs/')])
    },
    'provenance': 'All model responses, human annotations/corrections, peer-review decisions, final adjudications, review minutes and agent robustness predictions are deterministic simulated fixtures. The offline BM25 retrieval-only pilot is a separate local computation based on the provided paper corpora.',
    'files': files,
}
# Exact log count is more useful than deriving it from the inventory length.
manifest['counts']['run_traces'] = sum(1 for x in files if x['path'].startswith('logs/'))
dump('data/simulation/simulation_manifest.json', manifest)
print(f"Finalized simulated metrics and checksum inventory ({len(files)} files; {manifest['counts']['run_traces']} traces).")
