import json
from src.validation import schema


def read_paper(data):
    paper = json.loads(data)
    schema("paper",paper)
    ids = [block["bid"] for block in paper["blocks"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate bid in paper")
    return paper
