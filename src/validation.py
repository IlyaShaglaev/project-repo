import json
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
ASSISTANT_ID = "ai_assisted_draft"
PENDING_REVIEWER = "pending_independent_review"
ASSISTANT_SOURCE_REVIEWER = "ai_pdf_source_review"
NON_PARTICIPANT_IDS = {ASSISTANT_ID, PENDING_REVIEWER, ASSISTANT_SOURCE_REVIEWER}
SCHEMAS = {
    "paper": "paper", "input": "claim_input", "prediction": "prediction",
    "annotation": "student_annotation", "review": "review",
}


def is_ai_draft(kind, row):
    if kind == "review":
        return (row["reviewer_id"] == PENDING_REVIEWER and not row["source_checked"]
                and not row["agreed"])
    return (row["annotator_id"] == ASSISTANT_ID and row["review_status"] == "draft"
            and row["reviewer_id"] is None and row["human_minutes"] == 0)


@lru_cache
def validator(kind):
    schema = ROOT / "schemas" / f"{SCHEMAS[kind]}.schema.json"
    return Draft202012Validator(json.loads(schema.read_text(encoding="utf-8")))


def validate(kind, row):
    validator(kind).validate(row)
    if kind == "paper":
        bids = [block["bid"] for block in row["blocks"]]
        if len(bids) != len(set(bids)):
            raise ValueError(f"Duplicate block IDs in {row['paper_id']}")


def check_eids(row, paper, field="predicted_eids", allowed=None):
    bids = {block["bid"] for block in paper["blocks"]} if allowed is None else set(allowed)
    unknown = set(row[field]) - bids
    if unknown:
        raise ValueError(f"Unknown or unavailable block IDs: {sorted(unknown)}")
    if row["verdict"] != "insufficient" and not row[field]:
        raise ValueError(f"{row['verdict']} requires at least one evidence block")


def read_jsonl(path):
    path = Path(path)
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("expected a JSON object")
            rows.append(row)
        except ValueError as error:
            raise ValueError(f"{path}:{number}: {error}") from error
    return rows


def index(rows, field="instance_id"):
    indexed = {}
    for row in rows:
        key = row[field]
        if key in indexed:
            raise ValueError(f"Duplicate {field}: {key}")
        indexed[key] = row
    return indexed


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                            dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        except BaseException:
            stream.close()
            temporary.unlink()
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
