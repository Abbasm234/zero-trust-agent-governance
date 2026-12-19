"""Runtime gateway: checks every tool call before it reaches a tool."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .audit import AuditLog
from .tokens import Token, TokenError, TokenService


@dataclass(frozen=True)
class Value:
    """A piece of data with its provenance and classification."""
    content: str
    trusted: bool
    label: str = "public"


@dataclass(frozen=True)
class ToolCall:
    agent_id: str
    action: str
    destination: str = "internal"
    data: tuple[Value, ...] = ()
    origin_trusted: bool = True  # False when untrusted content proposed the call


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


class Gateway:
    def __init__(self, tokens: TokenService, audit: AuditLog, policy: dict,
                 approve=None) -> None:
        self._tokens = tokens
        self._audit = audit
        self._approve = approve
        self._review = frozenset(policy.get("approval_required", []))
        self._blocked = {
            (rule["label"], rule["destination"])
            for rule in policy.get("blocked_flows", [])
        }

    @classmethod
    def from_policy_file(cls, tokens: TokenService, audit: AuditLog,
                         path: str | Path) -> "Gateway":
        return cls(tokens, audit, json.loads(Path(path).read_text()))

    def check(self, call: ToolCall, token: Token) -> Decision:
        """Decide whether a call may proceed. Any error results in a denial."""
        try:
            decision = self._decide(call, token)
        except Exception:
            decision = Decision(False, "GATEWAY_ERROR")
        self._audit.append(call.agent_id, call.action, decision.allowed, decision.reason)
        return decision

    def _decide(self, call: ToolCall, token: Token) -> Decision:
        try:
            self._tokens.verify(token)
        except TokenError:
            return Decision(False, "INVALID_TOKEN")
        if token.agent_id != call.agent_id:
            return Decision(False, "TOKEN_AGENT_MISMATCH")
        if call.action not in token.scope:
            return Decision(False, "OUT_OF_SCOPE")
        if not call.origin_trusted:
            return Decision(False, "UNTRUSTED_ORIGIN")
        for value in call.data:
            if (value.label, call.destination) in self._blocked:
                return Decision(False, "BLOCKED_FLOW")
        if call.action in self._review:
            if self._approve is None or self._approve(call) is not True:
                return Decision(False, "APPROVAL_REQUIRED")
            try:
                self._tokens.verify(token)  # Approval may take time.
            except TokenError:
                return Decision(False, "INVALID_TOKEN")
        return Decision(True, "ALLOWED")
