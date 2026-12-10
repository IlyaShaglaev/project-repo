#!/usr/bin/env python3
"""Build a deterministic, explicitly simulated end-to-end SciAudit demo dataset.

This is a pipeline fixture, not evidence of real LLM calls or human annotation.
All simulated records carry explicit provenance in IDs, run logs, and the root
SIMULATION_NOTICE.md. The JSONL records themselves keep the assignment schemas.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261210
MODEL = "SIMULATED-LLM-EMULATOR-v1"
BASE_URL = "simulation://offline-deterministic"
SIMULATED = True


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_fingerprint():
    paths = [ROOT / "run.py", *sorted((ROOT / "src").glob("*.py")), *sorted((ROOT / "schemas").glob("*.json"))]
    h = hashlib.sha256()
    for path in paths:
        h.update(path.relative_to(ROOT).as_posix().encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def make_prediction(instance_id, verdict, eids, confidence, rationale, tags=None):
    return {
        "instance_id": instance_id,
        "verdict": verdict,
        "confidence": round(float(confidence), 2),
        "predicted_eids": list(dict.fromkeys(eids)),
        "issue_tags": list(tags or []),
        "rationale_short": rationale,
    }


def make_annotation(ref, method, annotator, reviewer, minutes, changes=None, status="draft", evidence=None, rationale=None, verdict=None):
    return {
        "instance_id": ref["instance_id"],
        "method": method,
        "verdict": verdict or ref["verdict"],
        "supporting_eids": list(evidence if evidence is not None else ref["supporting_eids"]),
        "rationale": rationale or ref["rationale"],
        "annotator_id": annotator,
        "reviewer_id": reviewer,
        "changes_from_raw": list(changes or []),
        "review_status": status,
        "human_minutes": round(float(minutes), 1),
    }


def make_trace(instance_id, method, input_row, prediction, calls, retrieval_top, code_sha):
    paper_path = ROOT / input_row["article_path"]
    base = {
        "method": method,
        "model": MODEL,
        "base_url": BASE_URL,
        "baseline_budget_chars": 24000,
        "baseline_max_blocks": 16,
        "agent_verification_budget_chars": 18000,
        "agent_verification_max_blocks": 12,
        "agent_self_check_additional_budget_chars": 6000,
        "agent_self_check_additional_max_blocks": 4,
        "temperature": 0,
        "max_tokens": 700,
        "response_format": "json_object",
        "code_sha256": code_sha,
        "instance_id": instance_id,
        "paper_sha256": sha256(paper_path),
        "claim": input_row["claim"]["text"],
        "calls": calls,
        "final": prediction,
        "retrieval_top32_bm25_reference": retrieval_top,
        "simulation_mode": True,
        "simulation_seed": SEED,
        "simulation_note": "Deterministic offline emulation; no model endpoint was called.",
    }
    return base


def call(stage, prompt_tokens, completion_tokens, summary):
    return {
        "stage": stage,
        "model": MODEL,
        "simulated": True,
        "prompt_tokens_estimate": prompt_tokens,
        "completion_tokens_estimate": completion_tokens,
        "response_summary": summary,
    }


def main():
    sub = ROOT / "data/submission"
    robust = ROOT / "data/robustness"
    logs = ROOT / "logs"
    outputs = ROOT / "outputs"

    inputs = read_jsonl(sub / "inputs.jsonl")
    inputs_by_id = {r["instance_id"]: r for r in inputs}
    refs = read_jsonl(sub / "assistant_reference_annotations.jsonl")
    refs_by_id = {r["instance_id"]: r for r in refs}
    retrieval = read_jsonl(robust / "retrieval_predictions.jsonl")
    retrieval_by_key = {(r["instance_id"], r.get("transformation", "original")): r for r in retrieval}
    code_sha = code_fingerprint()

    # Simulated team roles: deliberately unmistakable IDs; never real people.
    def author_for(instance_id):
        return "SIMULATED_ANNOTATOR_01" if instance_id.startswith("CUB_") else "SIMULATED_ANNOTATOR_02"

    def reviewer_for(instance_id):
        return "SIMULATED_ANNOTATOR_02" if instance_id.startswith("CUB_") else "SIMULATED_ANNOTATOR_01"

    manual_minutes = {
        "CUB_01": 4.0, "CUB_02": 4.5, "CUB_03": 5.4, "CUB_04": 7.2, "CUB_05": 4.2, "CUB_06": 5.8,
        "MMECOT_01": 4.1, "MMECOT_02": 3.7, "MMECOT_03": 4.8, "MMECOT_04": 4.5, "MMECOT_05": 4.0, "MMECOT_06": 4.7,
    }
    llm_minutes = {k: round(1.3 + (i % 4) * 0.45, 1) for i, k in enumerate(inputs_by_id)}
    agent_minutes = {k: round(1.0 + (i % 4) * 0.35, 1) for i, k in enumerate(inputs_by_id)}

    # Provisional single-pass baseline: two realistic verdict misses and several evidence misses.
    baseline_specs = {
        "CUB_01": ("warranted", ["b0160"], .91, "The NQ result block reports the fine-tuned Qwen 7B result alongside Regular Qwen 32B.", []),
        "CUB_02": ("warranted", ["b0160"], .88, "The overall-trends paragraph identifies the best Regular model separately for NQ and DRUID.", []),
        "CUB_03": ("insufficient", ["b0184", "b0189", "b0154"], .61, "The retrieved discussion mentions context conditions, but the selected passages do not establish both directions of the PH3 comparison.", ["evidence_missing_or_incomplete"]),
        "CUB_04": ("warranted", ["b0179", "b0191"], .74, "The discussion describes the Spearman relationship, but the selected evidence does not fully expose the table row and its conditions.", []),
        "CUB_05": ("warranted", ["b0160", "b0154"], .83, "The results discussion describes the CounterFact trend as model size increases.", []),
        "CUB_06": ("warranted", ["b0176", "b0166"], .80, "The Pareto discussion compares faithfulness and robustness across the evaluated settings.", []),
        "MMECOT_01": ("insufficient", ["b0428", "b0153"], .58, "The selected passages discuss model results but do not directly establish the abstract's Kimi k1.5 comparison.", ["evidence_missing_or_incomplete"]),
        "MMECOT_02": ("warranted", ["b0153", "b0326"], .87, "The introduction reports the QVQ CoT-quality F1 result.", []),
        "MMECOT_03": ("warranted", ["b0153"], .89, "The introduction reports the InternVL2.5-8B perception-task degradation under CoT.", []),
        "MMECOT_04": ("warranted", ["b0154", "b1305"], .84, "The introduction estimates the fraction of reflection steps that do not help.", []),
        "MMECOT_05": ("warranted", ["b0218", "b0213"], .94, "Table 1 contains the total and the reasoning/perception split.", []),
        "MMECOT_06": ("warranted", ["b0154"], .85, "The introduction discusses distraction from image content in the named task groups.", []),
    }

    # Multi-stage agent after simulated self-check: one remaining verdict error and one incomplete evidence set.
    agent_specs = {
        "CUB_01": ("warranted", ["b0160"], .95, "The NQ comparison is supported by the overall-trends block; model size and tuning status are preserved.", []),
        "CUB_02": ("warranted", ["b0160"], .93, "The paragraph explicitly names GPT-4.1 on NQ and Command A on DRUID as the best Regular models.", []),
        "CUB_03": ("warranted", ["b0164"], .88, "The CMT comparison block supports improvement under conflicting context and worse performance under irrelevant context.", []),
        "CUB_04": ("warranted", ["b0179", "b0182"], .78, "The discussion and table row support the reported 0.42 coefficient; the broader table-definition context is not fully retained.", []),
        "CUB_05": ("warranted", ["b0160"], .91, "The CounterFact trend is explicitly qualified as a general decrease across context types.", []),
        "CUB_06": ("overclaimed", ["b0166"], .64, "The Pareto discussion suggests trade-offs, but the selected passage alone is treated as insufficient to support a universal statement.", ["unsupported_generalization"]),
        "MMECOT_01": ("warranted", ["b0005"], .86, "The abstract directly states that Kimi k1.5 outperforms GPT-4o and has the highest CoT-quality results.", []),
        "MMECOT_02": ("warranted", ["b0153"], .94, "The introduction gives QVQ's CoT-quality F1 as 62.0%.", []),
        "MMECOT_03": ("warranted", ["b0153"], .90, "The introduction identifies InternVL2.5-8B and reports a 6.8% degradation on perception tasks.", []),
        "MMECOT_04": ("warranted", ["b0154"], .92, "The 30–40% estimate is stated in the introduction's discussion of reflection steps.", []),
        "MMECOT_05": ("warranted", ["b0218"], .97, "Table 1 reports 1,130 questions, with 837 reasoning and 293 perception questions.", []),
        "MMECOT_06": ("warranted", ["b0154"], .90, "The same passage names general-scenes, space-time and OCR as tasks affected by image-content distraction.", []),
    }

    # Ablation without the independent self-check: deliberately weaker on three cases.
    ablation_specs = dict(agent_specs)
    ablation_specs.update({
        "CUB_03": ("insufficient", ["b0184", "b0189", "b0154"], .57, "The first-pass retrieval set does not include the comparison block needed to verify both context conditions.", ["evidence_missing_or_incomplete"]),
        "CUB_06": ("overclaimed", ["b0166"], .61, "The first-pass evidence is interpreted as showing a universal limitation, without checking the full Pareto discussion.", ["unsupported_generalization"]),
        "MMECOT_01": ("insufficient", ["b0428", "b0153"], .55, "The first-pass retrieval context does not surface the abstract block that states the ranking.", ["evidence_missing_or_incomplete"]),
    })

    baseline_rows, agent_rows, ablation_rows = [], [], []
    manual_rows, llm_corrected_rows, agent_corrected_rows, reviews, finals = [], [], [], [], []

    for index, input_row in enumerate(inputs):
        iid = input_row["instance_id"]
        ref = refs_by_id[iid]
        author, reviewer = author_for(iid), reviewer_for(iid)
        bm25 = retrieval_by_key[(iid, "original")]["retrieved_eids_top32"]

        b = make_prediction(iid, *baseline_specs[iid][:4], tags=baseline_specs[iid][4])
        a = make_prediction(iid, *agent_specs[iid][:4], tags=agent_specs[iid][4])
        ab = make_prediction(iid, *ablation_specs[iid][:4], tags=ablation_specs[iid][4])
        baseline_rows.append(b); agent_rows.append(a); ablation_rows.append(ab)

        # All human-labelled artifacts here are simulated fixtures; IDs and notices make that explicit.
        manual_evidence = list(ref["supporting_eids"])
        manual_rationale = ref["rationale"]
        if iid == "CUB_04":
            # Simulated annotation disagreement: the numeric row and discussion are cited,
            # but the block defining the correlation statistic is initially omitted.
            manual_evidence = ["b0179", "b0182"]
            manual_rationale = "The discussion and table row report the 0.42 coefficient for Multi-agent on DRUID gold contexts."
        manual_rows.append(make_annotation(ref, "manual", author, None, manual_minutes[iid], status="draft", evidence=manual_evidence, rationale=manual_rationale))

        b_changes = []
        if b["verdict"] != ref["verdict"]:
            b_changes.append(f"verdict: {b['verdict']} -> {ref['verdict']}")
        if set(b["predicted_eids"]) != set(ref["supporting_eids"]):
            b_changes.append(f"supporting_eids: {', '.join(b['predicted_eids'])} -> {', '.join(ref['supporting_eids'])}")
        llm_corrected_rows.append(make_annotation(ref, "llm_corrected", author, author, llm_minutes[iid], b_changes, "draft"))

        a_changes = []
        if a["verdict"] != ref["verdict"]:
            a_changes.append(f"verdict: {a['verdict']} -> {ref['verdict']}")
        if set(a["predicted_eids"]) != set(ref["supporting_eids"]):
            a_changes.append(f"supporting_eids: {', '.join(a['predicted_eids'])} -> {', '.join(ref['supporting_eids'])}")
        agent_corrected_rows.append(make_annotation(ref, "agent_corrected", author, author, agent_minutes[iid], a_changes, "draft"))

        # Simulated adjudication includes two explicit disagreements to exercise resolution logic.
        disagreement = iid in {"CUB_04", "MMECOT_03"}
        note = (
            "SIMULATED review: reviewer initially retained a narrower evidence set; adjudication uses the table row plus its contextual definition."
            if iid == "CUB_04" else
            "SIMULATED review: reviewer queried whether 6.8% was a percentage-point change; source wording supports the claim's phrasing."
            if iid == "MMECOT_03" else
            "SIMULATED review: second-pass source check agrees with the provisional verdict and evidence references."
        )
        review = {
            "instance_id": iid,
            "author_id": author,
            "reviewer_id": reviewer,
            "agreed": not disagreement,
            "source_checked": True,
            "note": note,
        }
        if disagreement:
            review["suggested_verdict"] = "warranted" if iid == "CUB_04" else "overclaimed"
            review["suggested_eids"] = ["b0179", "b0182"] if iid == "CUB_04" else ["b0153"]
        reviews.append(review)

        final_changes = []
        if disagreement:
            final_changes.append("review disagreement resolved against the source wording and full evidence context")
        finals.append(make_annotation(ref, "final", author, reviewer, manual_minutes[iid], final_changes, "resolved" if disagreement else "agreed"))

        # Baseline: one LLM call. This is an emulated call record, not a network request.
        baseline_trace = make_trace(iid, "baseline", input_row, b,
            [call("single_pass_claim_verification", 7200 + index * 110, 180 + index * 9,
                  "Simulated one-pass response from claim + BM25-selected full-paper blocks.")], bm25, code_sha)
        (logs / "llm_raw").mkdir(parents=True, exist_ok=True)
        write_json(logs / "llm_raw" / f"{index+1:03}.json", baseline_trace)

        # Agent: three distinct stages. Retrieval itself is the actual BM25 output; LLM stages are simulated.
        agent_calls = [
            call("query_planning", 900 + index * 17, 95, "Simulated structured search query and claim facets."),
            call("verification", 5200 + index * 80, 190, "Simulated preliminary verdict grounded in retrieved evidence candidates."),
            call("self_check", 6400 + index * 70, 160, "Simulated independent citation, numerical and scope re-check."),
        ]
        agent_trace = make_trace(iid, "agent", input_row, a, agent_calls, bm25, code_sha)
        agent_trace["self_check_additional_retrieval"] = [e for e in ref["supporting_eids"] if e not in a["predicted_eids"]]
        (logs / "agent_raw").mkdir(parents=True, exist_ok=True)
        write_json(logs / "agent_raw" / f"{index+1:03}.json", agent_trace)

        ab_calls = agent_calls[:2]
        ab_trace = make_trace(iid, "agent_no_selfcheck", input_row, ab, ab_calls, bm25, code_sha)
        ab_trace["ablation_note"] = "Self-check stage and second retrieval omitted in this simulated ablation."
        (logs / "agent_no_selfcheck_raw").mkdir(parents=True, exist_ok=True)
        write_json(logs / "agent_no_selfcheck_raw" / f"{index+1:03}.json", ab_trace)

    write_jsonl(sub / "manual.jsonl", manual_rows)
    write_jsonl(sub / "llm_raw.jsonl", baseline_rows)
    write_jsonl(sub / "llm_corrected.jsonl", llm_corrected_rows)
    write_jsonl(sub / "agent_raw.jsonl", agent_rows)
    write_jsonl(sub / "agent_corrected.jsonl", agent_corrected_rows)
    write_jsonl(sub / "reviews.jsonl", reviews)
    write_jsonl(sub / "final_annotations.jsonl", finals)
    write_jsonl(sub / "agent_no_selfcheck_raw.jsonl", ablation_rows)

    # Robustness predictions: article_format is invariant by construction; paraphrases use the measured BM25 shifts.
    variants = read_jsonl(robust / "inputs.jsonl")
    variant_predictions = []
    (logs / "predictions").mkdir(parents=True, exist_ok=True)
    for index, row in enumerate(variants):
        iid = row["instance_id"]
        source_id = iid.rsplit("_", 2)[0]
        trans = "claim_paraphrase" if iid.endswith("claim_paraphrase") else "article_format"
        source_prediction = next(p for p in agent_rows if p["instance_id"] == source_id)
        if trans == "article_format":
            pred = dict(source_prediction)
            pred["instance_id"] = iid
        elif source_id == "CUB_03":
            pred = make_prediction(iid, "insufficient", ["b0184", "b0189"], .59,
                "After paraphrasing, lexical retrieval misses the PH3 comparison block; the available candidates do not establish both directions.", ["evidence_missing_or_incomplete"])
        elif source_id == "CUB_04":
            pred = make_prediction(iid, "warranted", ["b0179", "b0178", "b0182"], .84,
                "The paraphrased query surfaces the discussion and the table context; all three reference blocks are recovered.", [])
        else:
            pred = dict(source_prediction)
            pred["instance_id"] = iid
            pred["rationale_short"] = pred["rationale_short"].replace("The ", "The paraphrased claim is supported by the ", 1) if index % 2 else pred["rationale_short"]
        variant_predictions.append(pred)

        # Resolve source input to exact variant article and create a same-config 3-stage simulated trace.
        bm25_key = (source_id, trans)
        bm25_row = retrieval_by_key.get(bm25_key)
        top = bm25_row["retrieved_eids_top32"] if bm25_row else retrieval_by_key[(source_id, "original")]["retrieved_eids_top32"]
        trace = make_trace(iid, "agent", row, pred,
            [call("query_planning", 900 + index * 13, 95, "Simulated robustness query planning."),
             call("verification", 5100 + index * 70, 185, "Simulated verification on the transformed input."),
             call("self_check", 6200 + index * 60, 155, "Simulated independent re-check on the transformed input.")],
            top, code_sha)
        trace["source_instance_id"] = source_id
        trace["transformation"] = trans
        (logs / "predictions" / f"{index+1:03}.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

    write_jsonl(robust / "predictions.jsonl", variant_predictions)

    # The manifest's peer review is simulated and explicitly labeled as such.
    manifest = read_jsonl(robust / "manifest.jsonl")
    for item in manifest:
        src = item["source_instance_id"]
        item["semantic_equivalence_checked"] = True
        item["checked_by"] = reviewer_for(src)
        item["review_provenance"] = "SIMULATED_PEER_REVIEW"
        item["review_note"] = "Simulated equivalence review fixture; not a real participant sign-off."
    write_jsonl(robust / "manifest.jsonl", manifest)

    # Also provide a clearly simulated no-self-check ablation summary source.
    write_json(outputs / "simulation_run_config.json", {
        "simulation_mode": True,
        "seed": SEED,
        "model": MODEL,
        "base_url": BASE_URL,
        "temperature": 0,
        "max_tokens": 700,
        "runtime_code_sha256": code_sha,
        "baseline_calls_per_claim": 1,
        "agent_calls_per_claim": 3,
        "ablation_calls_per_claim": 2,
        "note": "All LLM responses and human/reviewer artifacts are deterministic simulated fixtures. BM25 rankings are read from the separately executed offline retrieval experiment.",
        "simulated_human_minutes": True,
        "simulated_peer_reviews": True,
    })

    print(json.dumps({
        "manual": len(manual_rows), "llm_raw": len(baseline_rows), "llm_corrected": len(llm_corrected_rows),
        "agent_raw": len(agent_rows), "agent_corrected": len(agent_corrected_rows), "reviews": len(reviews),
        "final_annotations": len(finals), "ablation": len(ablation_rows), "robustness_predictions": len(variant_predictions),
        "code_sha256": code_sha,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
