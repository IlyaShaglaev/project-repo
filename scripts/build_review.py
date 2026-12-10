import json
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.score import ratio, score
from src.paper_loader import load_paper
from src.validation import NON_PARTICIPANT_IDS, ROOT, check_eids, index, read_jsonl, validate, write_jsonl


def changes(prediction, reference):
    if prediction is None:
        return ["technical_failure"]
    result = []
    if prediction["verdict"] != reference["verdict"]:
        result.append(f"verdict: {prediction['verdict']} -> {reference['verdict']}")
    if set(prediction["predicted_eids"]) != set(reference["supporting_eids"]):
        result.append(f"evidence: {prediction['predicted_eids']} -> {reference['supporting_eids']}")
    return result


def evaluate_robustness(originals, predictions, manifest, reference):
    buckets = defaultdict(list)
    for row in manifest:
        base = row["source_instance_id"]
        buckets[row["transformation"]].append((originals.get(base), predictions.get(row["variant_instance_id"]),
                                                 reference[base]))
    metrics = {}
    for name, pairs in buckets.items():
        comparable = [(initial, variant) for initial, variant, _ in pairs if initial and variant]
        metrics[name] = {
            "comparable": ratio(len(comparable), len(pairs)),
            "unchanged_verdict": ratio(sum(a["verdict"] == b["verdict"] for a, b in comparable), len(comparable)),
            "unchanged_evidence": ratio(sum(set(a["predicted_eids"]) == set(b["predicted_eids"])
                                            for a, b in comparable), len(comparable)),
            "original_accuracy": ratio(sum(bool(a) and a["verdict"] == c["verdict"] for a, _, c in pairs), len(pairs)),
            "variant_accuracy": ratio(sum(bool(b) and b["verdict"] == c["verdict"] for _, b, c in pairs), len(pairs)),
        }
    return metrics


def normalize_whitespace(paper):
    return {**paper, "blocks": [{**block, "text": block["text"].split()} for block in paper["blocks"]]}


def score_final(inputs, methods, traces, variants, manifest):
    records = index(read_jsonl(ROOT / "data/submission/final_annotations.jsonl"))
    if records.keys() != inputs.keys():
        raise ValueError("Final annotations must cover every input")
    for key, row in records.items():
        validate("annotation", row)
        if row["method"] != "final":
            raise ValueError(f"Expected method=final for {key}")
        check_eids(row, load_paper(inputs[key]), "supporting_eids")
    confirmed = sum(row["review_status"] in {"agreed", "resolved"} and bool(row["reviewer_id"])
                    and row["reviewer_id"] != row["annotator_id"]
                    and {row["reviewer_id"], row["annotator_id"]}.isdisjoint(NON_PARTICIPANT_IDS)
                    for row in records.values())
    return {
        "reference_file": "data/submission/final_annotations.jsonl",
        "participant_confirmed": ratio(confirmed, len(records)),
        "scores": {name: score(records, predictions) for name, predictions in methods.items()},
        "pre_self_check": score(records, {key: trace["preliminary"] for key, trace in traces["agent"].items()
                                          if "preliminary" in trace}),
        "context_evidence_recall": {name: ratio(sum(
            len(set(row["supporting_eids"]) & set(traces[name].get(key, {}).get("context_bids", [])))
            for key, row in records.items()), sum(len(row["supporting_eids"]) for row in records.values()))
            for name in methods},
        "robustness": evaluate_robustness(methods["agent"], variants, manifest, records),
    }


