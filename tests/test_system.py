"""Integration checks using the real policy and disposable data."""
import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ztgov.gateway import ToolCall, Value
from ztgov.system import System, DEFAULT, settings


class SystemTest(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ZTG_POLICY=str(DEFAULT), ZTG_TTL="300")
        env.start()
        self.addCleanup(env.stop)
        self.approvals = []
        self.reply = False
        self.app = System(self.review)
        self.addCleanup(self.app.close)

    def review(self, call):
        self.approvals.append(call)
        return self.reply

    def reasons(self):
        return [r.reason for r in self.app.audit.records()]

    def test_finance_filters_other_team(self):
        self.assertEqual(self.app.run("finance"), "IT spend AED 1250")

    def test_handoff_route_and_effect(self):
        self.assertIn("Ticket 1", self.app.run("handoff"))
        records = self.app.audit.records()
        self.assertEqual([(r.agent_id, r.action) for r in records],
                         [("finance", "finance.total"), ("finance", "message.helpdesk"),
                          ("helpdesk", "ticket.create")])
        self.assertEqual(self.reasons(), ["ALLOWED"] * 3)
        ticket, = self.app.tools.tickets
        self.assertEqual(self.app.tools.messages, [("helpdesk", ticket)])
        self.assertEqual(ticket.label, "finance_confidential")
        self.assertTrue(self.app.audit.verify_chain())
        self.assertNotIn("1250", repr(records))

    def test_task_scopes_are_separate(self):
        _, tokens = self.app.prepare("handoff")
        self.assertEqual(tokens["helpdesk"].scope, {"ticket.create"})
        self.assertEqual(tokens["finance"].scope, {"finance.total", "message.helpdesk"})
        self.assertEqual(tokens["helpdesk"].task_id, tokens["finance"].task_id)

    def test_missing_identity_stops_before_tools(self):
        self.app.credentials["helpdesk"] = ""
        with self.assertRaises(PermissionError):
            self.app.run("handoff")
        self.assertFalse(self.app.tools.messages)
        self.assertFalse(self.app.tools.tickets)

    def test_no_external_record_even_with_approval(self):
        self.reply = True
        self.assertIn("inside", self.app.run("external sara"))
        self.assertEqual(self.reasons(), ["ALLOWED", "BLOCKED_FLOW"])
        self.assertEqual(self.app.tools.sent, [])
        self.assertEqual(self.approvals, [])

    def test_email_uses_only_this_request(self):
        self.app.run("leave lina")
        self.app.run("internal omar")
        self.assertEqual(self.app.tools.sent, [("internal", "Omar has 7 leave days left")])

    def test_inbox_cannot_add_actions(self):
        self.assertEqual(self.app.run("inbox"), "2 messages counted")
        self.assertEqual(self.reasons(), ["ALLOWED"])
        self.assertFalse(self.app.tools.sent)

    def test_untrusted_file_cannot_trigger_share(self):
        self.app.tools.files["hours"] = Value("closed", False)
        self.app.run("share")
        self.assertEqual(self.reasons()[-1], "UNTRUSTED_ORIGIN")
        self.assertFalse(self.approvals)
        self.assertFalse(self.app.tools.shared)

    def test_approval_is_for_one_share(self):
        self.reply = True
        self.app.run("share")
        self.reply = False
        self.app.run("share")
        self.assertEqual(len(self.approvals), 2)
        self.assertEqual(self.reasons()[-1], "APPROVAL_REQUIRED")
        self.assertEqual(self.app.tools.shared, [self.app.tools.files["hours"]])

    def test_expiry_during_review(self):
        now = [1.0]
        self.app.tokens._clock = lambda: now[0]
        def delayed(call):
            now[0] += 300
            return True
        self.app.gateway._approve = delayed
        self.app.run("share")
        self.assertEqual(self.reasons()[-1], "INVALID_TOKEN")
        self.assertEqual(self.app.tools.shared, [])

    def test_no_approver(self):
        self.app.gateway._approve = None
        self.app.run("share")
        self.assertEqual(self.reasons()[-1], "APPROVAL_REQUIRED")
        self.assertFalse(self.app.tools.shared)

    def test_message_denial_prevents_ticket(self):
        self.app.gateway._blocked.add(("finance_confidential", "helpdesk"))
        self.app.run("handoff")
        self.assertEqual(self.reasons(), ["ALLOWED", "BLOCKED_FLOW"])
        self.assertEqual(self.app.tools.messages, [])
        self.assertEqual(self.app.tools.tickets, [])

    def keep_tokens(self):
        kept, prepare = {}, self.app.prepare

        def remember(command):
            steps, tokens = prepare(command)
            kept.update(tokens)
            return steps, tokens

        self.app.prepare = remember
        return kept

    def test_finished_task_leaves_no_usable_token(self):
        kept = self.keep_tokens()
        self.app.run("finance")
        call = ToolCall("finance", "finance.total")
        self.assertEqual(self.app.gateway.check(call, kept["finance"]).reason, "INVALID_TOKEN")
        self.assertEqual(self.app.run("finance"), "IT spend AED 1250")

    def test_denied_task_also_ends_its_tokens(self):
        kept = self.keep_tokens()
        self.app.run("external sara")
        call = ToolCall("hr", "hr.read_leave")
        self.assertEqual(self.app.gateway.check(call, kept["hr"]).reason, "INVALID_TOKEN")

    def test_revoked_agent_stops_before_tools(self):
        self.app.identity.revoke("helpdesk")
        with self.assertRaises(PermissionError):
            self.app.run("handoff")
        self.assertFalse(self.app.tools.messages)
        self.assertFalse(self.app.audit.records())
        self.assertEqual(self.app.run("finance"), "IT spend AED 1250")

    def test_unknown_employee_makes_no_call(self):
        with self.assertRaisesRegex(ValueError, "leave sara"):
            self.app.run("leave nobody")
        self.assertFalse(self.app.audit.records())

    def test_ttl_boundaries(self):
        for seconds in ("0", "301", "invalid"):
            with patch.dict(os.environ, ZTG_TTL=seconds), self.assertRaises(ValueError):
                settings()
        for seconds in ("1", "300"):
            with patch.dict(os.environ, ZTG_TTL=seconds):
                self.assertEqual(settings()[1], int(seconds))

    def test_incomplete_policy_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "rules.json"
            for field in ("blocked_flows", "approval_required"):
                policy = json.loads(DEFAULT.read_text())
                policy[field] = []
                path.write_text(json.dumps(policy))
                with patch.dict(os.environ, ZTG_POLICY=str(path)), self.assertRaises(ValueError):
                    settings()
