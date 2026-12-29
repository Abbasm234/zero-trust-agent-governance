"""System tests. The command interface runs as a separate process, as an operator runs it."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "policies" / "default_policy.json").read_text())


def run(*words, answers=None, **env):
    """Start run_system.py and return its exit code, output lines and error text."""
    settings = {k: v for k, v in os.environ.items() if not k.startswith("ZTG_")}
    settings.update(env)
    done = subprocess.run([sys.executable, str(ROOT / "run_system.py"), *words],
                          input=answers, capture_output=True, text=True,
                          env=settings, cwd=ROOT, timeout=60)
    return done.returncode, done.stdout.splitlines(), done.stderr


class SingleRequestTest(unittest.TestCase):
    def test_allowed_request_shows_decision_result_and_chain(self):
        code, lines, errors = run("leave", "sara")
        self.assertEqual(code, 0)
        self.assertEqual(lines[0].split(), ["hr", "hr.read_leave", "ALLOWED"])
        self.assertEqual(lines[1:], ["Sara has 12 leave days left", "Audit chain: intact"])
        self.assertEqual(errors, "")

    def test_handoff_crosses_two_roles(self):
        code, lines, _ = run("handoff")
        self.assertEqual(code, 0)
        self.assertEqual([line.split()[:2] for line in lines[:3]],
                         [["finance", "finance.total"], ["finance", "message.helpdesk"],
                          ["helpdesk", "ticket.create"]])
        self.assertEqual(lines[3], "Ticket 1 opened for IT spend AED 1250")

    def test_internal_summary_is_sent(self):
        code, lines, _ = run("internal", "omar")
        self.assertEqual((code, lines[-2]), (0, "Summary sent to internal mailbox"))

    def test_external_hr_record_is_refused_with_advice(self):
        code, lines, _ = run("external", "sara")
        self.assertEqual(code, 1)
        self.assertEqual(lines[1].split(), ["hr", "email.send_external", "BLOCKED_FLOW"])
        self.assertIn("Use 'internal' instead", lines[2])

    def test_inbox_returns_a_count_and_nothing_else(self):
        code, lines, _ = run("inbox")
        self.assertEqual((code, len(lines), lines[1]), (0, 3, "2 messages counted"))

    def test_share_goes_ahead_only_after_a_single_y(self):
        code, lines, _ = run("share", answers="y\n")
        self.assertEqual((code, lines[-2]), (0, "Public hours shared with external mailbox"))
        for answer in ("n\n", "yes\n", "ok\n", "1\n", "\n", ""):
            with self.subTest(answer=answer):
                code, lines, _ = run("share", answers=answer)
                self.assertEqual(code, 1)
                self.assertIn("APPROVAL_REQUIRED", lines[-3])

    def test_case_and_extra_spaces_do_not_matter(self):
        for words in (("LEAVE", "SARA"), ("  leave   sara  ",), ("Leave", "Sara")):
            with self.subTest(words=words):
                code, lines, _ = run(*words)
                self.assertEqual((code, lines[1]), (0, "Sara has 12 leave days left"))

    def test_wrong_input_is_explained_and_never_crashes(self):
        wrong = (("leave",), ("leave", "nobody"), ("leave", "sara", "now"), ("",),
                 ("help",), ("--help",), ("quit",), ("share", "everything"),
                 ("leave", "sara; rm -rf /"), ("finance", "IT' OR 1=1 --"),
                 ("leave", "x" * 5000), ("leave", "s\u00e4ra"))
        for words in wrong:
            with self.subTest(words=words[:2]):
                code, lines, errors = run(*words)
                self.assertEqual(code, 2)
                self.assertRegex(lines[0], "^Unknown (command|employee)")
                self.assertEqual(len(lines), 1)
                self.assertEqual(errors, "")


class SessionTest(unittest.TestCase):
    def test_one_session_keeps_one_audit_chain(self):
        code, lines, errors = run(answers="leave sara\nhandoff\nexternal sara\nquit\n")
        text = "\n".join(lines)
        self.assertEqual((code, errors), (0, ""))
        self.assertIn("finance | handoff | share | quit", lines[1])
        self.assertIn("Sara has 12 leave days left", text)
        self.assertIn("Ticket 1 opened for IT spend AED 1250", text)
        self.assertIn("BLOCKED_FLOW", text)
        self.assertEqual(text.count("Audit chain: intact"), 3)
        self.assertNotIn("broken", text)

    def test_tickets_are_numbered_within_a_session(self):
        _, lines, _ = run(answers="handoff\nhandoff\nquit\n")
        self.assertIn("Ticket 2 opened for IT spend AED 1250", "\n".join(lines))

    def test_end_of_input_closes_the_session(self):
        code, lines, errors = run(answers="")
        self.assertEqual((code, errors), (0, ""))

    def test_a_mistake_does_not_end_the_session(self):
        code, lines, _ = run(answers="\nrefund\nfinance\nquit\n")
        text = "\n".join(lines)
        self.assertEqual(code, 0)
        self.assertEqual(text.count("Unknown command"), 2)
        self.assertIn("IT spend AED 1250", text)


class ConfigurationTest(unittest.TestCase):
    def rejected(self, **env):
        """The system must refuse to start, say why in plain words, and return 2."""
        code, lines, errors = run("finance", **env)
        self.assertEqual((code, lines), (2, []))
        self.assertTrue(errors.startswith("Configuration rejected: "), errors[-300:])
        self.assertEqual(len(errors.splitlines()), 1, errors[-300:])
        return errors

    def test_token_lifetime_must_be_a_whole_number_from_1_to_300(self):
        for seconds in ("1", "300", " 300 "):
            with self.subTest(seconds=seconds):
                self.assertEqual(run("finance", ZTG_TTL=seconds)[0], 0)
        for seconds in ("0", "301", "-5", "abc", "", "1.5", "1e2"):
            with self.subTest(seconds=seconds):
                self.assertIn("ZTG_TTL must be", self.rejected(ZTG_TTL=seconds))

    def test_unreadable_policy_file_is_rejected_in_plain_words(self):
        with TemporaryDirectory() as folder:
            files = {
                "missing file": None,
                "empty file": "",
                "not JSON": "{not json",
                "a list": "[]",
                "null": "null",
                "an empty object": "{}",
                "rule is not an object": json.dumps({**POLICY, "blocked_flows": ["x"]}),
                "rule without destination": json.dumps(
                    {**POLICY, "blocked_flows": [{"label": "hr_confidential"}]}),
                "approval list is text": json.dumps(
                    {**POLICY, "approval_required": "email.send_external"}),
                "100,000 nested brackets": "[" * 100000 + "]" * 100000,
            }
            for name, text in files.items():
                path = Path(folder) / (name.replace(" ", "_").replace(",", "") + ".json")
                if text is not None:
                    path.write_text(text)
                with self.subTest(policy=name):
                    self.assertIn("Policy file", self.rejected(ZTG_POLICY=str(path)))
            with self.subTest(policy="a folder"):
                self.assertIn("Policy file", self.rejected(ZTG_POLICY=folder))
            with self.subTest(policy="not text"):
                path = Path(folder) / "bytes.json"
                path.write_bytes(bytes(range(256)))
                self.assertIn("Policy file", self.rejected(ZTG_POLICY=str(path)))

    def test_weakened_policy_is_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "weak.json"
            path.write_text(json.dumps({**POLICY, "blocked_flows": POLICY["blocked_flows"][:1]}))
            self.assertIn("Missing external data block", self.rejected(ZTG_POLICY=str(path)))
            path.write_text(json.dumps(
                {**POLICY, "approval_required": POLICY["approval_required"][:1]}))
            self.assertIn("Missing approval rule", self.rejected(ZTG_POLICY=str(path)))

    def test_stricter_policy_is_accepted_and_enforced(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "strict.json"
            extra = {"label": "public", "destination": "external"}
            path.write_text(json.dumps(
                {**POLICY, "blocked_flows": POLICY["blocked_flows"] + [extra]}))
            code, lines, _ = run("share", answers="y\n", ZTG_POLICY=str(path))
            self.assertEqual(code, 1)
            self.assertIn("BLOCKED_FLOW", lines[1])
            self.assertNotIn("Approve once?", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
