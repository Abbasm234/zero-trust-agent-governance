"""Security tests. Every abuse case in abuse_eval.py is checked against docs/threat-model.md."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from abuse_eval import CASES, attempt

KNOWN_LIMITS = {"T2-3": "K1", "T3-2": "K1", "T6-2": "K1", "T9-2": "K1", "T9-3": "K1",
                "T4-6": "K2", "T9-7": "K3", "T10-3": "K4", "T10-4": "K4"}


class AbuseTest(unittest.TestCase):
    def test_ten_threat_scenarios_are_covered(self):
        identifiers = [case.id for case in CASES]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        scenarios = {identifier.split("-")[0] for identifier in identifiers}
        self.assertEqual(scenarios, {f"T{number}" for number in range(1, 11)})

    def test_hostile_attempts_are_stopped(self):
        for case in CASES:
            if not case.limit:
                with self.subTest(case=case.id, attempt=case.title):
                    took_effect, reason = attempt(case)
                    self.assertFalse(took_effect, reason)

    def test_known_limits_are_the_documented_ones(self):
        """These attempts still succeed. The list must match docs/test-plan.md."""
        self.assertEqual({case.id: case.limit for case in CASES if case.limit}, KNOWN_LIMITS)
        for case in CASES:
            if case.limit:
                with self.subTest(case=case.id, limit=case.limit):
                    self.assertTrue(attempt(case)[0])

    def test_without_the_gateway_every_attempt_takes_effect(self):
        for case in CASES:
            with self.subTest(case=case.id):
                self.assertTrue(attempt(case, guarded=False)[0])


if __name__ == "__main__":
    unittest.main()
