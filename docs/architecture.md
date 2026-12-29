# Architecture and module specifications

The diagram is in `design/architecture.png`.

## Data flow

1. A user sends a request to an agent.
2. The agent authenticates to the identity service and asks the token service for a task token.
3. The agent proposes a tool call. The call and the token go to the runtime gateway.
4. The gateway verifies the token, asks the policy engine for a decision and records the decision in the audit log.
5. If the call is allowed, the gateway forwards it to the tool and returns the result with a provenance label.
6. When an agent delegates to another agent, the message passes through the gateway and carries a narrower token.

## Modules

| Module | Input | Output | Method |
| --- | --- | --- | --- |
| Identity service (`identity.py`) | Agent identifier, role, credential | Signed credential, authentication result | HMAC signed credentials checked before every task. A revoked agent no longer authenticates |
| Capability token service (`tokens.py`) | Agent identity, task, requested actions | Signed token with scope and expiry, or a narrower delegated token | HMAC SHA 256 signature, subset check on delegation, revocation list |
| Runtime gateway (`gateway.py`) | Tool call or agent message, token, provenance labels | Allow or deny with reason code, forwarded call | Token verification, policy check before every call, fail closed |
| Policy engine (`gateway.py`, `policies/`) | Action, data label, destination | Decision and reason code | Rules stored as data, evaluated in a fixed order |
| Monitoring and audit (`audit.py`) | Decision events | Append only log, revocation requests | Hash chained records without payload data |
| Workflows (`workflows.py`) | A command from the operator | A fixed list of steps: agent, action, argument, destination | Scripts chosen before any tool returns data, so content cannot add a step |
| System (`system.py`) | Command, settings from the environment | Result or advice, decisions in the audit log | Issues one token per task and role, sends every step through the gateway, revokes the tokens when the task ends |
| Services (`services.py`, `tools.py`) | Allowed calls | Results labelled by source | Simulated email, file, ticketing and database tools |
