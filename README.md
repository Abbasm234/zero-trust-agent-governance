# Zero Trust Agent Governance

Capstone project: a zero trust runtime security and capability governance
framework for autonomous multi agent AI systems in enterprise environments.

No agent is trusted by default. Every tool call and every message between
agents passes through a runtime gateway, and each agent holds only the
capabilities its current task needs.

## Status

Week 5 of 8. The core logic is implemented and unit tested: identity, capability
tokens with delegation and revocation, the runtime gateway, the audit log and an
HR agent that works through the gateway. Red team evaluation with Mythos 5.2 is
planned for week 6.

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
