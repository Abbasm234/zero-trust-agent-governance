# Maintenance plan

How the system is kept working after a release. One person maintains it, so the
plan leans on automation and on rules that are easy to follow alone.

## Four kinds of maintenance

| Kind | What it means here | Example |
| --- | --- | --- |
| Corrective | Fix a defect that a test, a user or the red team reports | The six defects fixed in v0.4.0 |
| Adaptive | Keep up with the platform: Python releases, GitHub Actions versions, the operating system of the host | Python 3.10 reached end of life on 1 October 2026. The workflow tests 3.11 to 3.15 |
| Perfective | Improve what works: remove a known limit, add a role, make a message clearer | Limits K1 to K6 in `docs/test-plan.md` |
| Preventive | Look for trouble before it shows: scheduled test runs, security scan, soak test, review of the threat model | Weekly workflow run, soak test before each release |

## Schedule

| When | What | How |
| --- | --- | --- |
| Every push to `main` or `development`, every pull request | Compile, 88 tests, abuse cases, evaluation, short soak test, lint and security scan | `.github/workflows/tests.yml` |
| Every Monday | The same workflow on a timer, so a change in Python or in the runner is noticed without a commit | `schedule` trigger |
| Before each release | Full soak test and three evaluation runs on the reference machine, results saved outside the repository | `soak.py`, `evaluate.py --save` |
| Every month | Update the pinned tools in `requirements-dev.txt` and the action versions in the workflow. Read the security advisories for Python. GitHub switches off the timer of a public repository after 60 days without activity, so this commit also keeps the weekly run alive | Branch `fix/tooling`, then the normal route |
| Every October | Add the new Python release to the workflow and drop the one that reached end of life | Edit the version list in the workflow |
| After each red team run | Add every new attack as an abuse case, fix or record it as a limit, update the threat model | `abuse_eval.py`, `docs/threat-model.md` |

## Route of a change

1. A bug report or an enhancement request is opened as a GitHub issue from one of
   the two templates in `.github/ISSUE_TEMPLATE/`. The template asks for the kind
   of maintenance and, for a defect, the version and the command that shows it.
2. Issues are handled in this order: a defect that lets through an attempt that
   should be stopped, any other defect, adaptive work with a date attached to it,
   then enhancements.
3. Work happens on a short branch from `development`: `fix/...` for a defect,
   `feature/...` for anything new.
4. For a defect, the test that shows it is written first and must fail. Then the
   fix is made and the whole suite must pass.
5. The branch is merged into `development`, through a pull request when the
   checks should run before the merge. Every push to `development` or `main` runs
   the workflow, and a red run is fixed before anything else is merged.
6. `development` is merged into `main` for a release. The release gets an annotated
   tag, an entry in `CHANGELOG.md` and a GitHub release.

A security weakness should not be described in a public issue. Private
vulnerability reporting on GitHub is turned on for the repository, so a report
reaches the maintainer first: open the Security tab and choose "Report a
vulnerability".

## Version numbers

Semantic Versioning. While the major version is 0, a minor version marks a
milestone and a patch version carries fixes only. `v1.0.0` is the final submission
of the capstone. From then on: a fix raises the patch number, a new role, action or
policy key raises the minor number, and a change that makes an existing policy file
or token invalid raises the major number.

## Configuration

- The policy is one JSON file in `policies/`, kept under version control. A change
  to the policy is reviewed like a change to the code. The system refuses to start
  with a policy that drops one of the required rules.
- `ZTG_POLICY` and `ZTG_TTL` are the only settings. Both are checked at start and
  a wrong value stops the start with one plain sentence.
- Signing secrets are generated when the process starts and are never written to
  disk or to the repository.
- The reference machine for measurements and its Python version are written at the
  top of every saved result.

## Risks after deployment

| Risk | Sign | Answer | If it happens |
| --- | --- | --- | --- |
| A new attack gets through the gateway | Red team run or a report | Abuse case first, then fix, then a patch release | Revoke the agent, tighten the policy file, restart |
| A known limit (K1 to K6) is used once roles are driven by a model | Abuse case of that limit | Close K1 before any model is connected | Keep roles scripted until K1 is closed |
| The audit log is lost or cut | Chain check, missing records | File based log with a second copy of the latest hash (K4, K5) | Treat the period as unaudited and review it by hand |
| A policy change weakens a rule | Start is refused, or an abuse case fails | Policy under version control, checks at start, abuse cases in the workflow | Return to the last tagged policy |
| Memory grows in a long session | Soak test | Token records are dropped after expiry. Audit log moves to a file | Restart in a quiet hour. Tokens and the log start empty |
| Python or an action version goes out of support | Weekly run fails or a warning appears | Monthly and yearly updates above | Pin the last working version, then fix |
| Operators misread a refusal | Questions, repeated attempts | Plain reason codes and one line of advice. Usability test with real operators | Add the case to the README |
| The single maintainer is unavailable | No commits, red workflow | Everything needed is in the repository: plan, tests, changelog | Another person can take over from the documents |
