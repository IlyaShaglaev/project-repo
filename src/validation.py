import json
from functools import lru_cache
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"input":"claim_input", "paper":"paper", "prediction":"prediction",
         "annotation":"student_annotation", "review":"review"}


@lru_cache
def validator(kind):
    path = ROOT / "schemas" / (KINDS[kind]+".schema.json")
    return Draft202012Validator(json.loads(path.read_text(encoding="utf-8")))


def schema(kind, item):
    validator(kind).validate(item)


def rows(path):
    return [json.loads(s) for s in Path(path).read_text(encoding="utf-8-sig").splitlines() if s.strip()]


def keyed(records):
    result = {r["instance_id"]:r for r in records}
    if not result or len(result) != len(records):
        raise ValueError("Empty file or duplicate instance_id")
    return result


def check_refs(record, paper):
    valid = {b["bid"] for b in paper["blocks"]}
    for key in ("predicted_eids","supporting_eids","suggested_eids"):
        if key in record and set(record[key])-valid:
            raise ValueError(f"{record['instance_id']}: unknown {key}")
    if record.get("verdict") in {"warranted","contradicted","overclaimed"} and not (
            record.get("predicted_eids") or record.get("supporting_eids")):
        raise ValueError("Missing evidence")
