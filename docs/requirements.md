# System requirements

## Functional requirements

| ID | Requirement |
| --- | --- |
| FR1 | Every agent authenticates to the identity service with a signed credential before it can act. |
| FR2 | The token service issues a capability token for each task, limited to named actions and a short lifetime. |
| FR3 | When an agent delegates work, the new token can only be equal to or narrower than the one it holds. |
| FR4 | Every tool call and every message between agents passes through the runtime gateway. |
| FR5 | Every value carries a provenance label (trusted or untrusted) and a data classification. Untrusted content cannot add actions to a task. |
| FR6 | The gateway returns allow or deny with a reason code, based on token scope, action, data label and destination. |
| FR7 | The audit module records every decision in an append only log without storing the data itself. |
| FR8 | The security role can revoke a token or an agent, and the change takes effect on the next request. |
| FR9 | High risk actions, such as sending data outside the organization, wait for user approval. |

## Non functional requirements

| ID | Category | Requirement |
| --- | --- | --- |
| NFR1 | Performance | The gateway adds a median delay under 200 milliseconds per tool call. |
| NFR2 | Security | The gateway fails closed. Tokens are signed with HMAC SHA 256 and expire within 5 minutes. |
| NFR3 | Reliability | Any internal error in the gateway results in a denial, and every policy path has a unit test. |
| NFR4 | Scalability | The gateway keeps no session state, so more instances can be added behind a load balancer. |
| NFR5 | Usability | A denial returns a plain reason code, and policies are stored as readable files. |
| NFR6 | Privacy | Logs hold agent identifiers and reason codes only. The prototype uses synthetic data. |
| NFR7 | Maintainability | Each module has its own interface and tests, and all changes go through version control. |
