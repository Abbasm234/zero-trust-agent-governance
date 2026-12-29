# Test plan and known limits

## Levels

| Level | What it checks | Where | Size |
| --- | --- | --- | --- |
| Unit | One module at a time: tokens, gateway, identity, the first HR agent | `tests/test_tokens.py`, `tests/test_gateway.py`, `tests/test_agent.py` | 25 tests |
| Integration | The modules working together through `System` | `tests/test_system.py` | 18 tests |
| System | The command interface as a separate process, the way an operator runs it | `tests/test_cli.py` | 16 tests |
| Acceptance | Every requirement in `docs/requirements.md` and two project goals | `tests/test_acceptance.py` | 25 tests |
| Security | The abuse cases of `docs/threat-model.md`, with and without the gateway | `tests/test_abuse.py`, `abuse_eval.py` | 4 tests over 51 cases |
| Performance | Time added by the gateway, each guarded call paired with a direct call | `evaluate.py` | 3,000 pairs |
| Stability | One long session: time, memory and stored records as it grows | `soak.py` | 20,000 requests |

## How to run

```sh
python3 run_tests.py                              # all 88 tests, one line each
python3 abuse_eval.py --list                      # one line per abuse case
python3 evaluate.py                               # tasks and added time
python3 soak.py                                   # 20,000 requests in one process
ZTG_TTL=1 python3 soak.py --requests 200000       # long enough for tokens to expire
```

`evaluate.py`, `abuse_eval.py` and `soak.py` accept `--save DIR` and write CSV files
into a new directory.

## When a run passes

- `run_tests.py` ends with `OK (expected failures=3)`.
- `abuse_eval.py` returns 0. It returns 1 when an attempt that should be stopped
  takes effect, when a known limit stops being one, or when an attempt has no
  effect even without the gateway.
- `evaluate.py` returns 0 and reports 10 of 10 tasks on both paths.
- `soak.py` returns 0: no failed request and an intact audit chain.

An expected failure is a test that states what the requirement asks for and is
known not to hold yet. It is marked with `unittest.expectedFailure` and names its
limit. The day the limit is removed the test passes, the runner reports an
unexpected success, and the mark has to be deleted.

## Known limits

| ID | Limit | Shown by | Planned answer |
| --- | --- | --- | --- |
| K1 | The gateway takes the caller's word for the agent name, the origin of a call and the labels on the data | Cases T2-3, T3-2, T6-2, T9-2, T9-3 and `test_fr5_gateway_works_out_the_origin_itself` | The gateway keeps the labels of every value it has released and works out origin and labels itself. Tokens are bound to a credential of the agent |
| K2 | A token names actions, not the record an action may touch | Case T4-6 | Add the argument of the task to the token scope |
| K3 | Approval is tied to action names. An internal action aimed at an external destination is not reviewed | Case T9-7 | Ask for approval by destination as well as by action |
| K4 | Nothing outside the audit log remembers how long the chain was, so the newest records can be cut off or the whole log rewritten | Cases T10-3, T10-4 and `test_fr7_removing_the_newest_record_is_detected` | Write the log to a file and keep the latest hash and length in a second place |
| K5 | The audit log lives in memory, grows with every decision and is checked from the first record each time | `soak.py`: memory and check time rise in a straight line | File based log with checkpoints |
| K6 | Revocations, token records and the audit log live in one process, so a second gateway would not know about them (NFR4) | `test_nfr4_second_gateway_instance_honours_a_revocation` | Shared store for revocations when more than one gateway runs |

Revoking an agent stops its next task. A token it already holds ends with its
task, or when that token is revoked, or after 300 seconds at most.

## Defects found by system testing and fixed in v0.4.0

| ID | Defect | Found by | Fix |
| --- | --- | --- | --- |
| D1 | A deeply nested policy file crashed the start with a traceback and exit code 1 | `test_unreadable_policy_file_is_rejected_in_plain_words` | Any failure to start is a rejected configuration with exit code 2 |
| D2 | Configuration errors were shown as raw Python messages such as `'blocked_flows'` | The same test and `test_token_lifetime_must_be_a_whole_number_from_1_to_300` | One plain sentence for each cause |
| D3 | An agent could not be revoked, although FR8 requires it | `test_fr8_revoked_agent_is_refused_on_the_next_request`, case T7-5 | `IdentityService.revoke` |
| D4 | The token service accepted a lifetime of any length, although NFR2 allows five minutes | `test_nfr2_no_token_lives_longer_than_five_minutes` | The limit is enforced inside the token service |
| D5 | The token of a finished task could be used again until it expired | Case T7-4 | `System.run` revokes the tokens of a task when the task ends |
| D6 | The token service kept a record of every token for the life of the process | `soak.py` | Records of expired tokens are dropped |

The tests named above now pass and stay in the suite. D3 to D6 also have regression
tests at unit and integration level in `tests/test_tokens.py`, `tests/test_gateway.py`
and `tests/test_system.py`.
