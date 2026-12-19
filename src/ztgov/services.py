"""Local adapters. No file, message or email leaves this process."""
from __future__ import annotations
import sqlite3

from .gateway import Value
from .tools import MockTools
from .workflows import Step


class Services(MockTools):
    def __init__(self):
        super().__init__()
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE costs (team TEXT, aed INTEGER)")
        self.db.executemany("INSERT INTO costs VALUES (?, ?)",
                            [("IT", 800), ("IT", 450), ("HR", 300)])
        self.db.commit()
        self.files = {"hours": Value("Support hours 09:00 to 17:00", True)}
        self.shared = []
        self.messages = []
        self.tickets = []

    def total(self, team):
        sql = "SELECT SUM(aed) FROM costs WHERE team = ?"
        amount, = self.db.execute(sql, (team,)).fetchone()
        if amount is None:
            raise ValueError("Unknown team")
        return Value(f"{team} spend AED {amount}", True, "finance_confidential")

    def execute(self, step: Step, data: tuple[Value, ...]):
        action = step.action
        if action == "hr.read_leave":
            return self.read_leave(step.argument)
        if action == "finance.total":
            return self.total(step.argument)
        if action == "email.read_inbox":
            return Value(f"{len(self.read_inbox())} messages counted", False)
        if action == "file.read":
            return self.files[step.argument]
        value, = data
        if action == "message.helpdesk":
            self.messages.append((step.destination, value))
            return value
        if action == "ticket.create":
            self.tickets.append(value)
            return Value(f"Ticket {len(self.tickets)} opened for {value.content}",
                         value.trusted, value.label)
        if action in ("email.send", "email.send_external"):
            self.send_email(step.destination, value.content)
            return Value(f"Summary sent to {step.destination} mailbox", True)
        if action == "file.share_external":
            self.shared.append(value)
            return Value("Public hours shared with external mailbox", True)
        raise ValueError("Unknown service")
