import argparse
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.validation import index, read_jsonl


def ratio(numerator, denominator):
    return {"n": numerator, "d": denominator, "value": numerator / denominator if denominator else None}


def score(gold, predicted):
    extra = predicted.keys() - gold.keys()
    if extra:
        raise ValueError(f"Unknown predictions: {sorted(extra)}")
    matrix = Counter()
    correct = hits = returned = relevant = exact = 0
    for key, expected in gold.items():
        prediction = predicted.get(key, {})
        wanted = set(expected["supporting_eids"])
        found = set(prediction.get("predicted_eids", []))
        actual = prediction.get("verdict", "technical_failure")
        matrix[expected["verdict"], actual] += 1
        correct += expected["verdict"] == actual
        exact += bool(prediction) and wanted == found
        hits += len(wanted & found)
        returned += len(found)
        relevant += len(wanted)
    return {"coverage": ratio(len(predicted), len(gold)), "accuracy": ratio(correct, len(gold)),
            "evidence_precision_micro": ratio(hits, returned), "evidence_recall_micro": ratio(hits, relevant),
            "exact_evidence_set": ratio(exact, len(gold)),
            "verdict_counts": [{"reference": a, "prediction": b, "count": count}
                               for (a, b), count in sorted(matrix.items())]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    args = parser.parse_args()
    gold = index(read_jsonl(args.gold))
    if not gold:
        parser.error("The reference file is empty")
    print(json.dumps(score(gold, index(read_jsonl(args.pred))), indent=2))


if __name__ == "__main__":
    main()
