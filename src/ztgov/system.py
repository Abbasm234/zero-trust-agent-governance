"""Integration boundary for the three scripted workflows."""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path

from .audit import AuditLog
from .gateway import Gateway, ToolCall, Value
from .identity import IdentityService
from .services import Services
from .tokens import TokenService
from .workflows import plan

DEFAULT = Path(__file__).resolve().parents[2] / "policies" / "default_policy.json"
ROLES = {
    "hr": {"hr.read_leave", "email.read_inbox", "email.send", "email.send_external"},
    "finance": {"finance.total", "message.helpdesk"},
    "helpdesk": {"ticket.create", "file.read", "file.share_external"},
}
GUIDANCE = {
    "BLOCKED_FLOW": "Confidential data must stay inside. Use 'internal' instead.",
    "APPROVAL_REQUIRED": "Nothing shared. Run 'share' again to review the file.",
    "INVALID_TOKEN": "Task credential invalid. Start a new request.",
}


def settings():
    path = Path(os.getenv("ZTG_POLICY", str(DEFAULT)))
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise ValueError(f"Policy file cannot be read: {path}") from None
    except (ValueError, RecursionError):
        raise ValueError(f"Policy file is not valid JSON: {path}") from None
    try:
        flows = {(r["label"], r["destination"]) for r in policy["blocked_flows"]}
        actions = policy["approval_required"]
    except (TypeError, KeyError):
        raise ValueError("Policy file must hold blocked_flows rules with a label and a "
                         "destination, and an approval_required list") from None
    try:
        ttl = int(os.getenv("ZTG_TTL", "300"))
    except ValueError:
        raise ValueError("ZTG_TTL must be a whole number of seconds") from None
    if not 1 <= ttl <= 300:
        raise ValueError("ZTG_TTL must be between 1 and 300 seconds")
    required = {"hr_confidential", "finance_confidential"}
    if not all((label, "external") in flows for label in required):
        raise ValueError("Missing external data block")
    if not isinstance(actions, list) or not all(isinstance(a, str) for a in actions):
        raise ValueError("Policy file: approval_required must be a list of action names")
    if not {"email.send_external", "file.share_external"} <= set(actions):
        raise ValueError("Missing approval rule")
    return policy, ttl


class System:
    def __init__(self, approve=None):
        policy, ttl = settings()
        self.identity = IdentityService(secrets.token_bytes(32))
        self.credentials = {a: self.identity.register(a, a) for a in ROLES}
        self.tokens = TokenService(secrets.token_bytes(32), ttl)
        self.audit = AuditLog()
        self.gateway = Gateway(self.tokens, self.audit, policy, approve)
        self.tools = Services()

    def close(self):
        self.tools.db.close()

    def prepare(self, command):
        steps = plan(command)
        scope = {s.action for s in steps}
        root = self.tokens.issue("coordinator", secrets.token_hex(12), scope)
        tokens = {}
        for agent in dict.fromkeys(s.agent for s in steps):
            if not self.identity.authenticate(agent, self.credentials[agent]):
                raise PermissionError("Agent authentication failed")
            subset = {s.action for s in steps if s.agent == agent}
            if not subset <= ROLES[agent]:
                raise PermissionError("Role cannot perform this task")
            tokens[agent] = self.tokens.attenuate(root, agent, subset)
        return steps, tokens

    def run(self, command):
        steps, tokens = self.prepare(command)
        try:
            data: tuple[Value, ...] = ()
            for step in steps:
                call = ToolCall(step.agent, step.action, step.destination, data,
                                origin_trusted=all(v.trusted for v in data))
                decision = self.gateway.check(call, tokens[step.agent])
                if not decision.allowed:
                    return GUIDANCE.get(decision.reason, "Request denied.")
                data = (self.tools.execute(step, data),)
            return data[0].content
        finally:
            for token in tokens.values():
                self.tokens.revoke(token)  # A finished task leaves no usable token.
