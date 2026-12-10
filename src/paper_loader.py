import json
from functools import lru_cache
from pathlib import Path

from .validation import ROOT, validate


@lru_cache
def read_paper(path):
    paper = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    validate("paper", paper)
    return paper


def load_paper(row):
    validate("input", row)
    paper = read_paper((ROOT / row["article_path"]).resolve())
    if paper["paper_id"] != row["paper_id"]:
        raise ValueError(f"Wrong paper_id for {row['instance_id']}")
    return paper
