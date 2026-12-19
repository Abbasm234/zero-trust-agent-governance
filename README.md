# Zero Trust Agent Governance

Capstone project: a zero trust runtime security and capability governance
framework for autonomous multi agent AI systems in enterprise environments.

No agent is trusted by default. Every tool call and every message between
agents passes through a runtime gateway, and each agent holds only the
capabilities its current task needs.

## Status

The local Unit 6 prototype runs three scripted roles through one gateway.
Its policy checks apply to the integrated command interface. The original HR
demo is retained separately. The Mythos 5.2 evaluation is still pending.

## Integrated session

Run these commands from the project root with Python 3.12 and SQLite support.
No third party runtime dependencies are required.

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

Version numbers follow Semantic Versioning. Versions below 1.0.0 are development releases.

## Repository layout

| Folder | Contents |
| --- | --- |
| `docs/` | Requirements, architecture and module specifications, branching approach |
| `design/` | Architecture diagram (PNG) and its Graphviz source |
| `src/ztgov/` | Python source: identity, tokens, gateway, audit, agent, mock tools |
| `policies/` | Policy rules read by the gateway |
| `tests/` | Unit tests |
| `demo.py` | Terminal demo of the first working version |
| `run_agent.py` | Talk to the HR agent in the terminal |
| `run_tests.py` | Run every unit test with one command |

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

The code uses only the Python standard library (Python 3.10 or later).

## Branches

- `main` holds reviewed documentation, design files and code that passes its tests.
- `development` holds work in progress. Changes are merged into `main` at the end of each weekly phase.
- Short branches such as `fix/revocation` hold one change and are merged into `development`.

See `docs/branching-strategy.md` for details.
