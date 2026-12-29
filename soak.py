"""Soak test: one long session, to see whether time or memory grow with use.

    python3 soak.py                               20,000 requests in one process
    ZTG_TTL=1 python3 soak.py --requests 200000   long enough for tokens to expire

Seven requests repeat in turn. A request fails when its answer is not the expected
one. Ten times during the run the script records the time per request, the peak
memory of the process, the audit records and token records it holds, and the time
that one check of the whole audit chain takes.
"""
from __future__ import annotations

import argparse
import csv
import os
import platform
import re
import resource
import sys
from contextlib import closing
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from ztgov.system import System

EXPECTED = {
    "leave sara": "Sara has 12 leave days left",
    "internal omar": "Summary sent to internal mailbox",
    "external lina": "Confidential data must stay inside. Use 'internal' instead.",
    "inbox": "2 messages counted",
    "finance": "IT spend AED 1250",
    "handoff": r"Ticket \d+ opened for IT spend AED 1250",
    "share": "Public hours shared with external mailbox",
}
HEADER = ("requests", "microseconds_per_request", "peak_memory_mb", "audit_records",
          "token_records", "chain_check_ms", "chain_intact")


def peak_memory_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024 * 1024 if sys.platform == "darwin" else 1024)


def run(requests: int):
    """Return one row per tenth of the run, and the number of failed requests."""
    commands, rows, failures, done = list(EXPECTED), [], 0, 0
    block = max(1, requests // 10)
    with closing(System(approve=lambda call: True)) as app:
        while done < requests:
            size = min(block, requests - done)
            start = perf_counter()
            for _ in range(size):
                command = commands[done % len(commands)]
                try:
                    failures += not re.fullmatch(EXPECTED[command], app.run(command))
                except Exception:
                    failures += 1
                done += 1
            per_request = (perf_counter() - start) / size * 1e6
            start = perf_counter()
            intact = app.audit.verify_chain()
            check = (perf_counter() - start) * 1000
            rows.append((done, round(per_request, 1), round(peak_memory_mb(), 1),
                         len(app.audit.records()), app.tokens.tracked(),
                         round(check, 1), int(intact)))
    return rows, failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--requests", type=int, default=20000)
    parser.add_argument("--save", type=Path, help="new directory for the CSV file")
    options = parser.parse_args()
    print(platform.system(), platform.release(), platform.machine(), "| Python",
          platform.python_version(), "| token lifetime", os.getenv("ZTG_TTL", "300"), "s")
    rows, failures = run(options.requests)
    print(f"{'requests':>9}{'us/request':>12}{'peak MB':>9}{'audit records':>15}"
          f"{'token records':>15}{'chain check ms':>16}")
    for done, per_request, memory, audit, tokens, check, _ in rows:
        print(f"{done:>9}{per_request:>12.1f}{memory:>9.1f}{audit:>15}{tokens:>15}"
              f"{check:>16.1f}")
    intact = all(row[-1] for row in rows)
    print(f"Failed requests: {failures} of {options.requests}    "
          f"Audit chain: {'intact' if intact else 'broken'}")
    print(f"Time per request, first and last tenth: {rows[0][1]} and {rows[-1][1]} "
          f"microseconds")
    if options.save:
        options.save.mkdir(parents=True, exist_ok=False)
        with (options.save / "soak.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            writer.writerows(rows)
    return int(failures > 0 or not intact)


if __name__ == "__main__":
    sys.exit(main())
