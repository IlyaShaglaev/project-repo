import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.paper_loader import load_paper
from src.validation import (ASSISTANT_ID, ASSISTANT_SOURCE_REVIEWER, NON_PARTICIPANT_IDS, check_eids,
                            index, is_ai_draft, read_jsonl, validate)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/submission"))
    parser.add_argument("--allow-drafts", action="store_true", help="Check completeness and validity including AI drafts")
    args = parser.parse_args()
    root = args.data_dir
    rows = index(read_jsonl(root / "inputs.jsonl"))
    papers = {key: load_paper(row) for key, row in rows.items()}
    sources = index(read_jsonl(root / "paper_sources.jsonl"), "paper_id")
    if not rows or {p["paper_id"] for p in papers.values()} != sources.keys():
        raise ValueError("Inputs and paper sources must cover the same corpus")
    methods = {"llm_raw": "prediction", "agent_raw": "prediction", "manual": "annotation",
               "llm_corrected": "annotation", "agent_corrected": "annotation", "reviews": "review",
               "final_annotations": "annotation"}
    complete = True
    human_complete = True
    for name, kind in methods.items():
        path = root / f"{name}.jsonl"
        records = index(read_jsonl(path)) if path.exists() else {}
        human_ready = 0
        source_reviews = 0
        for key, row in records.items():
            validate(kind, row)
            paper = papers[key]
            if kind == "prediction":
                check_eids(row, paper)
                continue
            is_draft = is_ai_draft(kind, row)
            pending = False
            if kind == "review":
                if "suggested_eids" in row:
                    known = {block["bid"] for block in paper["blocks"]}
                    if set(row["suggested_eids"]) - known:
                        raise ValueError(f"Unknown suggested evidence in review for {key}")
                reviewer = row["reviewer_id"]
                author = row["author_id"]
                source_review = (reviewer == ASSISTANT_SOURCE_REVIEWER and author == ASSISTANT_ID
                                 and row["source_checked"])
                if source_review:
                    proposed = {"verdict": row["suggested_verdict"], "supporting_eids": row["suggested_eids"]}
                    check_eids(proposed, paper, "supporting_eids")
                    source_reviews += 1
                ready = (reviewer != author and reviewer not in NON_PARTICIPANT_IDS
                         and author not in NON_PARTICIPANT_IDS and row["source_checked"])
                pending = (reviewer != author and not row["source_checked"] and not row["agreed"]
                           and reviewer not in NON_PARTICIPANT_IDS) or source_review
            if kind == "annotation":
                check_eids(row, paper, "supporting_eids")
                method = "final" if name == "final_annotations" else name
                if row["method"] != method:
                    raise ValueError(f"Invalid method for {key} in {name}")
                ready = (row["annotator_id"] not in NON_PARTICIPANT_IDS
                         and row["review_status"] in {"agreed", "resolved"})
                if method == "final":
                    ready &= (bool(row["reviewer_id"]) and row["reviewer_id"] != row["annotator_id"]
                              and row["reviewer_id"] not in NON_PARTICIPANT_IDS)
                pending = (row["annotator_id"] not in NON_PARTICIPANT_IDS
                           and row["review_status"] in {"draft", "disputed"})
            if not (is_draft or pending or ready):
                raise ValueError(f"Invalid confirmation or draft metadata for {key} in {name}")
            human_ready += int(ready)
        complete &= records.keys() == rows.keys()
        status = f"{name}: {len(records)}/{len(rows)} records"
        if kind != "prediction":
            human_complete &= human_ready == len(rows)
            status += (f" ({human_ready} participant-confirmed, {source_reviews} AI source reviews, "
                       f"{len(records) - human_ready - source_reviews} pending drafts)")
        print(status)
    return 0 if complete and (args.allow_drafts or human_complete) else 1


if __name__ == "__main__":
    raise SystemExit(main())
