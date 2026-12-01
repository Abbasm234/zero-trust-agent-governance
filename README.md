# Zero Trust Agent Governance

Capstone project: a zero trust runtime security and capability governance
framework for autonomous multi agent AI systems in enterprise environments.

No agent is trusted by default. Every tool call and every message between
agents passes through a runtime gateway, and each agent holds only the
capabilities its current task needs.

## Status

Week 4 of 8. The design is complete and the first modules are implemented
on the `development` branch. Red team evaluation with Mythos 5.2 is
planned for week 6.

## Repository layout

| Folder | Contents |
| --- | --- |
| `docs/` | Requirements, architecture and module specifications, branching approach |
| `design/` | Architecture diagram (PNG) and its Graphviz source |
| `src/ztgov/` | Python source: identity, tokens, gateway, audit |
| `policies/` | Policy rules read by the gateway |
| `tests/` | Unit tests |

## Running the tests

```
python3 -m unittest discover -s tests -v
```

The code uses only the Python standard library (Python 3.10 or later).

## Branches

- `main` holds reviewed documentation, design files and code that passes its tests.
- `development` holds work in progress. Changes are merged into `main` at the end of each weekly phase.

See `docs/branching-strategy.md` for details.
