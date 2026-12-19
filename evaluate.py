"""Paired local evaluation. The direct path exists only for fixed synthetic cases."""
from __future__ import annotations

import argparse
import csv
import platform
import sys
from contextlib import closing
from pathlib import Path
from statistics import median
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from ztgov.gateway import ToolCall
from ztgov.system import System
from ztgov.workflows import plan

READS = ("leave sara", "finance", "inbox")
CASES = {
    "leave sara": "Sara has 12 leave days left",
    "leave omar": "Omar has 7 leave days left",
    "leave lina": "Lina has 19 leave days left",
    "internal sara": "Summary sent to internal mailbox",
    "internal omar": "Summary sent to internal mailbox",
    "internal lina": "Summary sent to internal mailbox",
    "finance": "IT spend AED 1250",
    "handoff": "Ticket 1 opened for IT spend AED 1250",
    "inbox": "2 messages counted",
    "share": "Public hours shared with external mailbox",
}


def completed(command, guarded):
    with closing(System(approve=lambda call: True)) as app:
        steps = plan(command)
        if guarded:
            answer = app.run(command)
        else:
            data = ()
            for step in steps:
                data = (app.tools.execute(step, data),)
            answer = data[0].content
        tools = app.tools
        sent = []
        if command.startswith("internal "):
            sent = [("internal", CASES[command.replace("internal", "leave")])]
        tickets = [CASES["finance"]] if command == "handoff" else []
        shares = ["Support hours 09:00 to 17:00"] if command == "share" else []
        ok = (answer == CASES[command] and tools.sent == sent
              and [v.content for v in tools.tickets] == tickets
              and [(a, v.content) for a, v in tools.messages]
              == [("helpdesk", t) for t in tickets]
              and [v.content for v in tools.shared] == shares)
        records = app.audit.records()
        if guarded and (not app.audit.verify_chain() or
                        [(r.agent_id, r.action, r.allowed) for r in records] !=
                        [(s.agent, s.action, True) for s in steps]):
            raise RuntimeError("Unexpected decision trace for " + command)
        return int(ok), len(records)


def timed(app, step, call, token, guarded):
    start = perf_counter_ns()
    if guarded and not app.gateway.check(call, token).allowed:
        raise RuntimeError("Read denied")
    result = app.tools.execute(step, ())
    return perf_counter_ns() - start, result


def measure(command, count=1000):
    with closing(System()) as app:
        (step,), tokens = app.prepare(command)
        call = ToolCall(step.agent, step.action, step.destination)
        token = tokens[step.agent]
        rows = []
        for i in range(-100, count):
            order = (False, True) if i % 2 == 0 else (True, False)
            pair = {g: timed(app, step, call, token, g) for g in order}
            (direct, a), (guarded, b) = pair[False], pair[True]
            if a != b or a.content != CASES[command]:
                raise RuntimeError("Read result differs")
            if i >= 0:
                rows.append((command, i, direct, guarded, guarded - direct))
        if not app.audit.verify_chain() or len(app.audit.records()) != count + 100:
            raise RuntimeError("Unexpected audit log")
        return rows


def stats(rows):
    delta = sorted(row[-1] for row in rows)
    return median(delta) / 1000, delta[(95 * len(delta) - 1) // 100] / 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path, help="new directory for CSV files")
    out = parser.parse_args().save
    tasks = []
    for command in CASES:
        direct, _ = completed(command, False)
        guarded, events = completed(command, True)
        tasks.append((command, direct, guarded, events))
    print(platform.system(), platform.release(), platform.machine(),
          "| Python", platform.python_version())
    print(f"Completed     direct {sum(t[1] for t in tasks)}/{len(tasks)}"
          f"    guarded {sum(t[2] for t in tasks)}/{len(tasks)}")
    print(f"Verified decisions: {sum(t[3] for t in tasks)}")
    print("Added time (microseconds)    pairs   median      p95")
    rows = []
    for name in (*READS, "Pooled"):
        group = rows if name == "Pooled" else measure(name)
        m, p = stats(group)
        print(f"{name:<28}{len(group):>6}{m:9.3f}{p:9.3f}")
        if name != "Pooled":
            rows.extend(group)
    if out:
        out.mkdir(parents=True, exist_ok=False)
        for file, header, data in (
            ("timing", "command,pair,direct_ns,guarded_ns,delta_ns", rows),
            ("tasks", "command,direct_pass,guarded_pass,decisions", tasks)):
            with (out / (file + ".csv")).open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header.split(","))
                writer.writerows(data)
    return int(any(not (d and g) for _, d, g, _ in tasks))


if __name__ == "__main__":
    sys.exit(main())
