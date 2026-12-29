# Architecture and module specifications

Two diagrams are kept in `design/`. `architecture_built.png` shows the system as
built, and this document describes it. `architecture.png` is the design of week 3
and is kept for the record. It shows agents driven by a language model and a gateway
that forwards calls, which the prototype does not have.

## Data flow

The numbers match the diagram of the system as built.

1. An operator types a request into the command interface.
2. The system module asks the planner for the steps of that request. The plan is
   fixed before any tool returns data.
3. Each role that takes part authenticates to the identity service.
4. The token service issues one root token for the task and one narrower token for
   each role.
5. The system module sends each step with its token to the runtime gateway.
6. The gateway verifies the token: its signature, its expiry time, revocation along
   the whole delegation chain, and that it belongs to the calling role.
7. The gateway checks the scope of the token, the origin of the call and the data
   flow rules of the policy file.
8. An action on the approval list waits for the answer of the operator. The token
   is verified once more afterwards.
9. The gateway records its decision in the audit log and returns it with a reason
   code.
10. The system module calls the service only for an allowed step.
11. The result comes back with a label that records its source and its
    classification. When the task ends, its tokens are revoked.

The gateway returns a decision and does not forward the call itself. All modules run
in one process, so the check holds as long as the system module is the only caller
of the services. The gateway also takes the agent name, the origin of a call and the
data labels from its caller. Both points are recorded as known limit K1 in
`docs/test-plan.md`.

## Modules

| Module | Input | Output | Method |
| --- | --- | --- | --- |
| Command interface (`run_system.py`) | A request typed by the operator | One line per decision, the result or one line of advice, an exit code | Single request or session. Asks the operator before an action on the approval list |
| System (`system.py`) | Command, settings from the environment | Result or advice, decisions in the audit log | Issues one token per task and role, sends every step through the gateway, revokes the tokens when the task ends |
| Workflows (`workflows.py`) | A command from the operator | A fixed list of steps: agent, action, argument, destination | Scripts chosen before any tool returns data, so content cannot add a step |
| Identity service (`identity.py`) | Agent identifier, role, credential | Signed credential, authentication result | HMAC signed credentials checked before every task. A revoked agent no longer authenticates |
| Capability token service (`tokens.py`) | Agent identity, task, requested actions | Signed token with scope and expiry, or a narrower delegated token | HMAC SHA 256 signature, subset check on delegation, revocation along the chain, lifetime of 300 seconds at most |
| Runtime gateway (`gateway.py`) | A step with its token, data labels and origin | Allow or deny with a reason code | Six checks in a fixed order before every step, fail closed |
| Policy engine (`gateway.py`, `policies/`) | Action, data label, destination | Decision and reason code | Rules stored as data, evaluated in a fixed order |
| Audit log (`audit.py`) | Decisions of the gateway | Append only log, result of a chain check | Hash chained records without payload data |
| Services (`services.py`, `tools.py`) | Allowed steps | Results labelled by source and classification | Simulated email, file, ticketing and database tools |
