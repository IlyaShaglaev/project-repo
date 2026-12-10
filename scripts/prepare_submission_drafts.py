from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_review import changes
from src.paper_loader import load_paper
from src.validation import (ASSISTANT_ID, ASSISTANT_SOURCE_REVIEWER, PENDING_REVIEWER, ROOT,
                            check_eids, index, is_ai_draft, read_jsonl, validate, write_jsonl)


def main():
    submission = ROOT / "data/submission"
    inputs = index(read_jsonl(submission / "inputs.jsonl"))
    drafts = index(read_jsonl(ROOT / "data/assisted/correction_drafts.jsonl"))
    review_path = submission / "reviews.jsonl"
    existing_reviews = index(read_jsonl(review_path)) if review_path.exists() else {}
    predictions = {name: index(read_jsonl(submission / filename)) for name, filename in
                   (("baseline", "llm_raw.jsonl"), ("agent", "agent_raw.jsonl"))}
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
        reconciled = common.copy()
        source_review = existing_reviews.get(key, {})
        if (source_review.get("reviewer_id") == ASSISTANT_SOURCE_REVIEWER
                and source_review.get("source_checked")):
            validate("review", source_review)
            verdict = source_review["suggested_verdict"]
            evidence = source_review["suggested_eids"]
            if verdict != common["verdict"] or set(evidence) != set(common["supporting_eids"]):
                reconciled.update(verdict=verdict, supporting_eids=evidence,
                                  rationale=f"{common['rationale']} Source review: {source_review['note']}")
                check_eids(reconciled, paper, "supporting_eids")
        for filename, method, source in (("manual", "manual", None), ("llm_corrected", "llm_corrected", "baseline"),
                                         ("agent_corrected", "agent_corrected", "agent"), ("final_annotations", "final", None)):
            row = {**(common if method == "manual" else reconciled), "method": method, "changes_from_raw": []}
            if source:
                prediction = predictions[source].get(key)
                row["changes_from_raw"] = changes(prediction, row)
                if prediction:
                    row["changes_from_raw"].append("rationale: replaced with a PDF-grounded explanation")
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
