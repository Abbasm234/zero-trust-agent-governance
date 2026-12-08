# Zero Trust Agent Governance

Capstone project: a zero trust runtime security and capability governance
framework for autonomous multi agent AI systems in enterprise environments.

No agent is trusted by default. Every tool call and every message between
agents passes through a runtime gateway, and each agent holds only the
capabilities its current task needs.

## Status

Week 4 of 8. The design is complete and the first working version is
implemented: identity, capability tokens, the runtime gateway and the audit log. Red team evaluation with Mythos 5.2 is
planned for week 6.

## Repository layout

| Folder | Contents |
| --- | --- |
| `docs/` | Requirements, architecture and module specifications, branching approach |
| `design/` | Architecture diagram (PNG) and its Graphviz source |
| `src/ztgov/` | Python source: identity, tokens, gateway, audit |
| `policies/` | Policy rules read by the gateway |
| `tests/` | Unit tests |
| `demo.py` | Terminal demo of the first working version |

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

## Running the tests

```
python3 -m unittest discover -s tests -v
```

The code uses only the Python standard library (Python 3.10 or later).

## Branches

- `main` holds reviewed documentation, design files and code that passes its tests.
- `development` holds work in progress. Changes are merged into `main` at the end of each weekly phase.

See `docs/branching-strategy.md` for details.
