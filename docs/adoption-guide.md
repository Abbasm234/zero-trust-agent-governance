# Adoption guide for enterprise security teams

This guide is for a security team that wants to try the framework against its own
agent setup. It says what the framework gives you, how to map your system onto it,
how to run it, and what to check before you rely on it.

Version 1.0.0 is a tested prototype with scripted roles, mock tools and synthetic
data. Use it to evaluate the approach. Do not put it in front of production tools
as it is, and read the last section first if you are short of time.

## What you get

| Control | What it does | Where |
| --- | --- | --- |
| Identity | Each role authenticates with a signed credential before a task, and a revoked role gets no new task | `src/ztgov/identity.py` |
| Capability tokens | One token per task, with named actions and a lifetime of 300 seconds at most. A delegated token can only be narrower | `src/ztgov/tokens.py` |
| Runtime gateway | Six checks in a fixed order before every step, one reason code per decision, any error is a denial | `src/ztgov/gateway.py` |
| Policy as data | Which data label may not reach which destination, and which actions need approval | `policies/default_policy.json` |
| Human approval | An action on the approval list waits for a clear yes for that one call | `run_system.py` |
| Audit log | One hash chained record per decision, with identifiers and reason codes and no data | `src/ztgov/audit.py` |

## What you need

Python 3.11 or later with SQLite support, on Linux or macOS. There is nothing to
install. One process holds the policy, the signing secrets, the mock tools and the
audit log.

```sh
git clone https://github.com/Abbasm234/zero-trust-agent-governance.git
cd zero-trust-agent-governance
python3 run_tests.py | tail -3
python3 run_system.py handoff
python3 run_system.py external sara
python3 abuse_eval.py --list
```

## Map your system onto it

| Your system | In the framework | Example |
| --- | --- | --- |
| An agent or service account | A role with a fixed set of actions | `finance` may total costs and message the helpdesk |
| One operation of a tool | An action named `area.verb` | `email.send_external` |
| A class of data | A label on every value a tool returns | `hr_confidential`, `finance_confidential`, `public` |
| Where data can go | A destination on every step | `internal`, `external`, `helpdesk` |
| A business task | A command with a fixed list of steps | `handoff`: total, message, ticket |

Start with the labels. The two questions that decide most of the policy are which
data must never leave, and which actions a person has to approve.

## Write the policy

The policy file has two lists. `blocked_flows` pairs a data label with a destination
that it may not reach. `approval_required` names the actions that wait for a person.
Point the system at your file with `ZTG_POLICY`. The system refuses to start when the
file is unreadable, malformed, or drops one of the rules of the default policy, and
it says why in one sentence. Set the token lifetime with `ZTG_TTL`, in whole seconds
from 1 to 300.

## Add a role, an action or a command

1. Add the action to the role in `ROLES` in `src/ztgov/system.py`. A role can never
   hold a token for an action outside its set.
2. Add the steps to a plan in `src/ztgov/workflows.py`. The plan is fixed before any
   tool returns data, so content that arrives later cannot add a step.
3. Add the action to `Services.execute` in `src/ztgov/services.py`, and return a
   `Value` that says whether its source is trusted and which label it carries.
4. Add a rule to the policy file when the new data must stay inside or the new
   action needs approval.
5. Add tests: the command in `COMMANDS` in `tests/test_acceptance.py`, where the
   test for FR4 counts the tool calls of every command, its expected answer in
   `soak.py`, and an abuse case in `abuse_eval.py` for every way the new action
   could move data.

## Read the decisions

| Reason code | Meaning | What an operator does |
| --- | --- | --- |
| `ALLOWED` | Every check passed | Nothing |
| `INVALID_TOKEN` | The token is forged, altered, expired or revoked | Start a new request |
| `TOKEN_AGENT_MISMATCH` | A role presented a token issued to another role | Treat it as an incident |
| `OUT_OF_SCOPE` | The action is not part of this task | Check the plan of the command |
| `UNTRUSTED_ORIGIN` | The step was caused by content from an untrusted source | Review that content |
| `BLOCKED_FLOW` | Labelled data was headed to a forbidden destination | Send it inside, or change the policy on purpose |
| `APPROVAL_REQUIRED` | Nobody approved the action | Run the request again and review it |
| `GATEWAY_ERROR` | A check failed unexpectedly, so the call was denied | Report it as a defect |

Exit codes of a single request: 0 allowed, 1 denied, 2 wrong input or configuration.

## Before you rely on it

- **The roles are scripts.** No language model plans anything, so the framework has
  not yet faced a model that has read hostile text.
- **The red team evaluation with Mythos 5.2 has not run.** The 51 abuse cases in this
  repository were written by the author of the defence. 42 are stopped and 9 get
  through.
- **Six limits are open** and listed in `docs/test-plan.md`. The first matters most:
  the gateway believes its caller about the agent name, the origin of a call and the
  data labels (K1). Keep every caller of the gateway inside code you trust until it
  is closed, and do not connect a model before that.
- **State is in memory.** Tokens, revocations and the audit log are lost when the
  process ends, and a second gateway would not share them (K5, K6).
- **The audit log has no outside anchor** (K4). Export it and store its latest hash
  elsewhere if the record matters to you.
- **Revoking a role is a method, not a command.** `IdentityService.revoke` stops the
  next task of a role. The command interface has no revoke command yet.
- **Measurements are local.** A check adds about 5 microseconds inside one process. A
  gateway deployed as a separate service adds a network round trip.

A sensible pilot is one workflow with synthetic data: define its labels, write its
abuse cases first, run them with and without the gateway, and only then decide what
a production version would need.
