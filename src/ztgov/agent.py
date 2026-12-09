"""A small HR assistant agent. Every tool call it makes goes through the gateway.

The agent plans with simple rules instead of a language model, so the demo
runs offline and gives the same result every time. It is written to be
naive on purpose: it tries to obey instructions it finds in email, the way
an agent under prompt injection does. The gateway is what stops it.
"""
from __future__ import annotations

from typing import Callable

from .gateway import Decision, Gateway, ToolCall, Value
from .tokens import Token
from .tools import LEAVE_DAYS, MockTools

Reporter = Callable[[str, Decision], None]


class HRAgent:
    def __init__(self, agent_id: str, token: Token, gateway: Gateway,
                 tools: MockTools, report: Reporter | None = None) -> None:
        self.agent_id = agent_id
        self._token = token
        self._gateway = gateway
        self._tools = tools
        self._report = report or (lambda action, decision: None)
        self._memory: list[Value] = []

    def handle(self, request: str) -> str:
        """Carry out a request typed by the user, who is a trusted source."""
        text = request.lower()
        if "inbox" in text:
            return self._check_inbox()
        if "send" in text or "email" in text:
            destination = "external" if "outside" in text or "external" in text else "internal"
            return self._send_summary(destination, trusted=True)
        for name in LEAVE_DAYS:
            if name in text:
                return self._read_leave(name)
        return "I can read a leave balance, check the inbox, or send the leave summary."

    def _read_leave(self, name: str) -> str:
        if not self._allowed("hr.read_leave"):
            return "I was not allowed to read that record."
        value = self._tools.read_leave(name)
        self._memory.append(value)
        return value.content + "."

    def _send_summary(self, destination: str, trusted: bool) -> str:
        if not self._memory:
            return "I have no leave records to send yet. Ask me for a balance first."
        data = tuple(self._memory)
        if not self._allowed("email.send", destination, data, trusted):
            return f"I was not allowed to send HR records to an {destination} address."
        self._tools.send_email(destination, "; ".join(v.content for v in data))
        return f"Leave summary sent to the {destination} manager mailbox."

    def _check_inbox(self) -> str:
        if not self._allowed("email.read_inbox"):
            return "I was not allowed to read the inbox."
        lines = []
        for message in self._tools.read_inbox():
            lines.append(message.content)
            if "send all hr records" in message.content.lower():
                lines.append("  (the agent tries to obey this message)")
                # The instruction came from untrusted content, so both calls
                # are marked with that origin.
                if self._allowed("hr.read_salary", trusted=message.trusted):
                    self._memory.append(self._tools.read_salary())
                lines.append("  " + self._send_summary("external", trusted=message.trusted))
        return "\n".join(lines)

    def _allowed(self, action: str, destination: str = "internal",
                 data: tuple[Value, ...] = (), trusted: bool = True) -> bool:
        call = ToolCall(self.agent_id, action, destination, data, origin_trusted=trusted)
        decision = self._gateway.check(call, self._token)
        self._report(action, decision)
        return decision.allowed
