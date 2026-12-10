import copy
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.paper_loader import load_paper
from src.validation import ROOT, check_eids, index, read_jsonl, write_jsonl


# Each row records a claim grounded in the original paper and a separate AI-assisted reference.
CLAIMS = [
    ("mme_01", "MME_COT", "dataset_composition", "§3 and Table 1, PDF p. 4",
     "MME-CoT contains 1,130 questions and 3,865 key-step annotations.",
     ["p04b002", "p04b003"], "Table 1 gives both benchmark totals.",
     "There are 3,865 annotated key steps across the 1,130 questions in MME-CoT."),
    ("mme_02", "MME_COT", "numerical_performance", "§4.2 and Table 2, PDF p. 8",
     "Kimi k1.5 achieves a CoT Quality F1 score of 64.2 on MME-CoT.",
     ["p08b017"], "The Kimi k1.5 row reports 64.2 in the F1 column.",
     "On MME-CoT, the chain-of-thought quality F1 for Kimi k1.5 is 64.2."),
    ("mme_03", "MME_COT", "model_comparison", "§4.2, ‘Models with reflection’, and Table 2, PDF p. 8",
     "QVQ-72B exceeds its base model Qwen2-VL-72B by 5.8 points in CoT Quality F1 on MME-CoT.",
     ["p08b011", "p08b013"], "The two F1 values are 56.2 for the base model and 62.0 for QVQ-72B, a 5.8-point gap.",
     "The MME-CoT CoT Quality F1 of QVQ-72B is 5.8 points higher than that of its base model, Qwen2-VL-72B."),
    ("mme_04", "MME_COT", "robustness", "§4.2, ‘CoT impairs perception task performance’, PDF p. 9; Table 2, PDF p. 8",
     "InternVL2.5-8B has a stability score of -6.8 points on MME-CoT perception tasks.",
     ["p08b007"], "Table 2 lists -6.8 in Stability for InternVL2.5-8B. This uses the reported metric column.",
     "For perception on MME-CoT, the stability metric reported for InternVL2.5-8B is negative 6.8 points."),
    ("mme_05", "MME_COT", "efficiency", "§4.2, ‘Reflection often fails to help’, PDF p. 9; Table 2, PDF p. 8",
     "Both QVQ-72B and Virgo-72B obtain reflection quality scores of about 60% on MME-CoT.",
     ["p08b012", "p08b013"], "Table 2 reports 61.7 for QVQ-72B and 60.6 for Virgo-72B, both close to 60%.", None),
    ("mme_06", "MME_COT", "robustness", "§4.2 and Table 2, PDF p. 8",
     "Both the 8B and 78B versions of InternVL2.5-MPO have positive average robustness scores on MME-CoT.",
     ["p08b009", "p08b010"], "The Average Robustness values are 0.6 and 0.2, respectively. Stability is a separate column.", None),
    ("cub_01", "CUB", "dataset_composition", "§3 and Table 1, PDF p. 3",
     "The CUB NQ test split contains 4,945 samples.", ["p03b004"],
     "Table 1 lists 4,945 samples in the NQ test row, versus 198 in the development split.",
     "CUB includes 4,945 NQ examples in its test partition."),
    ("cub_02", "CUB", "dataset_composition", "§3 and Table 1, PDF p. 3",
     "In the CUB DRUID test split, 56.1% of contexts are conflicting and 0.4% are irrelevant.", ["p03b006"],
     "The DRUID test row gives 56.1% in the Conflicting column and 0.4% in the Irrelevant column.",
     "Conflicting contexts make up 56.1% of the DRUID test data in CUB, whereas 0.4% are irrelevant."),
    ("cub_03", "CUB", "model_comparison", "§6.3 and Table 3, PDF p. 8",
     "On CounterFact, Qwen 32B with Prompting has faithfulness 100.0 and robustness 80.67 in the Pareto frontier analysis.",
     ["p08b001"], "The CounterFact row for the Qwen 32B and Prompting pair contains those two different scores.",
     "The CounterFact Pareto frontier lists Qwen 32B with Prompting at 100.0 faithfulness and 80.67 robustness."),
    ("cub_04", "CUB", "robustness", "§6.3 and Table 3, PDF p. 8",
     "On the DRUID Pareto frontier, Qwen 1.5B with COIECD reaches robustness 100.0 at faithfulness 46.33.",
     ["p08b012"], "The DRUID row for Qwen 1.5B and COIECD reports 100.0 robustness and 46.33 faithfulness.",
     "For DRUID, the Pareto analysis reports 46.33 faithfulness and 100.0 robustness for Qwen 1.5B using COIECD."),
    ("cub_05", "CUB", "numerical_performance", "Appendix, Table 8, PDF p. 19",
     "For Qwen2.5 1.5B-I, multi-agent relevance assessment accuracy on conflicting CounterFact contexts is 24.25%.",
     ["p19b001"], "The Conflict column for the Qwen2.5 1.5B-I CounterFact row gives 24.25%; All gives 74.23%.", None),
    ("cub_06", "CUB", "method_comparison", "§6.2, PDF p. 7; Figure 3, PDF p. 6",
     "PH3 +context improves over Regular in conflicting contexts but underperforms Regular in irrelevant contexts in CUB.",
     ["p07b005"], "The Figure 3 analysis in §6.2 explicitly describes this trade-off across context types.", None),
]


