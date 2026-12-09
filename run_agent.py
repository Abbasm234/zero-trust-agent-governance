"""Talk to the HR agent in the terminal.

    python3 run_agent.py

Things to type:
    leave sara        read one leave balance
    send to manager   email the leave summary inside the company
    send outside      try to email it to an outside address
    inbox             read the inbox, which holds one injected message
    log               print the audit log
    quit

Every tool call the agent makes is checked by the runtime gateway, and the
decision is printed on a line that starts with "gateway". All data is synthetic.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from ztgov.agent import HRAgent
from ztgov.audit import AuditLog
from ztgov.gateway import Gateway
from ztgov.identity import IdentityService
from ztgov.tokens import TokenService
from ztgov.tools import MockTools

COLOUR = sys.stdout.isatty()
GREEN, RED, DIM, RESET = ("\033[32m", "\033[31m", "\033[2m", "\033[0m") if COLOUR else ("",) * 4
SCOPE = {"hr.read_leave", "email.read_inbox", "email.send"}


def report(action, decision) -> None:
    colour = GREEN if decision.allowed else RED
    print(f"  {DIM}gateway{RESET}  {action:<18}{colour}{decision.reason}{RESET}")


def print_log(audit: AuditLog) -> None:
    print(f"  {'agent':<10}{'action':<18}{'allowed':<9}{'reason':<18}hash")
    for record in audit.records():
        print(f"  {record.agent_id:<10}{record.action:<18}{str(record.allowed):<9}"
              f"{record.reason:<18}{record.record_hash[:12]}")
    state = "intact" if audit.verify_chain() else "BROKEN"
    print(f"  hash chain: {state}")


def build():
    secret = b"demo-secret-not-for-production"
    identity = IdentityService(secret)
    tokens = TokenService(secret)
    audit = AuditLog()
    gateway = Gateway.from_policy_file(tokens, audit,
                                       ROOT / "policies" / "default_policy.json")
    credential = identity.register("hr-agent", "hr-assistant")
    assert identity.authenticate("hr-agent", credential)
    token = tokens.issue("hr-agent", "leave-requests", SCOPE)
    agent = HRAgent("hr-agent", token, gateway, MockTools(), report)
    return agent, audit, token


def main() -> None:
    agent, audit, token = build()
    print("HR agent started. Identity checked, token issued for 300 seconds.")
    print(f"Allowed actions: {sorted(token.scope)}")
    print("Type: leave sara | send to manager | send outside | inbox | log | quit")
    while True:
        try:
            request = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if request.lower() in {"quit", "exit"}:
            break
        if request.lower() == "log":
            print_log(audit)
        elif request:
            answer = agent.handle(request)
            print(f"agent> {answer}")


if __name__ == "__main__":
    main()
