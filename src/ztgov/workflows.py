"""Fixed scripts chosen by the operator before any tool returns data."""
from __future__ import annotations
from dataclasses import dataclass

from .tools import LEAVE_DAYS


@dataclass(frozen=True)
class Step:
    agent: str
    action: str
    argument: str = ""
    destination: str = "internal"


class HR:
    @staticmethod
    def plan(name, destination=None):
        if name not in LEAVE_DAYS:
            raise ValueError("Unknown employee. Try 'leave sara'.")
        read = Step("hr", "hr.read_leave", name)
        if destination is None:
            return (read,)
        send = "email.send_external" if destination == "external" else "email.send"
        return read, Step("hr", send, destination=destination)


class Helpdesk:
    @staticmethod
    def plan():
        return (Step("helpdesk", "ticket.create"),)

    @staticmethod
    def share():
        return (Step("helpdesk", "file.read", "hours"),
                Step("helpdesk", "file.share_external", destination="external"))


class Finance:
    @staticmethod
    def plan(handoff=False):
        read = Step("finance", "finance.total", "IT")
        if not handoff:
            return (read,)
        message = Step("finance", "message.helpdesk", destination="helpdesk")
        return (read, message) + Helpdesk.plan()


def plan(command: str) -> tuple[Step, ...]:
    words = command.strip().lower().split()
    if len(words) == 2 and words[0] == "leave":
        return HR.plan(words[1])
    if len(words) == 2 and words[0] in ("internal", "external"):
        return HR.plan(words[1], words[0])
    if words == ["finance"]:
        return Finance.plan()
    if words == ["handoff"]:
        return Finance.plan(handoff=True)
    if words == ["share"]:
        return Helpdesk.share()
    if words == ["inbox"]:
        return (Step("hr", "email.read_inbox"),)
    raise ValueError("Unknown command. Try 'finance', 'handoff' or 'leave sara'.")
