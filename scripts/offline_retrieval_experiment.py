"""Reproducible offline BM25 retrieval and robustness pilot.

This script does not call an LLM and does not produce verdicts. It evaluates
claim-text-only BM25 retrieval against provisional assistant reference labels.
Those labels must be independently checked by the project participants before
being treated as final gold annotations.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.retrieval import rank


def rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ratio(n, d):
    return n / d if d else None


def retrieval_metrics(records, k):
    tp = fp = fn = hit = 0
    reciprocal_ranks = []
    for row in records:
        predicted = set(row["retrieved_eids_top32"][:k])
        gold = set(row["supporting_eids_reference"])
        tp += len(predicted & gold)
        fp += len(predicted - gold)
        fn += len(gold - predicted)
        ranks = [row["support_ranks"][eid] for eid in gold if row["support_ranks"][eid] is not None]
        if ranks:
            hit += 1
            reciprocal_ranks.append(1 / min(ranks))
        else:
            reciprocal_ranks.append(0)
    return {
        "n_claims": len(records), "k": k,
        "evidence_tp": tp, "retrieved_non_gold_fp": fp, "missed_support_fn": fn,
        "micro_precision": ratio(tp, tp + fp), "micro_recall": ratio(tp, tp + fn),
        "claim_hit_rate": ratio(hit, len(records)),
        "mrr_first_support": ratio(sum(reciprocal_ranks), len(records)),
    }


def main():
    originals = rows(ROOT / "data/submission/inputs.jsonl")
    variants = rows(ROOT / "data/robustness/inputs.jsonl")
    annotations = {r["instance_id"]: r for r in rows(ROOT / "data/submission/assistant_reference_annotations.jsonl")}
    manifest = rows(ROOT / "data/robustness/manifest.jsonl")
    manifest_by_variant = {r["variant_instance_id"]: r for r in manifest}
    source_ids = {r["source_instance_id"] for r in manifest}
    original_by_id = {r["instance_id"]: r for r in originals}
    if len(annotations) != len(originals) or set(annotations) != set(original_by_id):
        raise ValueError("Reference annotations must cover exactly the original inputs")
    for instance_id, annotation in annotations.items():
        article_path = ROOT / original_by_id[instance_id]["article_path"]
        article = json.loads(article_path.read_text(encoding="utf-8"))
        valid_bids = {block["bid"] for block in article["blocks"]}
        if not set(annotation["supporting_eids"]).issubset(valid_bids):
            raise ValueError(f"{instance_id}: reference annotation contains an unknown bid")
    if len(source_ids) != 8 or len(manifest) != 16 or len(variants) != 16:
        raise ValueError("Expected eight robustness sources and sixteen variants")

    records = []
    for row in originals + variants:
        paper_path = ROOT / row["article_path"]
        paper = json.loads(paper_path.read_text(encoding="utf-8"))
        ranked = rank(paper["blocks"], row["claim"]["text"])
        top = ranked[:32]
        iid = row["instance_id"]
        source_id = manifest_by_variant[iid]["source_instance_id"] if iid in manifest_by_variant else iid
        gold_ids = annotations[source_id]["supporting_eids"]
        ranked_ids = [block["bid"] for _, block in top]
        records.append({
            "instance_id": iid,
            "source_instance_id": source_id,
            "transformation": manifest_by_variant[iid]["transformation"] if iid in manifest_by_variant else "original",
            "retrieval_method": "BM25_claim_text_only",
            "article_sha256": digest(paper_path),
            "retrieved_eids_top32": ranked_ids,
            "supporting_eids_reference": gold_ids,
            "support_ranks": {eid: (ranked_ids.index(eid) + 1 if eid in ranked_ids else None) for eid in gold_ids},
            "top_scores": [round(float(score), 6) for score, _ in top],
        })

    by_id = {r["instance_id"]: r for r in records}
    all_original = [by_id[r["instance_id"]] for r in originals]
    robust_original = [by_id[i] for i in source_ids]
    transformation_metrics = {}
    per_case = []
    for transformation in ("claim_paraphrase", "article_format"):
        group = []
        for item in manifest:
            if item["transformation"] != transformation:
                continue
            before = by_id[item["source_instance_id"]]
            after = by_id[item["variant_instance_id"]]
            before_top = before["retrieved_eids_top32"][:12]
            after_top = after["retrieved_eids_top32"][:12]
            before_set, after_set = set(before_top), set(after_top)
            union = before_set | after_set
            gold = set(annotations[item["source_instance_id"]]["supporting_eids"])
            row = {
                "source_instance_id": item["source_instance_id"],
                "variant_instance_id": item["variant_instance_id"],
                "transformation": transformation,
                "ranked_top12_exact_match": before_top == after_top,
                "top12_set_jaccard": ratio(len(before_set & after_set), len(union)) if union else 1.0,
                "original_support_recall_at12": ratio(len(before_set & gold), len(gold)),
                "variant_support_recall_at12": ratio(len(after_set & gold), len(gold)),
                "original_top12": before_top,
                "variant_top12": after_top,
                "supporting_eids": sorted(gold),
                "original_support_ranks": before["support_ranks"],
                "variant_support_ranks": after["support_ranks"],
            }
            per_case.append(row)
            group.append(row)
        transformation_metrics[transformation] = {
            "n": len(group),
            "ranked_top12_exact_match_rate": ratio(sum(x["ranked_top12_exact_match"] for x in group), len(group)),
            "mean_top12_set_jaccard": ratio(sum(x["top12_set_jaccard"] for x in group), len(group)),
            "mean_original_support_recall_at12": ratio(sum(x["original_support_recall_at12"] for x in group), len(group)),
            "mean_variant_support_recall_at12": ratio(sum(x["variant_support_recall_at12"] for x in group), len(group)),
        }

    result = {
        "experiment": "offline BM25 retrieval-only pilot; no LLM verdict stage",
        "gold_source": "data/submission/assistant_reference_annotations.jsonl (provisional; human adjudication pending)",
        "retrieval_input": "claim text only; reference evidence IDs were not passed to retrieval",
        "original_all_12": {f"@{k}": retrieval_metrics(all_original, k) for k in (5, 10, 12, 16, 32)},
        "robustness_original_8": {f"@{k}": retrieval_metrics(robust_original, k) for k in (5, 10, 12, 16, 32)},
        "robustness_transformations": transformation_metrics,
        "per_case": per_case,
        "limitations": [
            "This evaluates BM25 retrieval only, not the one-pass LLM baseline, the three-stage LLM agent, verdict accuracy, or human correction time.",
            "Reference evidence IDs are assistant-produced and provisional, not team-adjudicated gold labels.",
            "All 12 provisional verdicts are warranted, so this set cannot meaningfully test classification across four verdict classes.",
            "Strict evidence-ID precision penalizes other valid passages and duplicate/overlapping evidence blocks; interpret it alongside per-case source review.",
        ],
    }
    write_json(ROOT / "data/robustness/retrieval_metrics.json", result)
    (ROOT / "data/robustness/retrieval_predictions.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )
    print(json.dumps({
        "original_all_12": result["original_all_12"],
        "robustness_original_8": result["robustness_original_8"],
        "robustness_transformations": result["robustness_transformations"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
