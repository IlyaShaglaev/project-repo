import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.validation import KINDS, keyed, rows, schema, check_refs
from src.paper_loader import read_paper


def check(kind, path, inputs=None):
    if kind == "paper":
        return len(read_paper(Path(path).read_bytes())["blocks"])
    items = keyed(rows(path))
    sources = items if kind == "input" else keyed(rows(inputs)) if inputs else {}
    papers = {}
    for key, row in items.items():
        schema(kind,row)
        if sources:
            ref = sources[key]
            name = ref["article_path"]
            if name not in papers:
                papers[name] = read_paper(Path(name).read_bytes())
            if papers[name]["paper_id"] != ref["paper_id"]:
                raise ValueError("Mismatched article ID")
            check_refs(row,papers[name])
        if kind == "review" and row["reviewer_id"] == row["author_id"]:
            raise ValueError("Independent reviewer must differ from author")
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind",choices=KINDS,required=True)
    parser.add_argument("--path",required=True)
    parser.add_argument("--inputs")
    args = parser.parse_args()
    print("Validated:",check(args.kind,args.path,args.inputs))
