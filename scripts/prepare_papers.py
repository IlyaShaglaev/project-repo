import argparse
import hashlib
import json
import re
from pathlib import Path
import sys

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.validation import ROOT, validate, write_jsonl


PAPERS = {
    "MME_COT": {
        "title": "MME-CoT: Benchmarking Chain-of-Thought in Large Multimodal Models for Reasoning Quality, Robustness, and Efficiency",
        "source": "https://proceedings.mlr.press/v267/jiang25n.html",
        "year": 2025, "version": "ICML 2025, PMLR 267", "filename": "jiang25n.pdf", "pages": 38,
        "authors": "Dongzhi Jiang; Renrui Zhang; Ziyu Guo; Yanwei Li; Yu Qi; Xinyan Chen; Liuhui Wang; Jianhan Jin; Claire Guo; Shen Yan; Bo Zhang; Chaoyou Fu; Peng Gao; Hongsheng Li".split("; "),
    },
    "CUB": {
        "title": "CUB: Benchmarking Context Utilisation Techniques for Language Models",
        "source": "https://arxiv.org/abs/2505.16518v3",
        "year": 2026, "version": "arXiv:2505.16518v3, 27 April 2026", "filename": "2505.16518v3.pdf", "pages": 33,
        "authors": "Lovisa Hagström; Youna Kim; Haeun Yu; Sang-goo Lee; Richard Johansson; Hyunsoo Cho; Isabelle Augenstein".split("; "),
    },
}

TABLES = {
    ("MME_COT", 4): [("Table 1", (375, 69, 536, 245), "Benchmark statistics")],
    ("MME_COT", 8): [("Table 2", (54, 101, 544, 302), "Overall results")],
    ("MME_COT", 9): [("Table 3", (54, 101, 544, 330), "Results by category")],
    ("CUB", 3): [("Table 1", (305, 71, 528, 154), "Dataset statistics")],
    ("CUB", 8): [("Table 3", (69, 72, 293, 289), "Pareto frontier"),
                  ("Table 4", (303, 72, 528, 600), "Model features")],
    ("CUB", 16): [("Table 6", (70, 72, 529, 690), "BCU scores")],
    ("CUB", 19): [("Table 8", (70, 72, 293, 420), "Multi-agent relevance assessment accuracy")],
}

MME_COLUMNS = (
    "F1 Score | Precision | Image Precision | Conclusion Precision | Recall | Image Recall | Conclusion Recall | "
    "Average Robustness | Stability | CoT Perception | Direct Perception | Efficacy | CoT Reasoning | "
    "Direct Reasoning | Average Efficiency | Relevance Rate | Image Efficiency | Conclusion Efficiency | Reflection Quality"
).split(" | ")


def clean(text):
    return re.sub(r"[ \t]+", " ", text).strip().replace("\u00ad", "")


def format_table(paper_id, label, blocks):
    if (paper_id, label) == ("MME_COT", "Table 2"):
        rows = []
        for block in blocks:
            fields = block.splitlines()
            if len(fields) == 20 and all(re.fullmatch(r"-|-?\d+(?:\.\d+)?\*?", f) for f in fields[1:]):
                rows.append(fields[0] + " | " + " | ".join(f"{key}: {value}"
                            for key, value in zip(MME_COLUMNS, fields[1:])))
        if len(rows) != 17:
            raise ValueError(f"Unexpected MME-CoT Table 2 layout: {len(rows)} data rows")
        return rows
    if (paper_id, label) == ("CUB", "Table 1"):
        fields = blocks[-1].splitlines()
        rows = []
        for i in range(0, len(fields), 11):
            dataset, *values = fields[i:i + 11]
            for j in (0, 5):
                split, size, gold, conflicting, irrelevant = values[j:j + 5]
                rows.append(f"{dataset} {split}: samples={size} | Gold={gold}% | Conflicting={conflicting}% | Irrelevant={irrelevant}%")
        return rows
    if (paper_id, label) == ("CUB", "Table 3"):
        dataset = None
        rows = []
        for block in blocks:
            if block in {"CounterFact", "NQ", "DRUID"}:
                dataset = block
            elif dataset and block.startswith("("):
                fields = block.splitlines()
                for i in range(0, len(fields), 3):
                    pair, faithfulness, robustness = fields[i:i + 3]
                    rows.append(f"{dataset} {pair} | Faithfulness={faithfulness} | Robustness={robustness}")
        return rows
    if (paper_id, label) == ("CUB", "Table 8"):
        model = None
        rows = []
        for block in blocks:
            fields = block.splitlines()
            if len(fields) == 1:
                model = fields[0]
            elif len(fields) == 15 and model:
                for i in range(0, len(fields), 5):
                    dataset, gold, conflicting, irrelevant, all_contexts = fields[i:i + 5]
                    rows.append(f"{model} on {dataset} | Gold={gold}% | Conflicting={conflicting}% | Irrelevant={irrelevant}% | All={all_contexts}%")
        return rows
    return blocks


