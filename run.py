import argparse
import os
from subprocess import TimeoutExpired
from pathlib import Path

from jsonschema import ValidationError

from src.agent import run_agent
from src.baseline import CONTEXT_BYTES, evaluate
from src.local_model import LocalModel
from src.paper_loader import load_paper
from src.validation import index, read_jsonl, write_jsonl


def main():
    parser = argparse.ArgumentParser(description="Run SciAudit with a local Qwen GGUF model")
    parser.add_argument("--method", choices=["baseline", "agent"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--exe", default=os.environ.get("SCIAUDIT_EXE"))
    parser.add_argument("--model", default=os.environ.get("SCIAUDIT_MODEL"))
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument("--gpu-layers", type=int, default=0)
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    log = args.log or Path("logs") / f"{args.method}_{args.output.stem}.jsonl"
    if not args.exe or not args.model:
        parser.error("Provide --exe and --model or set SCIAUDIT_EXE and SCIAUDIT_MODEL")
    if args.threads < 1 or args.gpu_layers < 0 or len({p.resolve() for p in (args.input, args.output, log)}) != 3:
        parser.error("Check --threads, --gpu-layers and use distinct input, output and log paths")
    rows = list(index(read_jsonl(args.input)).values())
    if not rows:
        parser.error("The input file is empty")
    jobs = [(row, load_paper(row)) for row in rows]
    model = LocalModel(args.exe, args.model, args.threads, args.gpu_layers)
    traces, predictions = [], []
    for number, (row, paper) in enumerate(jobs, 1):
        trace = {"instance_id": row["instance_id"], "paper_id": row["paper_id"],
                 "method": args.method, "settings": model.settings,
                 "context_budget_bytes": CONTEXT_BYTES}
        traces.append(trace)
        try:
            prediction = (run_agent(row, paper, model, trace) if args.method == "agent"
                          else evaluate(row, paper, model, trace)[0])
            predictions.append(prediction)
        except (RuntimeError, OSError, ValueError, TypeError, KeyError, ValidationError, TimeoutExpired) as error:
            trace["technical_error"] = str(error)
        print(f"{number}/{len(jobs)} {row['instance_id']}: "
              + ("technical failure" if "technical_error" in trace else prediction["verdict"]), flush=True)
        write_jsonl(log, traces)
    write_jsonl(args.output, predictions)
    return int(len(predictions) != len(jobs))


if __name__ == "__main__":
    raise SystemExit(main())
