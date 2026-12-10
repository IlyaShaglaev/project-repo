"""Prepare and score the two required robustness transformations."""
import argparse
import hashlib
import json
import re
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.validation import check_refs, keyed, rows, schema
from src.paper_loader import read_paper
from score import ratio

DIR = Path("data/robustness")
TRANSFORMATIONS = ("claim_paraphrase", "article_format")


def normalized(text):
    return " ".join(str(text).split())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_jsonl(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in data)
    if path.exists() and path.stat().st_size:
        if rows(path) != data:
            raise ValueError(f"{path} contains prior work; preserve it and use a fresh copy.")
        return
    path.write_text(payload, encoding="utf-8")


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.stat().st_size:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing != data:
            raise ValueError(f"{path} contains prior work; preserve it and use a fresh copy.")
        return
    path.write_text(payload, encoding="utf-8")


def neutral_format(text):
    """Change whitespace only; normalized text remains exactly the same."""
    return re.sub(r" +", "  ", str(text)).replace("\n", "\n\n")


def prepare():
    base = keyed(rows("data/submission/inputs.jsonl"))
    proposals = rows(DIR / "paraphrases_draft.jsonl")
    proposal_ids = [p.get("source_instance_id") for p in proposals]
    if len(set(proposal_ids)) != len(proposal_ids):
        raise ValueError("Repeated source_instance_id in paraphrases_draft.jsonl")
    if len(proposals) < 8:
        raise ValueError("Need at least eight distinct source claims")
    if set(proposal_ids) - set(base):
        raise ValueError("Paraphrase draft references unknown source claims")
    if any(not isinstance(p.get("text"), str) or not p["text"].strip() for p in proposals):
        raise ValueError("Every paraphrase must contain non-empty claim text")

    variants, manifest = [], []
    formatted_cache = {}

    for proposal in proposals:
        source_id = proposal["source_instance_id"]
        original = base[source_id]
        for transformation in TRANSFORMATIONS:
            row = deepcopy(original)
            row["instance_id"] = f"{source_id}_{transformation}"
            entry = {
                "source_instance_id": source_id,
                "variant_instance_id": row["instance_id"],
                "transformation": transformation,
                "semantic_equivalence_checked": False,
                "checked_by": None,
                "source_claim": original["claim"]["text"],
                "variant_claim": original["claim"]["text"],
            }

            if transformation == "claim_paraphrase":
                row["claim"]["text"] = proposal["text"]
                entry["variant_claim"] = proposal["text"]
                entry["source_article_sha256"] = digest(original["article_path"])
            else:
                paper_path = original["article_path"]
                if paper_path not in formatted_cache:
                    article = json.loads(Path(paper_path).read_text(encoding="utf-8"))
                    formatted = deepcopy(article)
                    for block in formatted["blocks"]:
                        block["text"] = neutral_format(block["text"])

                    original_ids = [b["bid"] for b in article["blocks"]]
                    formatted_ids = [b["bid"] for b in formatted["blocks"]]
                    if original_ids != formatted_ids:
                        raise ValueError("article_format changed block IDs or their order")
                    for before, after in zip(article["blocks"], formatted["blocks"]):
                        if normalized(before["text"]) != normalized(after["text"]):
                            raise ValueError(
                                f"article_format changed normalized text in {before['bid']}"
                            )
                    target = DIR / "papers" / f"{original['paper_id']}.json"
                    write_json(target, formatted)
                    formatted_cache[paper_path] = {
                        "path": target.as_posix(),
                        "source_sha256": digest(paper_path),
                        "variant_sha256": digest(target),
                        "block_count": len(formatted["blocks"]),
                        "bid_sequence_preserved": True,
                        "normalized_text_equal": True,
                    }

                info = formatted_cache[paper_path]
                row["article_path"] = info["path"]
                entry.update(info)
                entry["source_article_path"] = paper_path
                entry["variant_article_path"] = info["path"]

            schema("input", row)
            variants.append(row)
            manifest.append(entry)

    if len({m["source_instance_id"] for m in manifest}) < 8:
        raise ValueError("Robustness manifest must cover at least eight original claims")
    if len(variants) != 2 * len(proposals):
        raise ValueError("Unexpected robustness variant count")

    write_jsonl(DIR / "inputs.jsonl", variants)

    manifest_path = DIR / "manifest.jsonl"
    if manifest_path.exists() and manifest_path.stat().st_size:
        previous = {
            row["variant_instance_id"]: row
            for row in rows(manifest_path)
        }
        if set(previous) != {row["variant_instance_id"] for row in manifest}:
            raise ValueError("Existing manifest covers a different set of variants")
        for row in manifest:
            old = previous[row["variant_instance_id"]]
            if (
                old["source_instance_id"] != row["source_instance_id"]
                or old["transformation"] != row["transformation"]
            ):
                raise ValueError("Existing manifest mapping conflicts with new variants")
            # Preserve the independent review fields and any audit metadata.
            for key, value in old.items():
                row.setdefault(key, value)
            row["semantic_equivalence_checked"] = old.get(
                "semantic_equivalence_checked", False
            )
            row["checked_by"] = old.get("checked_by")
    write_jsonl(manifest_path, manifest)
    print(
        f"Prepared {len(proposals)} source claims, {len(variants)} variants "
        f"({len(proposals)} per transformation). Human equivalence checks remain pending."
    )


