import unittest
from kaizen.improvement import assess


class ContinuousImprovementTests(unittest.TestCase):
    def setUp(self):
        self.good = {
            "id": "KAIZEN-001", "hypothesis": "Decrease latency without sacrificing reliability",
            "baseline": 100, "candidate": 80, "direction": "lower",
            "evidence": ["reports/benchmark.json"],
            "guardrails": [
                {"name": "reliability", "baseline": "0.99", "candidate": "0.99", "direction": "higher"}
            ],
        }

    def test_benefit_is_not_release_approval(self):
        result = assess(self.good)
        self.assertEqual(result["status"], "ELIGIBLE_FOR_REVIEW")
        self.assertFalse(result["release_approved"])

    def test_primary_regression_blocks(self):
        self.good["candidate"] = 120
        self.assertEqual(assess(self.good)["status"], "BLOCK_REGRESSION")

    def test_reliability_regression_vetoes_speed(self):
        self.good["guardrails"][0]["candidate"] = "0.98"
        self.assertEqual(assess(self.good)["status"], "BLOCK_REGRESSION")

    def test_no_improvement_cannot_pass(self):
        self.good["candidate"] = 100
        self.assertEqual(assess(self.good)["status"], "NO_IMPROVEMENT")

    def test_missing_guardrails_fail_closed(self):
        self.good["guardrails"] = []
        self.assertEqual(assess(self.good)["status"], "BLOCK")

    def test_nan_is_rejected(self):
        self.good["candidate"] = float("nan")
        self.assertIn("primary:metric-invalid", assess(self.good)["errors"])

    def test_unverified_evidence_is_not_sufficient(self):
        self.good["evidence"] = []
        self.assertEqual(assess(self.good)["status"], "BLOCK")

    def test_boolean_is_not_a_metric(self):
        self.good["candidate"] = True
        self.assertEqual(assess(self.good)["status"], "BLOCK")

    def test_strange_guardrail_rejected(self):
        self.good["guardrails"] = ["not a metric"]
        self.assertEqual(assess(self.good)["status"], "BLOCK")


if __name__ == "__main__":
    unittest.main()
