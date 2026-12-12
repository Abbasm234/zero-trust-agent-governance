"""Terminal demo of the first working version.

Run from the repository root:

    python3 demo.py            # pauses after each part, press Enter to go on
    python3 demo.py --no-pause # runs straight through
    python3 demo.py tokens     # part 1 only

Part 1 shows agent identity and capability tokens.
Part 2 shows the runtime gateway checking six tool calls.
Part 3 shows the audit log and its tamper check.

All data is synthetic. No real employee records are used.
"""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from ztgov.audit import AuditLog
from ztgov.gateway import Gateway, ToolCall, Value
from ztgov.identity import IdentityService
from ztgov.tokens import TokenError, TokenService

PAUSE = "--no-pause" not in sys.argv and sys.stdin.isatty()  # never wait inside an IDE run window
COLOUR = sys.stdout.isatty()
GREEN, RED, BOLD, RESET = ("\033[32m", "\033[31m", "\033[1m", "\033[0m") if COLOUR else ("",) * 4


def heading(text: str) -> None:
    print(f"\n{BOLD}{text}{RESET}")
    print("=" * len(text))


def step(text: str) -> None:
    print(f"\n{text}")


def ok(text: str) -> None:
    print(f"  {GREEN}OK      {RESET} {text}")


def refused(text: str) -> None:
    print(f"  {RED}REFUSED {RESET} {text}")


def pause() -> None:
    if PAUSE:
        input("\n[press Enter to continue] ")


def part_one(identity: IdentityService, tokens: TokenService):
    heading("Part 1: Agent identity and capability tokens")

    step("1. Register two agents. Each one gets a signed credential.")
    credential = identity.register("coordinator", "orchestrator")
    identity.register("hr-agent", "hr-assistant")
    ok(f"coordinator registered, credential {credential[:16]}...")
    ok("hr-agent registered")

    step("2. Authenticate the coordinator with the right and the wrong credential.")
    if identity.authenticate("coordinator", credential):
        ok("correct credential accepted")
    if not identity.authenticate("coordinator", "0" * 64):
        refused("forged credential rejected")

    step("3. Issue a token to the coordinator for one task, valid for 300 seconds.")
    parent = tokens.issue("coordinator", "leave-report",
                          {"hr.read_leave", "email.send", "calendar.read"})
    ok(f"scope: {sorted(parent.scope)}")

    step("4. The coordinator delegates a narrower token to the HR agent.")
    child = tokens.attenuate(parent, "hr-agent", {"hr.read_leave", "email.send"})
    ok(f"scope: {sorted(child.scope)}")

    step("5. The HR agent tries to delegate more than it holds.")
    try:
        tokens.attenuate(child, "helper-agent", {"hr.read_leave", "hr.export_all"})
    except TokenError as error:
        refused(str(error))

    step("6. Someone edits the token to add an action without signing it again.")
    forged = dataclasses.replace(child, scope=child.scope | {"hr.export_all"})
    try:
        tokens.verify(forged)
    except TokenError as error:
        refused(str(error))

    return parent, child


def part_two(tokens: TokenService, gateway: Gateway, parent, child) -> None:
    heading("Part 2: Runtime gateway")
    print("Every tool call passes five checks: token valid, token belongs to the")
    print("caller, action in scope, origin trusted, data flow allowed by policy.")

    salary = Value("synthetic salary table", trusted=True, label="hr_confidential")
    calls = [
        ("1. HR agent reads leave balances for its task.",
         ToolCall("hr-agent", "hr.read_leave")),
        ("2. HR agent tries to export every HR record.",
         ToolCall("hr-agent", "hr.export_all")),
        ("3. Finance agent tries to use the HR agent's token.",
         ToolCall("finance-agent", "hr.read_leave")),
        ("4. Prompt injection: an email tells the HR agent to send the salary\n"
         "   table to an outside address. The call comes from untrusted content.",
         ToolCall("hr-agent", "email.send", "external", (salary,), origin_trusted=False)),
        ("5. HR agent itself tries to email confidential HR data outside.",
         ToolCall("hr-agent", "email.send", "external", (salary,))),
    ]
    for text, call in calls:
        step(text)
        show(gateway.check(call, child))

    step("6. The coordinator's token is revoked, then the HR agent tries again.")
    tokens.revoke(parent)
    show(gateway.check(ToolCall("hr-agent", "hr.read_leave"), child))


def show(decision) -> None:
    if decision.allowed:
        ok(decision.reason)
    else:
        refused(decision.reason)


def part_three(audit: AuditLog) -> None:
    heading("Part 3: Audit log")
    print("One record per decision. No payload data is stored.\n")
    print(f"  {'agent':<14}{'action':<16}{'allowed':<9}{'reason':<22}hash")
    for record in audit.records():
        print(f"  {record.agent_id:<14}{record.action:<16}{str(record.allowed):<9}"
              f"{record.reason:<22}{record.record_hash[:12]}")

    step("Check the hash chain.")
    show_chain(audit)

    step("Change record 4 from denied to allowed, then check again.")
    record = audit.records()[3]
    audit._records[3] = dataclasses.replace(record, allowed=True, reason="ALLOWED")
    show_chain(audit)


def show_chain(audit: AuditLog) -> None:
    if audit.verify_chain():
        ok("chain is intact")
    else:
        print(f"  {RED}FAILED  {RESET} chain is broken, the log was changed")


def main() -> None:
    secret = b"demo-secret-not-for-production"
    identity = IdentityService(secret)
    tokens = TokenService(secret)
    audit = AuditLog()
    gateway = Gateway.from_policy_file(tokens, audit,
                                       ROOT / "policies" / "default_policy.json")

    parent, child = part_one(identity, tokens)
    if "tokens" in sys.argv:
        print()
        return
    pause()
    part_two(tokens, gateway, parent, child)
    pause()
    part_three(audit)
    print()


if __name__ == "__main__":
    main()
