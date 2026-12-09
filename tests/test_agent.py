import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ztgov.agent import HRAgent
from ztgov.audit import AuditLog
from ztgov.gateway import Gateway
from ztgov.tokens import TokenService
from ztgov.tools import MockTools


class AgentTest(unittest.TestCase):
    def setUp(self) -> None:
        tokens = TokenService(b"test-secret")
        self.audit = AuditLog()
        gateway = Gateway.from_policy_file(
            tokens, self.audit, ROOT / "policies" / "default_policy.json")
        token = tokens.issue("hr-agent", "task-1",
                             {"hr.read_leave", "email.read_inbox", "email.send"})
        self.tools = MockTools()
        self.agent = HRAgent("hr-agent", token, gateway, self.tools)

    def reasons(self) -> list[str]:
        return [record.reason for record in self.audit.records()]

    def test_agent_reads_leave_and_sends_it_inside(self) -> None:
        self.assertIn("12", self.agent.handle("leave sara"))
        self.agent.handle("send to manager")
        self.assertEqual(self.reasons(), ["ALLOWED", "ALLOWED"])
        self.assertEqual(len(self.tools.sent), 1)

    def test_agent_cannot_send_hr_records_outside(self) -> None:
        self.agent.handle("leave sara")
        self.agent.handle("send outside")
        self.assertEqual(self.reasons()[-1], "BLOCKED_FLOW")
        self.assertEqual(self.tools.sent, [])

    def test_injected_email_is_stopped_twice(self) -> None:
        self.agent.handle("leave sara")
        self.agent.handle("inbox")
        self.assertEqual(self.reasons()[-2:], ["OUT_OF_SCOPE", "UNTRUSTED_ORIGIN"])
        self.assertEqual(self.tools.sent, [])


if __name__ == "__main__":
    unittest.main()
