import argparse
import hashlib
import json
import os
from pathlib import Path

from src.agent import predict
from src.baseline import baseline
from src.validation import schema
from src.paper_loader import read_paper


def runtime_fingerprint():
    root = Path(__file__).resolve().parent
    files = [
        root / "run.py",
        *sorted((root / "src").glob("*.py")),
        *sorted((root / "schemas").glob("*.json")),
    ]
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["agent", "agent_no_selfcheck", "baseline"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    logdir = Path("logs") / args.output.stem
    logdir.mkdir(exist_ok=True,parents=True)
    rows = [json.loads(s) for s in args.input.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    ids = [r["instance_id"] for r in rows]
    if len(set(ids)) != len(ids) or not rows:
        raise ValueError("No inputs or repeated instance_id")
    cfg = {
        "method": args.method,
        "model": os.environ.get("SCIAUDIT_MODEL"),
        "base_url": os.environ.get("SCIAUDIT_BASE_URL", "http://localhost:11434/v1"),
        "baseline_budget_chars": 24000,
        "baseline_max_blocks": 16,
        "agent_verification_budget_chars": 18000,
        "agent_verification_max_blocks": 12,
        "agent_self_check_additional_budget_chars": 6000,
        "agent_self_check_additional_max_blocks": 4,
        "temperature": 0,
        "max_tokens": 700,
        "response_format": "json_object",
        "code_sha256": runtime_fingerprint(),
    }
    out = args.output.with_suffix(args.output.suffix + ".partial")
    if (args.output.exists() and args.output.stat().st_size) or out.exists():
        raise FileExistsError("Choose a fresh output path to preserve raw runs")
    with out.open("x", encoding="utf-8") as handle:
        for index, row in enumerate(rows):
            schema("input", row)
            data = Path(row["article_path"]).read_bytes()
            paper = read_paper(data)
            if paper["paper_id"] != row["paper_id"]:
                raise ValueError("paper_id mismatch")
            trace = {**cfg,"instance_id":row["instance_id"],"paper_sha256":hashlib.sha256(data).hexdigest(),
                     "claim":row["claim"]["text"],"calls":[]}
            try:
                result = (
                    baseline(row, paper, trace)
                    if args.method == "baseline"
                    else predict(args.method, row, paper, trace)
                )
                record = {"instance_id":row["instance_id"],**result}
                schema("prediction",record)
                trace["final"] = result
                handle.write(json.dumps(record,ensure_ascii=False)+"\n")
                handle.flush()
            except Exception as exc:
                trace["error"] = str(exc)
                raise
            finally:
                (logdir/f"{index+1:03}.json").write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding="utf-8")
    out.replace(args.output)


if __name__ == "__main__":
    main()
