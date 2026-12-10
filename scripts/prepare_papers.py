"""Build full, ordered paper corpora from the frozen PDF editions.

The extractor keeps every text block, captions and detectable tables. Two small
captioned tables that PyMuPDF does not reliably detect are transcribed from the
PDF layout and kept as ordinary searchable blocks (not preselected evidence).
"""
import hashlib
import html
import json
import re
import urllib.request
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
HEADER = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+[A-Z]|[A-Z]\.\d+(?:\.\d+)*\s+[A-Z]|"
    r"[A-Z]\.\s+[A-Z]|[A-Z]\s+[A-Z]|"
    r"Abstract$|References$|Limitations$|Appendix(?:\s+[A-Z0-9]+)?$)",
    re.I,
)
CAPTION = re.compile(r"^(Table|Figure)\s+([A-Z]?\d+)[.:]", re.I)


# Captioned, text-based transcriptions for tables missed by PDF table geometry.
# They are part of the full article corpus and are searchable like every other block.
TABLE_OVERRIDES = {
    ("CUB", 8, "Table 3"): (
        "Dataset | LM–CMT pair | Faithfulness | Robustness\n"
        "CounterFact | (Qwen 32B, Prompting) | 100.0 | 80.67\n"
        "CounterFact | (Pythia, Prompting) | 99.82 | 86.07\n"
        "CounterFact | (Pythia, Fine-tuning) | 82.53 | 89.44\n"
        "CounterFact | (Pythia, Regular) | 78.27 | 91.48\n"
        "CounterFact | (Qwen 1.5B-I, Multi-agent) | 61.64 | 99.88\n"
        "CounterFact | (Qwen 32B-I, Multi-agent) | 60.32 | 100.0\n"
        "NQ | (Qwen 32B, Fine-tuning) | 74.22 | 46.28\n"
        "NQ | (Qwen 32B-I, ACD) | 67.66 | 57.35\n"
        "NQ | (Qwen 32B, ACD) | 65.88 | 57.59\n"
        "NQ | (Qwen 7B-I, Multi-agent) | 59.14 | 73.32\n"
        "DRUID | (Qwen 32B-I, Multi-agent) | 74.34 | 94.12\n"
        "DRUID | (Qwen 1.5B, COIECD) | 46.33 | 100.0"
    ),
    ("MMECOT", 4, "Table 1"): (
        "Statistic | Number\n"
        "Total questions | 1,130\n"
        "Reasoning questions | 837 (74.1%)\n"
        "Reasoning multiple-choice questions | 431\n"
        "Reasoning free-form questions | 406\n"
        "Perception questions | 293 (25.9%)\n"
        "Perception multiple-choice questions | 275\n"
        "Perception free-form questions | 18\n"
        "Total key step annotation | 3,865\n"
        "Total inference conclusions | 2,667\n"
        "Average inference conclusions | 3.2\n"
        "Total image captions | 1,198\n"
        "Average image captions | 1.4\n"
        "Reference image caption item | 1,579\n"
        "Average reference caption | 1.9\n"
        "Number of unique images | 2,380\n"
        "Number of unique questions | 808\n"
        "Number of unique answers | 271\n"
        "Maximum question length | 477\n"
        "Maximum answer length | 15\n"
        "Average question length | 41.2\n"
        "Average answer length | 1.2"
    ),
}


def compact(text):
    return " ".join(str(text).split())


def bbox_key(bbox):
    return tuple(round(float(x), 1) for x in bbox)


def style_map(page):
    result = {}
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        spans = [
            span
            for line in block.get("lines", [])
            for span in line.get("spans", [])
            if span.get("text", "").strip()
        ]
        result[bbox_key(block["bbox"])] = spans
    return result


def heading_name(content, spans):
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines or len(lines) > 3 or len(compact(content)) > 120 or not spans:
        return None
    candidate = compact(" ".join(lines))
    if not HEADER.match(candidate):
        return None
    sizes = [float(span.get("size", 0)) for span in spans]
    bold = sum(bool(int(span.get("flags", 0)) & 16) for span in spans) / len(spans)
    if max(sizes, default=0) < 9.0 or bold < 0.60:
        return None
    return candidate


def caption_info(content):
    match = CAPTION.match(compact(content))
    if not match:
        return None
    return f"{match.group(1).title()} {match.group(2)}"


def table_text(table):
    rows = table.extract()
    lines = []
    for row in rows:
        cells = [compact(cell) for cell in row if cell is not None and compact(cell)]
        if cells:
            lines.append(" | ".join(cells))
    return "\n".join(lines)


def find_caption_for_table(table, captions):
    x0, y0, x1, y1 = table.bbox
    candidates = []
    for caption in captions:
        if not caption["label"].startswith("Table "):
            continue
        cx0, cy0, cx1, cy1 = caption["_bbox"]
        overlap = max(0.0, min(x1, cx1) - max(x0, cx0))
        min_width = max(1.0, min(x1 - x0, cx1 - cx0))
        if overlap / min_width < 0.20:
            continue
        vertical_distance = abs(cy0 - y1)
        if vertical_distance <= 500:
            candidates.append((vertical_distance, caption))
    return min(candidates, key=lambda pair: pair[0])[1] if candidates else None


