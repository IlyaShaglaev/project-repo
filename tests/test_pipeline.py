import json
import unittest
from pathlib import Path

from src.agent import run_agent
from src.paper_loader import load_paper
from src.retrieval import rank, tokens
from src.validation import check_eids


class FakeLocalModel:
    def __init__(self):
        self.requests = []

    def predict(self, prompt, bids, trace):
        self.requests.append((prompt, bids))
        return {"verdict": "warranted", "confidence": .95, "predicted_eids": ["b003"],
                "issue_tags": [], "rationale_short": "Table 1 reports 82.0% accuracy."}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "data/examples/inputs.jsonl"
        self.row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
        self.paper = load_paper(self.row)

    def test_retrieval_ranks_result(self):
        top = rank(self.row["claim"]["text"], self.paper["blocks"], agent=True)[0][0]
        self.assertEqual(top["bid"], "b003")
        self.assertEqual(tokens("1,130 |\t 82.0\n percent"), tokens("1130 | 82.0 percent"))

    def test_agent_calls_self_check_separately(self):
        model = FakeLocalModel()
        trace = {}
        result = run_agent(self.row, self.paper, model, trace)
        self.assertEqual(len(model.requests), 2)
        self.assertIn("Preliminary answer", model.requests[1][0])
        self.assertEqual(result["predicted_eids"], ["b003"])
        self.assertEqual(trace["changed_fields"], [])

    def test_unknown_citation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            check_eids({"verdict": "warranted", "predicted_eids": ["b999"]}, self.paper)


if __name__ == "__main__":
    unittest.main()
