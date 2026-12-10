from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.paper_loader import load_paper
from src.validation import (ASSISTANT_ID, PENDING_REVIEWER, ROOT, check_eids, index, is_ai_draft,
                            read_jsonl, validate, write_jsonl)


def main():
    submission = ROOT / "data/submission"
    inputs = index(read_jsonl(submission / "inputs.jsonl"))
    drafts = index(read_jsonl(ROOT / "data/assisted/correction_drafts.jsonl"))
    if not inputs or inputs.keys() != drafts.keys():
        raise ValueError("Draft proposals must cover every input")

    files = {name: [] for name in ("manual", "llm_corrected", "agent_corrected", "reviews", "final_annotations")}
    for key, item in drafts.items():
        proposed = item["proposal"]
        paper = load_paper(inputs[key])
        check_eids(proposed, paper, "supporting_eids")
        common = {"instance_id": key, "verdict": proposed["verdict"],
                  "supporting_eids": proposed["supporting_eids"],
                  "rationale": f"[AI-assisted draft for {item['assigned_to']}] {proposed['rationale']}",
                  "annotator_id": ASSISTANT_ID, "reviewer_id": None,
                  "review_status": "draft", "human_minutes": 0}
        for filename, method, source in (("manual", "manual", None), ("llm_corrected", "llm_corrected", "baseline"),
                                         ("agent_corrected", "agent_corrected", "agent"), ("final_annotations", "final", None)):
            row = {**common, "method": method,
                   "changes_from_raw": item["differences_from_model"][source] if source else []}
            validate("annotation", row)
            files[filename].append(row)
        review = {"instance_id": key, "author_id": ASSISTANT_ID, "reviewer_id": PENDING_REVIEWER,
                  "agreed": False, "source_checked": False,
                  "note": ("[Pending independent review] Compare the original PDF with this AI-assisted proposal. "
                           f"Suggested check: {proposed['rationale']}"),
                  "suggested_verdict": proposed["verdict"], "suggested_eids": proposed["supporting_eids"]}
        validate("review", review)
        files["reviews"].append(review)

    # Preserve rows the participants have already worked on.
    pending_writes = {}
    for filename, generated in files.items():
        path = submission / f"{filename}.jsonl"
        existing = index(read_jsonl(path)) if path.exists() else {}
        extra = existing.keys() - inputs.keys()
        if extra:
            raise ValueError(f"{filename} has unknown IDs: {sorted(extra)}")
        kind = "review" if filename == "reviews" else "annotation"
        for row in existing.values():
            validate(kind, row)
        combined = []
        for row in generated:
            previous = existing.get(row["instance_id"])
            combined.append(previous if previous and not is_ai_draft(kind, previous) else row)
        pending_writes[path] = combined

    for path, records in pending_writes.items():
        write_jsonl(path, records)
        print(f"{path.name}: {len(records)}/{len(inputs)} rows")


if __name__ == "__main__":
    main()
