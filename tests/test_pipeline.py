import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.agent import predict
from src.retrieval import rank
from src.validation import schema, rows


class ProtocolTest(unittest.TestCase):
    def test_synthetic_protocol(self):
        row = rows("data/examples/inputs.jsonl")[0]
        paper = json.loads(Path(row["article_path"]).read_text(encoding="utf-8"))
        for method, count in (
            ("agent", 3),
            ("agent_no_selfcheck", 2),
            ("baseline", 1),
        ):
            calls = []

            def fixture(prompt, data, unused):
                calls.append(prompt)
                if "blocks" not in data:
                    return {"query": "Method Z Dataset A accuracy"}
                return dict(
                    verdict="warranted",
                    predicted_eids=[data["blocks"][0]["bid"]],
                    confidence=0.5,
                    rationale_short="Protocol fixture.",
                    issue_tags=[],
                )

            trace = {"calls": []}
            answer = predict(method, row, paper, trace, fixture)
            schema("prediction", {"instance_id": row["instance_id"], **answer})
            self.assertEqual(len(calls), count)
            self.assertEqual(trace["corpus_blocks"], len(paper["blocks"]))
            self.assertIn(answer["predicted_eids"][0], trace["context_ids"])
            if method == "agent":
                self.assertIn("counter_candidates", trace)
                self.assertIn("verification_context_ids", trace)
                self.assertIn("self_check_added_ids", trace)
            if method == "agent_no_selfcheck":
                self.assertEqual(trace["ablation"], "self_check_disabled")

    def test_all_claims_are_unlabelled_inputs(self):
        claims = rows("data/submission/inputs.jsonl")
        self.assertEqual(len({r["instance_id"] for r in claims}), 12)
        for row in claims:
            schema("input", row)
            self.assertNotIn("verdict", row)
            self.assertNotIn("evidence_pack", row)
            self.assertNotIn("allowed_evidence_ids", row)

    def test_full_corpora_and_retrieval(self):
        expected = {
            "CUB_01": "b0160",
            "CUB_02": "b0160",
            "CUB_03": "b0164",
            "CUB_04": "b0179",
            "CUB_05": "b0160",
            "CUB_06": "b0176",
        }
        claims = rows("data/submission/inputs.jsonl")
        for paper_id, pages, minimum_blocks in (
            ("CUB", 33, 800),
            ("MMECOT", 38, 1200),
        ):
            paper = json.loads(
                Path(f"data/papers/{paper_id}.json").read_text(encoding="utf-8")
            )
            bids = [b["bid"] for b in paper["blocks"]]
            self.assertEqual(len(bids), len(set(bids)))
            self.assertGreaterEqual(len(paper["blocks"]), minimum_blocks)
            self.assertEqual({b["page"] for b in paper["blocks"]}, set(range(1, pages + 1)))
            self.assertTrue(any(b["kind"] == "table" for b in paper["blocks"]))

        # Only the designated development paper is used for retrieval checks.
        # MME-CoT remains reserved for the final holdout evaluation.
        for row in claims:
            if row["paper_id"] != "CUB":
                continue
            paper = json.loads(
                Path(row["article_path"]).read_text(encoding="utf-8")
            )
            ranked = rank(paper["blocks"], row["claim"]["text"])
            top_ids = {block["bid"] for _, block in ranked[:16]}
            self.assertIn(expected[row["instance_id"]], top_ids)

    def test_robustness_setup_has_two_variants_for_eight_claims(self):
        manifest = rows("data/robustness/manifest.jsonl")
        variants = rows("data/robustness/inputs.jsonl")
        self.assertEqual(len(manifest), 16)
        self.assertEqual(len(variants), 16)
        self.assertEqual(
            {m["transformation"] for m in manifest},
            {"claim_paraphrase", "article_format"},
        )
        sources = {m["source_instance_id"] for m in manifest}
        self.assertEqual(len(sources), 8)
        for source in sources:
            self.assertEqual(
                sum(m["source_instance_id"] == source for m in manifest), 2
            )
        for item in manifest:
            if item["transformation"] == "article_format":
                self.assertTrue(item["bid_sequence_preserved"])
                self.assertTrue(item["normalized_text_equal"])
                original = json.loads(
                    Path(item["source_article_path"]).read_text(encoding="utf-8")
                )
                variant = json.loads(
                    Path(item["variant_article_path"]).read_text(encoding="utf-8")
                )
                self.assertEqual(
                    [b["bid"] for b in original["blocks"]],
                    [b["bid"] for b in variant["blocks"]],
                )
                for before, after in zip(original["blocks"], variant["blocks"]):
                    self.assertEqual(
                        " ".join(before["text"].split()),
                        " ".join(after["text"].split()),
                    )

    def test_assistant_reference_annotations_are_grounded(self):
        claims = {r["instance_id"]: r for r in rows("data/submission/inputs.jsonl")}
        annotations = rows("data/submission/assistant_reference_annotations.jsonl")
        self.assertEqual(len(annotations), 12)
        self.assertEqual({r["instance_id"] for r in annotations}, set(claims))
        for annotation in annotations:
            row = claims[annotation["instance_id"]]
            paper = json.loads(Path(row["article_path"]).read_text(encoding="utf-8"))
            bids = {block["bid"] for block in paper["blocks"]}
            self.assertTrue(set(annotation["supporting_eids"]).issubset(bids))
            block_by_id = {block["bid"]: block for block in paper["blocks"]}
            for location in annotation["evidence_locations"]:
                self.assertEqual(location["page"], block_by_id[location["bid"]]["page"])
                self.assertEqual(location["section"], block_by_id[location["bid"]].get("section", ""))
            self.assertEqual(annotation["verdict"], "warranted")
            self.assertEqual(annotation["provenance"], "assistant_source_review_provisional")
            self.assertEqual(annotation["human_adjudication"], "pending")

    def test_offline_retrieval_pilot_outputs(self):
        predictions = rows("data/robustness/retrieval_predictions.jsonl")
        self.assertEqual(len(predictions), 28)
        metrics = json.loads(Path("data/robustness/retrieval_metrics.json").read_text(encoding="utf-8"))
        self.assertEqual(metrics["original_all_12"]["@32"]["micro_recall"], 1.0)
        self.assertEqual(metrics["robustness_transformations"]["article_format"]["ranked_top12_exact_match_rate"], 1.0)
        self.assertEqual(metrics["robustness_transformations"]["claim_paraphrase"]["n"], 8)
        case = next(x for x in metrics["per_case"] if x["source_instance_id"] == "CUB_03" and x["transformation"] == "claim_paraphrase")
        self.assertEqual(case["variant_support_ranks"]["b0164"], 21)

    def test_robustness_evaluator(self):
        spec = importlib.util.spec_from_file_location(
            "robustness_module", "scripts/robustness.py"
        )
        robustness = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(robustness)
        with tempfile.TemporaryDirectory() as temp:
            robustness.DIR = Path(temp)
            source_inputs = {
                row["instance_id"]: row
                for row in rows("data/submission/inputs.jsonl")
            }
            variant_inputs = rows("data/robustness/inputs.jsonl")
            actual_manifest = rows("data/robustness/manifest.jsonl")
            source_ids = sorted({row["source_instance_id"] for row in actual_manifest})

            originals, variants, gold, manual, manifest = [], [], [], [], []
            config = {
                "method": "agent",
                "model": "test-model",
                "base_url": "http://localhost:11434/v1",
                "baseline_budget_chars": 24000,
                "baseline_max_blocks": 16,
                "agent_verification_budget_chars": 18000,
                "agent_verification_max_blocks": 12,
                "agent_self_check_additional_budget_chars": 6000,
                "agent_self_check_additional_max_blocks": 4,
                "temperature": 0,
                "max_tokens": 700,
                "response_format": "json_object",
                "code_sha256": "test-code-sha",
            }
            original_logs = Path(temp) / "original_logs"
            variant_logs = Path(temp) / "variant_logs"
            original_logs.mkdir()
            variant_logs.mkdir()

            def evidence_id(input_row):
                paper = json.loads(
                    Path(input_row["article_path"]).read_text(encoding="utf-8")
                )
                return paper["blocks"][0]["bid"]

            authors = {}
            for index, source_id in enumerate(source_ids):
                author = "student_A" if index % 2 == 0 else "student_B"
                reviewer = "student_B" if author == "student_A" else "student_A"
                authors[source_id] = (author, reviewer)
                bid = evidence_id(source_inputs[source_id])
                manual.append({
                    "instance_id": source_id,
                    "verdict": "warranted",
                    "supporting_eids": [bid],
                    "rationale": "Synthetic test annotation.",
                    "annotator_id": author,
                    "reviewer_id": None,
                    "changes_from_raw": [],
                    "review_status": "draft",
                    "human_minutes": 1.0,
                    "method": "manual",
                })
                gold.append({
                    "instance_id": source_id,
                    "verdict": "warranted",
                    "supporting_eids": [bid],
                    "rationale": "Synthetic test consensus.",
                    "annotator_id": author,
                    "reviewer_id": reviewer,
                    "changes_from_raw": [],
                    "review_status": "agreed",
                    "human_minutes": 1.0,
                    "method": "final",
                })
                originals.append({
                    "instance_id": source_id,
                    "verdict": "warranted",
                    "confidence": 0.9,
                    "predicted_eids": [bid],
                    "issue_tags": [],
                    "rationale_short": "The result is supported.",
                })
                (original_logs / f"{index + 1:03}.json").write_text(
                    json.dumps({
                        "instance_id": source_id,
                        **config,
                        "calls": [{"model": "test-model"} for _ in range(3)],
                    }),
                    encoding="utf-8",
                )

            for index, item in enumerate(actual_manifest):
                source_id = item["source_instance_id"]
                variant_id = item["variant_instance_id"]
                reviewer = authors[source_id][1]
                variant_input = next(row for row in variant_inputs if row["instance_id"] == variant_id)
                bid = evidence_id(variant_input)
                manifest.append({
                    **item,
                    "semantic_equivalence_checked": True,
                    "checked_by": reviewer,
                })
                variants.append({
                    "instance_id": variant_id,
                    "verdict": "warranted",
                    "confidence": 0.9,
                    "predicted_eids": [bid],
                    "issue_tags": [],
                    "rationale_short": "The result is supported.",
                })
                (variant_logs / f"{index + 1:03}.json").write_text(
                    json.dumps({
                        "instance_id": variant_id,
                        **config,
                        "calls": [{"model": "test-model"} for _ in range(3)],
                    }),
                    encoding="utf-8",
                )

            (robustness.DIR / "manifest.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in manifest),
                encoding="utf-8",
            )
            (robustness.DIR / "inputs.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in variant_inputs),
                encoding="utf-8",
            )
            paths = {}
            for name, data in (
                ("original.jsonl", originals),
                ("variants.jsonl", variants),
                ("gold.jsonl", gold),
                ("manual.jsonl", manual),
            ):
                paths[name] = Path(temp) / name
                paths[name].write_text(
                    "".join(json.dumps(row) + "\n" for row in data),
                    encoding="utf-8",
                )

            with contextlib.redirect_stdout(io.StringIO()):
                result = robustness.evaluate(
                    paths["original.jsonl"],
                    paths["variants.jsonl"],
                    paths["gold.jsonl"],
                    paths["manual.jsonl"],
                    original_logs,
                    variant_logs,
                )
            self.assertEqual(result["source_claim_count"], 8)
            self.assertEqual(result["variant_count"], 16)
            for transformation in robustness.TRANSFORMATIONS:
                metrics = result["results"][transformation]
                self.assertEqual(metrics["verdict_unchanged"]["value"], 1.0)
                self.assertEqual(metrics["evidence_after"]["precision"]["value"], 1.0)
                self.assertEqual(metrics["accuracy_after"]["value"], 1.0)


if __name__ == "__main__":
    unittest.main()
