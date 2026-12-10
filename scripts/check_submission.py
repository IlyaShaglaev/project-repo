import argparse
import json
from collections import Counter
from pathlib import Path

from validate import check
from src.validation import keyed, rows


REQUIRED_FILES = (
    "paper_sources.jsonl",
    "inputs.jsonl",
    "manual.jsonl",
    "llm_raw.jsonl",
    "llm_corrected.jsonl",
    "agent_raw.jsonl",
    "agent_corrected.jsonl",
    "reviews.jsonl",
    "final_annotations.jsonl",
)


def require_nonempty(path):
    if not path.exists():
        raise FileNotFoundError(f"Required submission file is missing: {path}")
    if path.stat().st_size == 0:
        raise ValueError(f"Required submission file is empty: {path}")


def read_run_logs(directory, expected_ids, expected_method, expected_calls):
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Missing required run logs: {directory}")
    traces = {}
    for path in directory.glob("*.json"):
        trace = json.loads(path.read_text(encoding="utf-8"))
        instance_id = trace.get("instance_id")
        if not instance_id or instance_id in traces:
            raise ValueError(f"Missing or duplicate instance_id in {path}")
        traces[instance_id] = trace
    if set(traces) != set(expected_ids):
        raise ValueError(f"{directory}: log coverage differs from inputs")
    for instance_id, trace in traces.items():
        calls = trace.get("calls", [])
        if (
            trace.get("method") != expected_method
            or len(calls) != expected_calls
            or not trace.get("model")
            or not trace.get("code_sha256")
            or any(not call.get("model") for call in calls)
        ):
            raise ValueError(f"{directory}: incomplete run trace for {instance_id}")
    return traces


def compare_baseline_agent_logs(baseline, agent):
    fields = ("model", "base_url", "temperature", "max_tokens", "code_sha256")
    for key in baseline:
        left, right = baseline[key], agent[key]
        if any(left.get(field) != right.get(field) for field in fields):
            raise ValueError(f"Baseline/agent settings differ for {key}")
        left_models = {call["model"] for call in left["calls"]}
        right_models = {call["model"] for call in right["calls"]}
        if left_models != right_models:
            raise ValueError(f"Baseline/agent served different model versions for {key}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    directory = parser.parse_args().data_dir

    for name in REQUIRED_FILES:
        require_nonempty(directory / name)

    inputs = directory / "inputs.jsonl"
    check("input", inputs)
    claims = keyed(rows(inputs))

    sources = rows(directory / "paper_sources.jsonl")
    source_ids = [source["paper_id"] for source in sources]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("paper_sources.jsonl contains duplicate paper_id values")
    if set(claim["paper_id"] for claim in claims.values()) != set(source_ids):
        raise ValueError("Missing or unrelated paper metadata")

    per_paper = Counter(claim["paper_id"] for claim in claims.values())
    if any(count < 6 for count in per_paper.values()):
        raise ValueError(f"Each selected paper needs at least six claims: {dict(per_paper)}")

    files = {}
    for name in (
        "manual",
        "llm_raw",
        "llm_corrected",
        "agent_raw",
        "agent_corrected",
        "reviews",
        "final_annotations",
    ):
        kind = (
            "prediction" if name.endswith("_raw")
            else "review" if name == "reviews"
            else "annotation"
        )
        path = directory / (name + ".jsonl")
        check(kind, path, inputs)
        data = keyed(rows(path))
        if set(data) != set(claims):
            raise ValueError(f"{name}: coverage differs from inputs")
        if kind == "annotation":
            expected = "final" if name == "final_annotations" else name
            if any(row["method"] != expected for row in data.values()):
                raise ValueError("Wrong method: " + name)
        files[name] = data

    ablation_path = directory / "agent_no_selfcheck_raw.jsonl"
    if ablation_path.exists() and ablation_path.stat().st_size:
        check("prediction", ablation_path, inputs)
        ablation = keyed(rows(ablation_path))
        if set(ablation) != set(claims):
            raise ValueError("agent_no_selfcheck_raw: coverage differs from inputs")

    baseline_logs = read_run_logs("logs/llm_raw", set(claims), "baseline", 1)
    agent_logs = read_run_logs("logs/agent_raw", set(claims), "agent", 3)
    compare_baseline_agent_logs(baseline_logs, agent_logs)

    if ablation_path.exists() and ablation_path.stat().st_size:
        read_run_logs("logs/agent_no_selfcheck_raw", set(claims), "agent_no_selfcheck", 2)

    for key in claims:
        review = files["reviews"][key]
        final = files["final_annotations"][key]
        if (
            not review["source_checked"]
            or review["author_id"] != files["manual"][key]["annotator_id"]
            or review["reviewer_id"] == review["author_id"]
            or final["reviewer_id"] != review["reviewer_id"]
            or final["annotator_id"] != review["author_id"]
            or final["review_status"] not in ("agreed", "resolved")
            or (not review["agreed"] and final["review_status"] != "resolved")
        ):
            raise ValueError(f"Unresolved or non-independent review: {key}")

    print("Core files verified:", len(claims), "claims")
    print("Claims per paper:", dict(per_paper))


if __name__ == "__main__":
    main()