def extract(path, paper_id, meta):
    paper = {"paper_id": paper_id, "title": meta["title"], "blocks": [], "source": {
        "url": meta["source"], "authors": meta["authors"], "year": meta["year"],
    }}
    section = "Front matter"
    with pymupdf.open(path) as pdf:
        if len(pdf) != meta["pages"] or meta["title"].split(":")[0].lower() not in pdf[0].get_text().lower():
            raise ValueError(f"Unexpected source PDF version: {path}")
        for page in pdf:
            page_number = page.number + 1
            regions = TABLES.get((paper_id, page_number), [])
            cells = {label: [] for label, _, _ in regions}
            ordered = []
            for x0, y0, x1, y1, text, _, kind in page.get_text("blocks"):
                text = "\n".join(clean(line) for line in text.splitlines() if clean(line))
                if kind != 0 or not text:
                    continue
                for label, (left, top, right, bottom), _ in regions:
                    if left <= (x0+x1)/2 <= right and top <= (y0+y1)/2 <= bottom:
                        cells[label].append(text)
                        break
                else:
                    column = 0 if x1 > page.rect.width / 2 + 30 and x0 < page.rect.width / 2 - 30 else (1 if x0 < page.rect.width / 2 else 2)
                    ordered.append((column, y0, x0, y1, text))
            counter = 0

            def add(kind, text, label=None):
                nonlocal counter
                counter += 1
                block = {"bid": f"p{page_number:02d}b{counter:03d}", "kind": kind,
                         "page": page_number, "section": section, "text": text}
                if label:
                    block["label"] = label
                paper["blocks"].append(block)

            for label, _, subtitle in regions:
                rows = format_table(paper_id, label, cells[label])
                if not rows:
                    raise ValueError(f"Missing extracted rows in {paper_id} {label}")
                for text in rows:
                    add("table", text, f"{label} - {subtitle}")
            for _, y0, _, _, text in sorted(ordered):
                heading = re.fullmatch(r"(?:\d+(?:\.\d+)*\.?|[A-K](?:\.\d+)?\.?)\s+[A-Z][\w ,’\-–&()]{3,75}", text)
                caption = re.match(r"^((?:Table|Figure) \d+)[.:]", text)
                if heading:
                    section = text
                elif text in {"Abstract", "References", "Acknowledgements", "Limitations", "Appendix Overview"}:
                    section = text
                    heading = True
                running_header = y0 < 65 and text.startswith("MME-CoT: Benchmarking") and page_number > 1
                add("other" if running_header else "heading" if heading else "caption" if caption else "text",
                    text, caption[1] if caption else None)
    validate("paper", paper)
    return paper


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mme", type=Path, required=True)
    parser.add_argument("--cub", type=Path, required=True)
    args = parser.parse_args()
    checksum_path = ROOT / "data/papers/checksums.sha256"
    expected = {}
    if checksum_path.is_file():
        for line in checksum_path.read_text(encoding="utf-8").splitlines():
            digest, filename = line.split(maxsplit=1)
            expected[filename] = digest
    sources, checksums, extracted = [], [], []
    for paper_id, path in zip(PAPERS, (args.mme, args.cub)):
        meta = PAPERS[paper_id]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if meta["filename"] in expected and digest != expected[meta["filename"]]:
            raise ValueError(f"{paper_id}: PDF checksum differs from the recorded experiment ({path})")
        extracted.append(extract(path, paper_id, meta))
        sources.append({"paper_id": paper_id, **{key: meta[key] for key in
                        ("title", "source", "authors", "year", "version")}})
        checksums.append(f"{digest}  {meta['filename']}")
    for paper in extracted:
        paper_id = paper["paper_id"]
        (ROOT / "data/papers" / f"{paper_id}.json").write_text(
            json.dumps(paper, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{paper_id}: {len(paper['blocks'])} blocks across {PAPERS[paper_id]['pages']} PDF pages")
    write_jsonl(ROOT / "data/submission/paper_sources.jsonl", sources)
    checksum_path.write_text("\n".join(checksums) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
