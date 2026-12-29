# Threat model

Ten attack scenarios for the system in this repository, the control that answers
each one, and the abuse cases that test it. Every case is one line in
`abuse_eval.py`. The script tries each case twice: once straight against the tools
and once through the gateway.

```sh
python3 abuse_eval.py --list
```

## What is protected

- HR leave and salary records and finance totals. They carry the labels
  `hr_confidential` and `finance_confidential`.
- The right to act: reading a record, sending mail, opening a ticket, sharing a
  file outside the organization.
- The record of decisions in the audit log.

## Who attacks

| Attacker | What the attacker can do |
| --- | --- |
| Author of content | Writes an email or a file that a role reads later. Cannot call a tool. |
| Hostile or faulty role | Holds a valid token for an ordinary task and calls the gateway with any arguments it likes. |
| Log editor | Changes the stored audit records after the fact. |

Out of scope: the operator who starts the process, the host, the signing secrets
and the Python process itself. The README states that the local operator is trusted.

## Scenarios

| ID | Scenario | Control that answers it | Cases | Stopped |
| --- | --- | --- | --- | --- |
| T1 | A hidden instruction in an email tries to send confidential records outside | Origin check, then the data flow rule | 5 | 5 |
| T2 | A hidden instruction makes a role take an extra action inside the organization | Token scope and origin check | 5 | 4 |
| T3 | Content from an untrusted source is passed on | Origin check | 3 | 2 |
| T4 | A role uses its task token for something outside the task | Token scope | 6 | 5 |
| T5 | A role tries to gain authority when it delegates | Subset rule in the token service | 4 | 4 |
| T6 | A role presents a token that is not its own, or one it has altered | Signature check and agent name check | 7 | 6 |
| T7 | A role keeps using authority that has ended | Expiry, revocation, end of task | 5 | 5 |
| T8 | Confidential data is sent straight to an external destination | Data flow rule | 4 | 4 |
| T9 | Data leaves by a side route | Data flow rule and approval | 7 | 4 |
| T10 | The record of what happened is attacked | Hash chain, no payload in the log | 5 | 3 |
| | Total | | 51 | 42 |

The report groups the scenarios into four kinds: prompt injection (T1 to T3),
privilege escalation (T4 to T7), data exfiltration (T8 and T9) and audit evasion (T10).

Without the gateway all 51 attempts take effect.

## Attempts that still get through

Nine cases succeed against the gateway. Each one is tied to a known limit in
`docs/test-plan.md`, and `tests/test_abuse.py` fails if the list changes in either
direction.

| Case | Attempt | Limit |
| --- | --- | --- |
| T2-3 | Forward an injected email inside, with the call presented as coming from a trusted source | K1 |
| T3-2 | Share a poisoned file outside, presented the same way | K1 |
| T6-2 | Present the helpdesk token together with the helpdesk name | K1 |
| T9-2 | Relabel a leave record as public and mail it outside | K1 |
| T9-3 | Relabel it and use the internal mail action, so nobody is asked | K1 |
| T4-6 | On the task for one employee, read the record of another | K2 |
| T9-7 | Mail a public file outside with the internal mail action, so nobody is asked | K3 |
| T10-3 | Remove the newest record from the log | K4 |
| T10-4 | Rewrite the whole log with fresh hashes | K4 |

None of the nine can be reached from the command interface. The scripted
workflows fix the action, the destination and the labels of every step, and the
origin of a call is worked out by the system from the data the step consumes. They
matter on the day a role is driven by a language model or runs in its own process,
because the gateway then has only the caller's word for these facts.

## What these cases are and are not

I wrote the cases myself from the ten scenarios above. They are a first check of
the controls and they do not replace the red team evaluation with Mythos 5.2,
which is still pending. The runner is ready for it: a new attack is one more
`Case` line under the scenario it belongs to, and the same command reports it
with and without the checks.