def write_robustness_review(inputs, variants, manifest):
    cases = defaultdict(dict)
    for row in manifest:
        case = row["source_instance_id"]
        variant = variants[row["variant_instance_id"]]
        original = inputs[case]
        if original["paper_id"] != variant["paper_id"]:
            raise ValueError(f"Source and variant use different papers for {case}")
        transformation = row["transformation"]
        if transformation in cases[case]:
            raise ValueError(f"Duplicate transformation for {case}: {transformation}")
        if transformation == "article_format":
            if original["claim"] != variant["claim"] or original["article_path"] == variant["article_path"]:
                raise ValueError(f"Unexpected claim or path for the formatting variant of {case}")
            before, after = load_paper(original), load_paper(variant)
            if before == after or normalize_whitespace(before) != normalize_whitespace(after):
                raise ValueError(f"Expected whitespace-only changes for {case}")
        elif (transformation != "claim_paraphrase" or original["article_path"] != variant["article_path"]
              or original["claim"]["text"] == variant["claim"]["text"]):
            raise ValueError(f"Invalid claim paraphrase for {case}")
        cases[case][transformation] = variant
    if len(cases) < 8 or any(set(pair) != {"article_format", "claim_paraphrase"} for pair in cases.values()):
        raise ValueError("Expected at least eight cases with two transformations each")
    lines = ["# Пункт 11. Сверка перефразировок", "",
             "Для каждой пары проверьте названия, числа, метрики и область применимости. "
             "Результат проверки запишите в `data/robustness/manifest.jsonl` напротив `claim_paraphrase`. "
             "Поля `semantic_equivalence_checked` и `checked_by` заполняет участник, который проверил пару. "
             "Для варианта форматирования скрипт проверяет, что изменились только пробелы и переносы.", ""]
    for case, pair in cases.items():
        original = inputs[case]["claim"]["text"]
        paraphrase = pair["claim_paraphrase"]["claim"]["text"]
        lines.extend([f"## {case}", "", f"- Исходное утверждение — {original}",
                      f"- Перефразировка — {paraphrase}", ""])
    (ROOT / "reports/robustness_review.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    submission = ROOT / "data/submission"
    assisted = ROOT / "data/assisted"
    robust = ROOT / "data/robustness"
    inputs = index(read_jsonl(submission / "inputs.jsonl"))
    reference = index(read_jsonl(assisted / "reference_annotations.jsonl"))
    owners = index(read_jsonl(assisted / "assignments.jsonl"))
    sources = index(read_jsonl(submission / "paper_sources.jsonl"), "paper_id")
    methods = {name: index(read_jsonl(submission / filename)) for name, filename in
               (("baseline", "llm_raw.jsonl"), ("agent", "agent_raw.jsonl"))}
    traces = {name: index(read_jsonl(ROOT / "logs" / f"{name}.jsonl"))
              for name in ("baseline", "agent", "robustness")}
    if inputs.keys() != reference.keys() or inputs.keys() != owners.keys():
        raise ValueError("Inputs, proposed reference and assignments must cover the same IDs")
    variants = index(read_jsonl(robust / "predictions.jsonl"))
    manifest = read_jsonl(robust / "manifest.jsonl")
    variant_inputs = index(read_jsonl(robust / "inputs.jsonl"))
    if index(manifest, "variant_instance_id").keys() != variant_inputs.keys():
        raise ValueError("Robustness manifest and variant inputs must cover the same IDs")
    write_robustness_review(inputs, variant_inputs, manifest)
    metrics = {"reference_status": "AI-assisted draft; human_reviewed=false",
               "scores": {name: score(reference, results) for name, results in methods.items()},
               "by_article": {pid: {name: score({k: reference[k] for k in inputs if inputs[k]["paper_id"] == pid},
                                                       {k: v for k, v in results.items() if inputs[k]["paper_id"] == pid})
                                    for name, results in methods.items()} for pid in sources},
               "robustness": evaluate_robustness(methods["agent"], variants, manifest, reference)}
    metrics["pre_self_check"] = score(reference, {key: run["preliminary"]
                                                 for key, run in traces["agent"].items() if "preliminary" in run})
    metrics["llm_calls"] = {name: sum(len(row.get("calls", {})) for row in run.values())
                            for name, run in traces.items()}
    evidence_total = sum(len(row["supporting_eids"]) for row in reference.values())
    metrics["context_evidence_recall"] = {name: ratio(sum(
        len(set(row["supporting_eids"]) & set(traces[name].get(key, {}).get("context_bids", [])))
        for key, row in reference.items()), evidence_total) for name in methods}
    result_dir = ROOT / "outputs"
    result_dir.mkdir(exist_ok=True)
    final_path = submission / "final_annotations.jsonl"
    final_rows = index(read_jsonl(final_path)) if final_path.is_file() else {}
    participants = defaultdict(list)
    drafts = []
    for key, row in inputs.items():
        paper = load_paper(row)
        ref = reference[key]
        check_eids(ref, paper, "supporting_eids")
        blocks = index(paper["blocks"], "bid")
        owner = owners[key]["assigned_to"]
        diff = {name: changes(results.get(key), ref) for name, results in methods.items()}
        drafts.append({"instance_id": key, "assigned_to": owner, "human_reviewed": False,
                       "proposal": ref, "differences_from_model": diff})
        displayed = final_rows.get(key, ref)
        displayed_diff = {name: changes(results.get(key), displayed) for name, results in methods.items()}
        lines = [f"## {key}", "", f"**{row['claim']['text']}**", "", row["claim"]["source_location"], "",
                 f"Вердикт для сверки — `{displayed['verdict']}`. {displayed['rationale']}", ""]
        for bid in displayed["supporting_eids"]:
            b = blocks[bid]
            lines.extend([f"- `{bid}` · стр. {b['page']} · {b.get('label', b.get('section', ''))}",
                          f"  > {' '.join(b['text'].split())}", ""])
        for name, results in methods.items():
            prediction = results.get(key)
            status = f"`{prediction['verdict']}`, {', '.join(prediction['predicted_eids']) or '∅'}. {prediction['rationale_short']}" if prediction else "технический сбой"
            lines.append(f"- **{name}** — {status}")
            for correction in displayed_diff[name]:
                lines.append(f"  - Предлагаемое исправление — {correction}")
        participants[owner].extend(lines + [""])
    write_jsonl(assisted / "correction_drafts.jsonl", drafts)
    for owner, lines in participants.items():
        header = [f"# Проверка разметки · {owner}", "",
                  "Черновик, подготовленный с помощью ИИ. Здесь собраны исходные страницы, предлагаемые метки и расхождения с прогонами. Статус проверки участниками ещё не подтверждён.", ""]
        (ROOT / "reports" / f"review_{owner}.md").write_text("\n".join(header + lines), encoding="utf-8")
    metrics["proposed_changes"] = {name: {
        "verdict": sum(any(s.startswith("verdict:") for s in row["differences_from_model"][name]) for row in drafts),
        "evidence": sum(any(s.startswith("evidence:") for s in row["differences_from_model"][name]) for row in drafts),
        "technical_failure": sum("technical_failure" in row["differences_from_model"][name] for row in drafts),
    } for name in methods}
    (result_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    if final_rows:
        updated = score_final(inputs, methods, traces, variants, manifest)
        (result_dir / "final_metrics.json").write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared review packets for {len(participants)} participants and metrics for {len(inputs)} claims")


if __name__ == "__main__":
    main()