def verify_manifest_inputs(manifest, original_inputs, variant_inputs):
    for item in manifest:
        source_id = item["source_instance_id"]
        variant_id = item["variant_instance_id"]
        original = original_inputs[source_id]
        variant = variant_inputs[variant_id]
        if original["claim"]["text"] != item["source_claim"]:
            raise ValueError(f"{source_id}: source claim differs from manifest")
        if variant["claim"]["text"] != item["variant_claim"]:
            raise ValueError(f"{variant_id}: variant claim differs from manifest")

        source_path = original["article_path"]
        if item["transformation"] == "claim_paraphrase":
            if variant["article_path"] != source_path:
                raise ValueError(f"{variant_id}: claim paraphrase must keep the original article")
            if item.get("source_article_sha256") != digest(source_path):
                raise ValueError(f"{variant_id}: source article hash mismatch")
        elif item["transformation"] == "article_format":
            variant_path = variant["article_path"]
            if variant["claim"]["text"] != original["claim"]["text"]:
                raise ValueError(f"{variant_id}: article_format must keep the original claim")
            if item.get("source_article_path") != source_path:
                raise ValueError(f"{variant_id}: wrong source article path")
            if item.get("variant_article_path") != variant_path:
                raise ValueError(f"{variant_id}: wrong formatted article path")
            if item.get("source_sha256") != digest(source_path):
                raise ValueError(f"{variant_id}: source article hash mismatch")
            if item.get("variant_sha256") != digest(variant_path):
                raise ValueError(f"{variant_id}: formatted article hash mismatch")

            before = json.loads(Path(source_path).read_text(encoding="utf-8"))
            after = json.loads(Path(variant_path).read_text(encoding="utf-8"))
            if [b["bid"] for b in before["blocks"]] != [b["bid"] for b in after["blocks"]]:
                raise ValueError(f"{variant_id}: block IDs or order changed")
            for old_block, new_block in zip(before["blocks"], after["blocks"]):
                old_meta = {k: v for k, v in old_block.items() if k != "text"}
                new_meta = {k: v for k, v in new_block.items() if k != "text"}
                if old_meta != new_meta or normalized(old_block["text"]) != normalized(new_block["text"]):
                    raise ValueError(f"{variant_id}: article content or block metadata changed")


def evidence_counts(prediction, gold):
    predicted = set(prediction["predicted_eids"])
    supporting = set(gold["supporting_eids"])
    return {
        "tp": len(predicted & supporting),
        "fp": len(predicted - supporting),
        "fn": len(supporting - predicted),
    }


