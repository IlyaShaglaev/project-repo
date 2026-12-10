import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.paper_loader import load_paper, read_paper
from src.validation import check_eids, index, read_jsonl, validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", required=True, choices=["paper", "input", "prediction", "annotation", "review"])
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--inputs", type=Path)
    args = parser.parse_args()
    if args.kind == "paper":
        print(f"OK: {len(read_paper(args.path)['blocks'])} blocks")
        return
    rows = index(read_jsonl(args.path))
    if not rows:
        parser.error("No rows")
    if args.kind in {"prediction", "annotation"} and not args.inputs:
        parser.error("--inputs is required for cross-checking evidence IDs")
    inputs = index(read_jsonl(args.inputs)) if args.inputs else {}
    for key, row in rows.items():
        validate(args.kind, row)
        if args.kind == "input":
            load_paper(row)
        if args.inputs:
            paper = load_paper(inputs[key])
            if args.kind in {"prediction", "annotation"}:
                check_eids(row, paper, "predicted_eids" if args.kind == "prediction" else "supporting_eids")
    print(f"OK: {len(rows)} {args.kind} rows")


if __name__ == "__main__":
    main()
