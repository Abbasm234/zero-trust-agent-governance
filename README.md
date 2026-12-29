# Zero Trust Agent Governance

Capstone project: a zero trust runtime security and capability governance
framework for autonomous multi agent AI systems in enterprise environments.

No agent is trusted by default. Every tool call and every message between
agents passes through a runtime gateway, and each agent holds only the
capabilities its current task needs.

## Status

Version 1.0.0, the final submission of the capstone. Three scripted roles (HR,
finance, helpdesk) run through one gateway behind a command interface. The original
HR demo is retained separately. The system has been tested at unit, integration,
system and acceptance level and against 51 abuse cases that I wrote from a threat
model with ten scenarios. Six defects found on the way are fixed and six limits are
documented in `docs/test-plan.md`. The code of this version is the code of version
0.4.0. Version 1.0.0 adds an adoption guide and brings the architecture document in
line with the system as built. The Mythos 5.2 red team evaluation has not taken
place.

## Integrated session

Run these commands from the project root on Linux or macOS with Python 3.11 or
later and SQLite support. No third party runtime dependencies are required.

```sh
python3 -m venv .venv
source .venv/bin/activate
export ZTG_TTL=300
export ZTG_POLICY=policies/default_policy.json
python3 -m compileall -q src run_system.py evaluate.py
python3 run_tests.py
python3 run_system.py handoff
python3 run_system.py
```

The handoff command in a fresh process opens ticket 1 for AED 1250.
In the interactive session use `leave sara`, `internal omar`, `external sara`,
`inbox`, `finance`, `handoff`, `share`, and `quit`. The share prompt accepts
a single y for this request only. External HR transfers are always refused.
In single request mode an allowed request returns 0, denial returns 1 and
invalid input or configuration returns 2. Use fake data only. The local
operator is trusted. One process owns the policies, signing secrets, synthetic
SQLite data, mock tools and audit trail. Closing it discards this state.
This setup does not isolate arbitrary Python code or authenticate a human.

ZTG_TTL accepts whole seconds from 1 through 300 and defaults to 300.
ZTG_POLICY defaults to the included JSON file. An override must retain both
external blocks and both approval rules. Restart after a policy change.

## Testing

```sh
python3 run_tests.py                          # 88 tests, one line each
python3 abuse_eval.py --list                  # 51 abuse cases, with and without the gateway
python3 soak.py                               # 20,000 requests in one process
ZTG_TTL=1 python3 soak.py --requests 200000   # long enough for tokens to expire
```

| Level | File | Tests |
| --- | --- | --- |
| Unit | `tests/test_tokens.py`, `tests/test_gateway.py`, `tests/test_agent.py` | 25 |
| Integration | `tests/test_system.py` | 18 |
| System | `tests/test_cli.py` | 16 |
| Acceptance | `tests/test_acceptance.py` | 25 |
| Security | `tests/test_abuse.py` | 4 |

A passing run ends with `OK (expected failures=3)`. The three expected failures
are requirements that do not hold yet. They are listed with the other known limits
in `docs/test-plan.md`. The abuse cases are described in `docs/threat-model.md`.
A workflow in `.github/workflows/tests.yml` runs all of this on Python 3.11 to 3.15
for every push to `main` or `development`, for every pull request and once a week,
together with a lint step and a static security scan. The tools for those two steps
are pinned in `requirements-dev.txt`.

How the project is maintained after a release is described in
`docs/maintenance-plan.md`, and the changes of each release in `CHANGELOG.md`.
A security team that wants to try the framework against its own setup can start
from `docs/adoption-guide.md`.

## Local measurements

```sh
python3 evaluate.py
python3 evaluate.py --save results
```

Use a new directory name each time. The runner checks ten fixed tasks against
expected results and effects with and without the checks. It simulates consent
for a public file. Direct calls are confined to the evaluation script. It also
times three reads, alternating the order within pairs and discarding 100 warmup
pairs per read. Added time equals guarded time minus direct time in each pair.
The summary shows medians and nearest rank 95th percentiles in microseconds.
The CSV retains nanoseconds, including negative differences. Measurements
exclude planning, setup, output, approval delays and network traffic.
These are local functional and timing checks, not a red team evaluation.

## Releases

| Tag | Milestone |
| --- | --- |
| `v0.1.0` | Initial development: design documents, identity, tokens, gateway, audit log |
| `v0.2.0` | Working demo and HR agent behind the gateway |
| `v0.3.0` | Core logic and unit testing complete |
| `v0.4.0` | Integrated system, fixes from system testing, threat model, maintenance plan |
| `v1.0.0` | Final submission: adoption guide, architecture document for the system as built |

Version numbers follow Semantic Versioning. Versions below 1.0.0 are development releases.

## Repository layout

| Folder | Contents |
| --- | --- |
| `docs/` | Requirements, architecture, branching approach, threat model, test plan, maintenance plan, adoption guide |
| `design/` | Architecture diagrams (PNG) of the week 3 design and of the system as built, and the scripts that draw them |
| `src/ztgov/` | Python source: identity, tokens, gateway, audit, workflows, services, system |
| `policies/` | Policy rules read by the gateway |
| `tests/` | Unit, integration, system, acceptance and security tests |
| `run_system.py` | Command interface of the integrated system |
| `evaluate.py` | Tasks and added time, with and without the gateway |
| `abuse_eval.py` | Abuse cases, with and without the gateway |
| `soak.py` | One long session, to watch time and memory |
| `run_tests.py` | Run every test with one command |
| `demo.py`, `run_agent.py` | Terminal demo and HR agent of the first working version |
| `CHANGELOG.md` | What changed in each release |

## Setting up

```
git clone https://github.com/Abbasm234/zero-trust-agent-governance.git
cd zero-trust-agent-governance
python3 -m venv .venv
source .venv/bin/activate
```

There is nothing to install with pip.

## Running the demo

```
python3 demo.py
```

The demo runs in three parts and waits for Enter between them. Part 1 shows
agent identity and capability tokens, part 2 sends six tool calls through the
runtime gateway, and part 3 prints the audit log and checks its hash chain.
All data is synthetic.

## Running the agent

```
python3 run_agent.py
```

Type `leave sara`, `send to manager`, `send outside`, `inbox` or `log`. The
agent plans with simple rules, not a language model, so it runs offline. Each
tool call it makes is checked by the gateway and the decision is printed.
The inbox holds one message with an injected instruction.

## Running the tests

```
python3 run_tests.py
```

or `python3 -m unittest discover -s tests -v`.

The code uses only the Python standard library. The workflow tests the supported
Python versions, 3.11 to 3.15. The code still runs on Python 3.10, which reached
end of life on 1 October 2026.

## Branches

- `main` holds reviewed documentation, design files and code that passes its tests.
- `development` holds work in progress. Changes are merged into `main` at the end of each weekly phase.
- Short branches such as `fix/revocation` or `feature/unit7-system-testing` hold one change and are merged into `development`.

See `docs/branching-strategy.md` for details.
