import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_review import evaluate_robustness, normalize_whitespace
from scripts.score import score
from src.paper_loader import load_paper
from src.validation import ROOT, check_eids, index, read_jsonl, validate


def read_index(path, field="instance_id"):
    return index(read_jsonl(path), field)


def verify_variants(inputs, variants, manifest):
    if index(manifest, "variant_instance_id").keys() != variants.keys():
        raise ValueError("Manifest and variant inputs must contain the same variants")
    by_source = {}
    for row in manifest:
        base = inputs[row["source_instance_id"]]
        variant = variants[row["variant_instance_id"]]
        original, transformed = load_paper(base), load_paper(variant)
        mode = row["transformation"]
        if base["instance_id"] == variant["instance_id"] or base["paper_id"] != variant["paper_id"]:
            raise ValueError(f"Unexpected ID or paper for {variant['instance_id']}")
        if mode == "article_format":
            valid = (base["claim"] == variant["claim"] and base["article_path"] != variant["article_path"]
                     and original != transformed and normalize_whitespace(original) == normalize_whitespace(transformed))
        else:
            valid = (mode == "claim_paraphrase" and base["article_path"] == variant["article_path"]
                     and base["claim"]["text"] != variant["claim"]["text"])
        modes = by_source.setdefault(base["instance_id"], set())
        if not valid or mode in modes:
            raise ValueError(f"Invalid or repeated transformation for {variant['instance_id']}")
        modes.add(mode)
    if len(by_source) < 8 or any(modes != {"article_format", "claim_paraphrase"} for modes in by_source.values()):
        raise ValueError("Expected both transformations for at least eight source claims")
    return len(by_source)


def verify_batch(name, inputs, prediction_path, log_path):
    predictions = read_index(prediction_path)
    logs = read_index(log_path)
    if inputs.keys() != predictions.keys() or inputs.keys() != logs.keys():
        raise ValueError(f"{name}: inputs, answers and logs must cover exactly the same IDs")
    expected_calls = {"baseline"} if name == "baseline" else {"verification", "self_check"}
    settings = []
    for key, row in inputs.items():
        result = predictions[key]
        trace = logs[key]
        paper = load_paper(row)
        validate("prediction", result)
        check_eids(result, paper)
        expected_method = "baseline" if name == "baseline" else "agent"
        allowed = trace["context_bids"]
        if set(allowed) - {block["bid"] for block in paper["blocks"]}:
            raise ValueError(f"Unknown block ID in context for {key}")
        check_eids(result, paper, allowed=allowed)
        if ("technical_error" in trace or trace["paper_id"] != paper["paper_id"] or trace["method"] != expected_method
                or set(trace["calls"]) != expected_calls or trace["settings"]["offline"] is not True):
            raise ValueError(f"Invalid or incomplete trace for {key}")
        settings.append((trace["settings"], trace["context_budget_bytes"]))
    print(f"{name}: {len(predictions)}/{len(inputs)} answers, {len(expected_calls) * len(inputs)} local calls")
    return predictions, settings


def main():
    parser = argparse.ArgumentParser(description="Verify the saved SciAudit experiment and recalculate its metrics")
    parser.add_argument("--reproduction", type=Path, help="Use the three fresh batches and logs from experiment.ps1")
    args = parser.parse_args()
    sub, robust = ROOT / "data/submission", ROOT / "data/robustness"
    inputs = read_index(sub / "inputs.jsonl")
    variants = read_index(robust / "inputs.jsonl")
    manifest = read_jsonl(robust / "manifest.jsonl")
    reference = read_index(sub / "final_annotations.jsonl")
    if inputs.keys() != reference.keys() or not inputs:
        raise ValueError("Final reference must cover every original claim")
    for key, row in reference.items():
        validate("annotation", row)
        if row["method"] != "final":
            raise ValueError(f"Invalid reference method for {key}")
        check_eids(row, load_paper(inputs[key]), "supporting_eids")
    source_count = verify_variants(inputs, variants, manifest)
    print(f"Robustness inputs: {source_count} claims, {len(variants)} transformations")

    groups = {"baseline": (inputs, sub / "llm_raw.jsonl"), "agent": (inputs, sub / "agent_raw.jsonl"),
              "robustness": (variants, robust / "predictions.jsonl")}
    results, settings = {}, []
    for name, (batch, saved_path) in groups.items():
        if args.reproduction:
            prediction_path = args.reproduction / f"{name}.jsonl"
            log_path = args.reproduction / f"{name}.log.jsonl"
        else:
            prediction_path = saved_path
            log_path = ROOT / "logs" / f"{name}.jsonl"
        results[name], batch_settings = verify_batch(name, batch, prediction_path, log_path)
        settings.extend(batch_settings)
    if any(item != settings[0] for item in settings):
        raise ValueError("The three series used different recorded settings")
    calculated = {"scores": {name: score(reference, results[name]) for name in ("baseline", "agent")},
                  "robustness": evaluate_robustness(results["agent"], results["robustness"], manifest, reference)}
    if args.reproduction:
        destination = args.reproduction / "metrics.json"
        destination.write_text(json.dumps(calculated, indent=2) + "\n", encoding="utf-8")
    else:
        recorded = json.loads((ROOT / "outputs/final_metrics.json").read_text(encoding="utf-8"))
        if any(recorded[key] != value for key, value in calculated.items()):
            raise ValueError("Recorded metrics differ from the saved predictions or current reference")
    for name, row in calculated["scores"].items():
        print(name, ", ".join(f"{key}={row[key]['n']}/{row[key]['d']}"
                               for key in ("accuracy", "evidence_precision_micro", "evidence_recall_micro")))
    for mode, row in calculated["robustness"].items():
        print(mode, ", ".join(f"{key}={row[key]['n']}/{row[key]['d']}"
                               for key in ("unchanged_verdict", "unchanged_evidence", "original_accuracy", "variant_accuracy")))


if __name__ == "__main__":
    main()
