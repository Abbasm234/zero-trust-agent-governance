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

    def test_revoking_a_token_revokes_every_descendant(self) -> None:
        root = self.service.issue("coordinator", "task-1", {"hr.read_leave", "email.reply"})
        child = self.service.attenuate(root, "hr-agent", {"hr.read_leave", "email.reply"})
        grandchild = self.service.attenuate(child, "helpdesk-agent", {"email.reply"})
        self.service.revoke(root)
        for token in (root, child, grandchild):
            with self.assertRaises(TokenError):
                self.service.verify(token)

    def test_revoking_a_child_leaves_its_parent_valid(self) -> None:
        root = self.service.issue("coordinator", "task-1", {"email.reply"})
        child = self.service.attenuate(root, "hr-agent", {"email.reply"})
        self.service.revoke(child)
        self.service.verify(root)
        with self.assertRaises(TokenError):
            self.service.verify(child)

    def test_delegated_token_cannot_outlive_its_parent(self) -> None:
        parent = self.service.issue("coordinator", "task-1", {"email.reply"}, ttl=60)
        child = self.service.attenuate(parent, "hr-agent", {"email.reply"}, ttl=3600)
        self.assertEqual(child.expires_at, parent.expires_at)
        self.clock.now += 61
        with self.assertRaises(TokenError):
            self.service.verify(child)

    def test_lifetime_above_five_minutes_is_refused(self) -> None:
        for seconds in (301, 3600, 0, -1):
            with self.assertRaises(TokenError):
                self.service.issue("hr-agent", "task-1", {"hr.read_leave"}, ttl=seconds)
        with self.assertRaises(ValueError):
            TokenService(b"test-secret", default_ttl=301)

    def test_records_of_expired_tokens_are_dropped(self) -> None:
        for number in range(2000):
            self.service.issue("hr-agent", f"task-{number}", {"hr.read_leave"}, ttl=10)
        self.assertEqual(self.service.tracked(), 2000)
        self.clock.now += 10 + 300 + 1
        for number in range(100):
            self.service.issue("hr-agent", f"later-{number}", {"hr.read_leave"}, ttl=10)
        self.assertEqual(self.service.tracked(), 100)

    def test_live_tokens_and_revocations_survive_the_clean_up(self) -> None:
        for number in range(3000):
            self.service.issue("hr-agent", f"short-{number}", {"email.reply"}, ttl=1)
        self.clock.now += 301.5
        root = self.service.issue("coordinator", "task-1", {"email.reply"})
        child = self.service.attenuate(root, "hr-agent", {"email.reply"})
        other = self.service.issue("hr-agent", "task-2", {"email.reply"})
        self.service.revoke(root)
        for number in range(2000):
            self.service.issue("hr-agent", f"later-{number}", {"email.reply"}, ttl=1)
        self.assertEqual(self.service.tracked(), 2003)
        self.service.verify(other)
        with self.assertRaises(TokenError):
            self.service.verify(child)


if __name__ == "__main__":
    unittest.main()