def extract_page(page, page_number, current_section, paper_id):
    styles = style_map(page)
    items = []
    captions = []

    for raw in page.get_text("blocks", sort=False):
        if len(raw) < 7 or raw[6] != 0:
            continue
        content = raw[4].strip()
        if not content:
            continue
        bbox = tuple(float(x) for x in raw[:4])
        spans = styles.get(bbox_key(bbox), [])
        heading = heading_name(content, spans)
        label = caption_info(content)

        if heading:
            current_section = heading
            kind = "heading"
        elif label:
            kind = "caption"
        else:
            kind = "text"

        item = {
            "kind": kind,
            "section": current_section,
            "page": page_number,
            "text": content,
            "_bbox": bbox,
        }
        if label:
            item["label"] = label
            captions.append(item)
        items.append(item)

    # Keep only table detections anchored to a real Table caption. This avoids
    # treating diagrams and decorative layouts as scientific tables.
    panel_counts = {}
    for table in page.find_tables().tables:
        caption = find_caption_for_table(table, captions)
        text = table_text(table)
        if caption is None or not text:
            continue
        panel_counts[caption["label"]] = panel_counts.get(caption["label"], 0) + 1
        panel = panel_counts[caption["label"]]
        label = caption["label"]
        if panel_counts[label] > 1:
            label = f"{label}, panel {panel}"
        table_item = {
            "kind": "table",
            "section": caption["section"],
            "page": page_number,
            "label": label,
            "text": text,
            "_after_label": caption["label"],
        }
        items.append(table_item)

    # Add normalized transcriptions for captioned tables missed by geometry.
    for (pid, pno, label), text in TABLE_OVERRIDES.items():
        if pid != paper_id or pno != page_number:
            continue
        caption = next((c for c in captions if c["label"] == label), None)
        if caption is None:
            raise ValueError(f"{paper_id} p.{page_number}: missing caption {label}")
        items.append({
            "kind": "table",
            "section": caption["section"],
            "page": page_number,
            "label": f"{label} (normalized transcription)",
            "text": text,
            "_after_label": label,
        })

    # Insert tables directly after their captions; all ordinary PDF text blocks
    # retain their native extraction order within the page.
    after = {}
    for item in items:
        if item.get("_after_label"):
            after.setdefault(item["_after_label"], []).append(item)
    ordered = []
    for item in items:
        if item.get("_after_label"):
            continue
        ordered.append(item)
        if item.get("kind") == "caption":
            ordered.extend(after.get(item.get("label"), []))

    for item in ordered:
        item.pop("_bbox", None)
        item.pop("_after_label", None)
    return ordered, current_section


def convert(pdf, source):
    blocks = []
    current_section = "Front matter"
    with pymupdf.open(pdf) as doc:
        if len(doc) != source["pages"]:
            raise ValueError(f"{pdf}: expected {source['pages']} pages, found {len(doc)}")
        for number, page in enumerate(doc, 1):
            page_blocks, current_section = extract_page(
                page, number, current_section, source["paper_id"]
            )
            blocks.extend(page_blocks)

    if not blocks:
        raise ValueError(f"No extracted text in {pdf}")
    for i, block in enumerate(blocks, 1):
        block["bid"] = f"b{i:04d}"
    return {"paper_id": source["paper_id"], "title": source["title"], "blocks": blocks}


def main():
    directory = ROOT / "data/papers"
    directory.mkdir(exist_ok=True, parents=True)
    for line in (ROOT / "data/submission/paper_sources.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        source = json.loads(line)
        paper_id = source["paper_id"]
        pdf = directory / f"{paper_id}.pdf"
        if not pdf.exists():
            print(f"Downloading {paper_id} ...", flush=True)
            request = urllib.request.Request(
                source["pdf"], headers={"User-Agent": "SciAudit-course/1.0"}
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()
            if not data.startswith(b"%PDF"):
                raise ValueError(f"Expected PDF from {source['pdf']}")
            pdf.write_bytes(data)

        paper = convert(pdf, source)
        target = pdf.with_suffix(".json")
        payload = json.dumps(paper, ensure_ascii=False, indent=2)
        if target.exists() and target.read_text(encoding="utf-8") != payload:
            raise ValueError(
                f"Extraction differs from frozen corpus {target}; review before replacing."
            )
        target.write_text(payload, encoding="utf-8")

        heading_count = sum(b["kind"] == "heading" for b in paper["blocks"])
        table_count = sum(b["kind"] == "table" for b in paper["blocks"])
        html_title = html.escape(source["title"])
        cards = []
        for block in paper["blocks"]:
            label = html.escape(
                f"{block['bid']} · PDF {block['page']} · {block['section']} · {block['kind']}"
            )
            cards.append(
                f"<article><b>{label}</b><pre>{html.escape(block['text'])}</pre></article>"
            )
        page = (
            "<!doctype html><meta charset=utf-8><title>" + html_title + "</title>"
            "<style>body{font:16px system-ui;max-width:65rem;margin:3rem auto;padding:0 1rem}"
            "article{border-top:1px solid #bbb;padding:1rem 0}pre{white-space:pre-wrap;"
            "overflow-wrap:anywhere;line-height:1.55}b{color:#18554c}</style>"
            "<h1>" + html_title + "</h1>" + "".join(cards)
        )
        target.with_suffix(".html").write_text(page, encoding="utf-8")
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        print(
            paper_id,
            len(paper["blocks"]),
            "blocks;",
            heading_count,
            "headings;",
            table_count,
            "table blocks; PDF SHA256",
            digest,
        )


if __name__ == "__main__":
    main()