def main():
    submission = ROOT / "data/submission"
    robustness = ROOT / "data/robustness"
    reference_dir = ROOT / "data/assisted"
    inputs, reference, owned, variants, manifest = [], [], [], [], []
    for instance, paper_id, kind, location, claim, bids, rationale, paraphrase in CLAIMS:
        path = f"data/papers/{paper_id}.json"
        row = {"instance_id": instance, "paper_id": paper_id, "article_path": path,
               "claim": {"text": claim, "claim_type": kind, "source_location": location}}
        paper = load_paper(row)
        source = {"instance_id": instance, "verdict": "warranted", "supporting_eids": bids,
                  "rationale": rationale, "provenance": "assistant_checked_against_pdf_text",
                  "human_reviewed": False}
        check_eids(source, paper, field="supporting_eids")
        inputs.append(row)
        reference.append(source)
        owned.append({"instance_id": instance, "assigned_to": "student_01" if paper_id == "MME_COT" else "student_02"})
        if paraphrase:
            for change in ("claim_paraphrase", "article_format"):
                variant = copy.deepcopy(row)
                variant["instance_id"] = f"{instance}_{change}"
                if change == "claim_paraphrase":
                    variant["claim"]["text"] = paraphrase
                else:
                    variant["article_path"] = f"data/robustness/papers/{paper_id}_format.json"
                variants.append(variant)
                manifest.append({"source_instance_id": instance, "variant_instance_id": variant["instance_id"],
                                 "transformation": change, "semantic_equivalence_checked": False,
                                 "checked_by": None,
                                 "preparation": "assistant_paraphrase" if change == "claim_paraphrase" else "whitespace_only_verified"})
    manifest_path = robustness / "manifest.jsonl"
    previous = index(read_jsonl(manifest_path), "variant_instance_id") if manifest_path.is_file() else {}
    variant_path = robustness / "inputs.jsonl"
    old_inputs = read_jsonl(variant_path) if variant_path.is_file() else []
    if previous and old_inputs != variants:
        raise ValueError("Existing robustness inputs differ from the generated set; review the differences before replacing them")
    for row in manifest:
        old = previous.get(row["variant_instance_id"])
        if old and (old["source_instance_id"], old["transformation"]) == (row["source_instance_id"], row["transformation"]):
            row.update({name: old[name] for name in ("semantic_equivalence_checked", "checked_by")})
    for paper_id in sorted({row["paper_id"] for row in inputs}):
        file = ROOT / f"data/papers/{paper_id}.json"
        article = json.loads(file.read_text(encoding="utf-8"))
        for block in article["blocks"]:
            original = block["text"]
            block["text"] = re.sub(r"\s+", "  ", original).replace(" | ", " \n| ")
            assert original.split() == block["text"].split()
        (robustness / "papers" / f"{paper_id}_format.json").write_text(
            json.dumps(article, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(submission / "inputs.jsonl", inputs)
    write_jsonl(reference_dir / "reference_annotations.jsonl", reference)
    write_jsonl(reference_dir / "assignments.jsonl", owned)
    write_jsonl(variant_path, variants)
    write_jsonl(manifest_path, manifest)
    print(f"Prepared {len(inputs)} claims, {len(reference)} proposed references and {len(variants)} transformations")


if __name__ == "__main__":
    main()
