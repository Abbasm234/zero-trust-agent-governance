import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ztgov.tokens import TokenError, TokenService


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class TokenServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = Clock()
        self.service = TokenService(b"test-secret", default_ttl=300, clock=self.clock)

    def test_issued_token_verifies(self) -> None:
        token = self.service.issue("hr-agent", "task-1", {"hr.read_leave", "email.reply"})
        self.service.verify(token)

    def test_delegation_can_narrow_scope(self) -> None:
        parent = self.service.issue("hr-agent", "task-1", {"hr.read_leave", "email.reply"})
        child = self.service.attenuate(parent, "helpdesk-agent", {"email.reply"})
        self.service.verify(child)
        self.assertEqual(child.scope, frozenset({"email.reply"}))
        self.assertLessEqual(child.expires_at, parent.expires_at)

    def test_delegation_cannot_widen_scope(self) -> None:
        parent = self.service.issue("helpdesk-agent", "task-2", {"ticket.read"})
        with self.assertRaises(TokenError):
            self.service.attenuate(parent, "finance-agent", {"ticket.read", "finance.export"})

    def test_expired_token_is_rejected(self) -> None:
        token = self.service.issue("hr-agent", "task-1", {"hr.read_leave"}, ttl=60)
        self.clock.now += 61
        with self.assertRaises(TokenError):
            self.service.verify(token)

    def test_tampered_scope_is_rejected(self) -> None:
        token = self.service.issue("hr-agent", "task-1", {"hr.read_leave"})
        forged = type(token)(token.agent_id, token.task_id,
                             frozenset({"hr.read_leave", "hr.export_all"}),
                             token.expires_at, token.parent, token.signature)
        with self.assertRaises(TokenError):
            self.service.verify(forged)

    def test_revoking_parent_revokes_child(self) -> None:
        parent = self.service.issue("hr-agent", "task-1", {"email.reply"})
        child = self.service.attenuate(parent, "helpdesk-agent", {"email.reply"})
        self.service.revoke(parent)
        with self.assertRaises(TokenError):
            self.service.verify(parent)
        with self.assertRaises(TokenError):
            self.service.verify(child)


if __name__ == "__main__":
    unittest.main()
