"""Run one task from the command line or start an interactive session."""
from __future__ import annotations

import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from ztgov.system import System


def approve(call):
    print(f"Review {call.action} to {call.destination}")
    for value in call.data:
        print(f"{value.label}: {value.content}")
    try:
        return input("Approve once? [y/N] ").strip().lower() == "y"
    except EOFError:
        return False


def show(system, request):
    start = len(system.audit.records())
    try:
        result = system.run(request)
    except (ValueError, PermissionError) as error:
        print(error)
        return 2
    records = system.audit.records()[start:]
    for r in records:
        print(f"{r.agent_id:<10} {r.action:<22} {r.reason}")
    print(result)
    print("Audit chain:", "intact" if system.audit.verify_chain() else "broken")
    return 0 if records[-1].allowed else 1


def main():
    try:
        system = System(approve)
    except Exception as error:  # Any failure to start counts as a rejected configuration.
        print(f"Configuration rejected: {error}", file=sys.stderr)
        return 2
    with closing(system):
        if len(sys.argv) > 1:
            return show(system, " ".join(sys.argv[1:]))
        print("leave NAME | internal NAME | external NAME | inbox")
        print("finance | handoff | share | quit")
        while True:
            try:
                command = input("task> ").strip()
            except EOFError:
                break
            if command == "quit":
                break
            show(system, command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
