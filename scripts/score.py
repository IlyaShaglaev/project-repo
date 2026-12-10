import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.validation import keyed, rows


def ratio(a, b):
    return {"numerator": a, "denominator": b, "value": a / b if b else None}


def score(gold, pred, ids):
    correct = tp = n_pred = n_gold = 0
    confusion = Counter()
    for key in ids:
        g, p = gold[key], pred[key]
        supporting = set(g["supporting_eids"])
        predicted = set(p.get("predicted_eids", p.get("supporting_eids", [])))
        tp += len(supporting & predicted)
        n_pred += len(predicted)
        n_gold += len(supporting)
        correct += g["verdict"] == p["verdict"]
        confusion[g["verdict"], p["verdict"]] += 1

    labels = sorted(
        {gold[k]["verdict"] for k in ids} | {pred[k]["verdict"] for k in ids}
    )
    per_class = {}
    f1_values = []
    errors_by_gold_class = {}
    for label in labels:
        true_positive = confusion[label, label]
        false_positive = sum(
            count for (actual, predicted), count in confusion.items()
            if predicted == label and actual != label
        )
        false_negative = sum(
            count for (actual, predicted), count in confusion.items()
            if actual == label and predicted != label
        )
        support = sum(
            count for (actual, _), count in confusion.items() if actual == label
        )
        f1_denominator = 2 * true_positive + false_positive + false_negative
        f1 = 2 * true_positive / f1_denominator if f1_denominator else None
        per_class[label] = {
            "precision": ratio(true_positive, true_positive + false_positive),
            "recall": ratio(true_positive, true_positive + false_negative),
            "f1": f1,
            "support": support,
            "errors": false_negative,
        }
        if f1 is not None:
            f1_values.append(f1)
        errors_by_gold_class[label] = false_negative

    evidence_precision = ratio(tp, n_pred)
    evidence_recall = ratio(tp, n_gold)
    p_value = evidence_precision["value"]
    r_value = evidence_recall["value"]
    evidence_f1 = (
        2 * p_value * r_value / (p_value + r_value)
        if p_value is not None and r_value is not None and p_value + r_value
        else None
    )
    return {
        "n": len(ids),
        "accuracy": ratio(correct, len(ids)),
        "evidence_micro_precision": evidence_precision,
        "evidence_micro_recall": evidence_recall,
        "evidence_micro_f1": evidence_f1,
        "macro_f1_observed": sum(f1_values) / len(f1_values) if f1_values else None,
        "included_classes": labels,
        "per_class": per_class,
        "errors_by_gold_class": errors_by_gold_class,
        "confusion": {
            f"{actual} -> {predicted}": count
            for (actual, predicted), count in confusion.items()
            if count
        },
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("gold", "pred", "inputs", "corrected"):
        parser.add_argument("--" + name, required=name in ("gold", "pred"))
    args = parser.parse_args()
    gold, pred = keyed(rows(args.gold)), keyed(rows(args.pred))
    if gold.keys() != pred.keys():
        raise ValueError("Gold and predicted instances differ")
    result = {"all": score(gold, pred, list(gold))}

    if args.inputs:
        claims = keyed(rows(args.inputs))
        if claims.keys() != gold.keys():
            raise ValueError("Input IDs differ")
        for paper in sorted({claim["paper_id"] for claim in claims.values()}):
            ids = [key for key in claims if claims[key]["paper_id"] == paper]
            result[paper] = score(gold, pred, ids)

    if args.corrected:
        human = keyed(rows(args.corrected))
        if human.keys() != gold.keys():
            raise ValueError("Correction IDs differ")
        changed_verdicts = changed_evidence = added = removed = 0
        minutes = []
        for key, row in human.items():
            raw_evidence = set(pred[key]["predicted_eids"])
            corrected_evidence = set(row["supporting_eids"])
            changed_verdicts += row["verdict"] != pred[key]["verdict"]
            changed_evidence += corrected_evidence != raw_evidence
            added += len(corrected_evidence - raw_evidence)
            removed += len(raw_evidence - corrected_evidence)
            minutes.append(row["human_minutes"])
        result["human_corrected_quality"] = score(gold, human, list(gold))
        result["human_review"] = {
            "verdict_changes": changed_verdicts,
            "evidence_sets_changed": changed_evidence,
            "links_added": added,
            "links_removed": removed,
            "total_minutes": sum(minutes),
            "mean_minutes_per_claim": sum(minutes) / len(minutes) if minutes else None,
            "median_minutes_per_claim": median(minutes) if minutes else None,
        }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