def aggregate_evidence(rows_for_metric):
    tp = sum(row["tp"] for row in rows_for_metric)
    fp = sum(row["fp"] for row in rows_for_metric)
    fn = sum(row["fn"] for row in rows_for_metric)
    return {
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


RUNTIME_CONFIG_FIELDS = (
    "method",
    "model",
    "base_url",
    "baseline_budget_chars",
    "baseline_max_blocks",
    "agent_verification_budget_chars",
    "agent_verification_max_blocks",
    "agent_self_check_additional_budget_chars",
    "agent_self_check_additional_max_blocks",
    "temperature",
    "max_tokens",
    "response_format",
    "code_sha256",
)


def load_traces(directory):
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Missing run log directory: {directory}")
    traces = {}
    for path in sorted(directory.glob("*.json")):
        trace = json.loads(path.read_text(encoding="utf-8"))
        instance_id = trace.get("instance_id")
        if not instance_id or instance_id in traces:
            raise ValueError(f"Missing or duplicate instance_id in {path}")
        traces[instance_id] = trace
    if not traces:
        raise ValueError(f"No per-claim run logs found in {directory}")
    return traces


def evaluate(
    original_path,
    variants_path,
    gold_path,
    manual_path="data/submission/manual.jsonl",
    original_logs="logs/agent_raw",
    variant_logs="logs/predictions",
    metrics_path=None,
):
    original_rows = rows(original_path)
    variant_rows = rows(variants_path)
    gold_rows = rows(gold_path)
    manual_rows = rows(manual_path)
    original = keyed(original_rows)
    variants = keyed(variant_rows)
    gold = keyed(gold_rows)
    manual = keyed(manual_rows)
    manifest = rows(DIR / "manifest.jsonl")
    original_inputs = keyed(rows("data/submission/inputs.jsonl"))
    variant_inputs = keyed(rows(DIR / "inputs.jsonl"))
    original_traces = load_traces(original_logs)
    variant_traces = load_traces(variant_logs)

    verify_manifest_inputs(manifest, original_inputs, variant_inputs)

    for row in original_rows + variant_rows:
        schema("prediction", row)
    for row in gold_rows + manual_rows:
        schema("annotation", row)

    paper_cache = {}

    def validate_refs(record, input_rows):
        input_row = input_rows[record["instance_id"]]
        article_path = input_row["article_path"]
        if article_path not in paper_cache:
            paper_cache[article_path] = read_paper(Path(article_path).read_bytes())
        check_refs(record, paper_cache[article_path])

    for row in original_rows:
        validate_refs(row, original_inputs)
    for row in variant_rows:
        validate_refs(row, variant_inputs)
    for row in gold_rows + manual_rows:
        validate_refs(row, original_inputs)

    sources = {m["source_instance_id"] for m in manifest}
    expected_variants = {m["variant_instance_id"] for m in manifest}
    if len(sources) < 8:
        raise ValueError("Need at least eight original claims")
    if (
        not sources.issubset(set(original))
        or not sources.issubset(set(gold))
        or not sources.issubset(set(manual))
    ):
        raise ValueError("Manual annotations, original predictions, or final annotations do not cover all source claims")
    if set(variants) != expected_variants or len(manifest) != len(expected_variants):
        raise ValueError("Variant predictions do not match the manifest")
    if not sources.issubset(set(original_traces)) or not expected_variants.issubset(set(variant_traces)):
        raise ValueError("Original or variant run logs do not cover all required instance IDs")
    if any(m.get("transformation") not in TRANSFORMATIONS for m in manifest):
        raise ValueError("Unknown transformation in manifest")
    if any(not m.get("semantic_equivalence_checked") or not m.get("checked_by") for m in manifest):
        raise ValueError("Independent equivalence check pending")

    participant_ids = {row["annotator_id"] for row in manual.values()}
    reviewers = set()
    for item in manifest:
        source_id = item["source_instance_id"]
        reviewer_id = item["checked_by"]
        if reviewer_id not in participant_ids:
            raise ValueError(f"{reviewer_id}: equivalence checker is not a recorded participant")
        if reviewer_id == manual[source_id]["annotator_id"]:
            raise ValueError(f"{source_id}: equivalence checker must differ from the claim author")
        reviewers.add(reviewer_id)

    traces = [original_traces[key] for key in sources]
    traces.extend(variant_traces[key] for key in expected_variants)
    runtime_configs = []
    for trace in traces:
        config = {field: trace.get(field) for field in RUNTIME_CONFIG_FIELDS}
        calls = trace.get("calls", [])
        config["llm_call_count"] = len(calls)
        config["call_models"] = [call.get("model") for call in calls]
        runtime_configs.append(config)
    if any(config["method"] != "agent" for config in runtime_configs):
        raise ValueError("Robustness runs must use the main agent method")
    if any(
        not config["code_sha256"]
        or not config["model"]
        or config["llm_call_count"] != 3
        or any(not model for model in config["call_models"])
        for config in runtime_configs
    ):
        raise ValueError("Run logs are missing the agent fingerprint, model, or three LLM-call records")
    if any(config != runtime_configs[0] for config in runtime_configs[1:]):
        raise ValueError("Original and variant runs used different agent versions or settings")

    groups = {}
    per_case = []
    for item in manifest:
        source_id = item["source_instance_id"]
        variant_id = item["variant_instance_id"]
        trans = item["transformation"]
        before = original[source_id]
        after = variants[variant_id]
        truth = gold[source_id]

        before_ev = evidence_counts(before, truth)
        after_ev = evidence_counts(after, truth)
        same_rationale = normalized(before["rationale_short"]).casefold() == normalized(
            after["rationale_short"]
        ).casefold()

        case = {
            "source_instance_id": source_id,
            "variant_instance_id": variant_id,
            "transformation": trans,
            "original_verdict": before["verdict"],
            "variant_verdict": after["verdict"],
            "verdict_unchanged": before["verdict"] == after["verdict"],
            "evidence_set_unchanged": set(before["predicted_eids"]) == set(after["predicted_eids"]),
            "rationale_text_unchanged": same_rationale,
            "accuracy_before": before["verdict"] == truth["verdict"],
            "accuracy_after": after["verdict"] == truth["verdict"],
            "original_predicted_eids": before["predicted_eids"],
            "variant_predicted_eids": after["predicted_eids"],
            "supporting_eids": truth["supporting_eids"],
            "evidence_before": before_ev,
            "evidence_after": after_ev,
            "original_rationale": before["rationale_short"],
            "variant_rationale": after["rationale_short"],
        }
        groups.setdefault(trans, []).append(case)
        per_case.append(case)

    if set(groups) != set(TRANSFORMATIONS):
        raise ValueError("Both required transformations must be represented")
    for trans, group in groups.items():
        if len(group) != len(sources) or {r["source_instance_id"] for r in group} != sources:
            raise ValueError(f"{trans}: every source claim must have exactly one variant")

    results = {}
    for trans, group in groups.items():
        before_evidence = aggregate_evidence([r["evidence_before"] for r in group])
        after_evidence = aggregate_evidence([r["evidence_after"] for r in group])
        results[trans] = {
            "n": len(group),
            "verdict_unchanged": ratio(sum(r["verdict_unchanged"] for r in group), len(group)),
            "evidence_set_unchanged": ratio(sum(r["evidence_set_unchanged"] for r in group), len(group)),
            "rationale_text_unchanged": ratio(sum(r["rationale_text_unchanged"] for r in group), len(group)),
            "accuracy_before": ratio(sum(r["accuracy_before"] for r in group), len(group)),
            "accuracy_after": ratio(sum(r["accuracy_after"] for r in group), len(group)),
            "evidence_before": before_evidence,
            "evidence_after": after_evidence,
            "changed_cases": [
                r["source_instance_id"]
                for r in group
                if not (r["verdict_unchanged"] and r["evidence_set_unchanged"])
            ],
        }

    output = {
        "original_predictions": str(original_path),
        "variant_predictions": str(variants_path),
        "gold_annotations": str(gold_path),
        "manual_annotations": str(manual_path),
        "original_logs": str(original_logs),
        "variant_logs": str(variant_logs),
        "source_claim_count": len(sources),
        "variant_count": len(variants),
        "equivalence_reviewers": sorted(reviewers),
        "runtime_config": runtime_configs[0],
        "results": results,
        "per_case": per_case,
    }
    metrics_path = Path(metrics_path) if metrics_path else DIR / "metrics.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("Per-case details saved to", metrics_path)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "score"])
    parser.add_argument("--original", default="data/submission/agent_raw.jsonl")
    parser.add_argument("--variants", default="data/robustness/predictions.jsonl")
    parser.add_argument("--gold", default="data/submission/final_annotations.jsonl")
    parser.add_argument("--manual", default="data/submission/manual.jsonl")
    parser.add_argument("--original-logs", default="logs/agent_raw")
    parser.add_argument("--variant-logs", default="logs/predictions")
    parser.add_argument("--metrics", default="data/robustness/metrics.json")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    else:
        evaluate(
            args.original,
            args.variants,
            args.gold,
            args.manual,
            args.original_logs,
            args.variant_logs,
            args.metrics,
        )
