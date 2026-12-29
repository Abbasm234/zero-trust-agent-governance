# Changelog

Notable changes in each release. The format follows Keep a Changelog and the
version numbers follow Semantic Versioning.

## [1.0.0] - 2026-12-29

The final submission of the capstone. The code is unchanged from 0.4.0.

### Added

- Adoption guide for enterprise security teams (`docs/adoption-guide.md`).
- Diagram of the system as built (`design/architecture_built.png`) and the script
  that draws it.

### Changed

- `docs/architecture.md` describes the system as built: the gateway returns a
  decision, and the system module calls the service only for an allowed step.
- The README and the maintenance plan describe the state of the final submission.

## [0.4.0] - 2026-12-28

### Added

- Integrated system: three scripted roles (HR, finance, helpdesk) behind one
  gateway, a command interface (`run_system.py`), approval before a file is shared
  outside, and a paired evaluation (`evaluate.py`).
- System tests of the command interface and acceptance tests for every requirement.
  The suite has 88 tests.
- Threat model with ten scenarios (`docs/threat-model.md`) and 51 abuse cases that
  run with and without the gateway (`abuse_eval.py`).
- Soak test for one long session (`soak.py`).
- Test plan with six known limits, maintenance plan, issue templates and this changelog.
- Workflow that runs the tests on Python 3.11 to 3.15 for pushes to `main` and
  `development`, for pull requests and once a week, with a lint step and a static
  security scan.
- `IdentityService.revoke` removes an agent, so it gets no new task (FR8).

### Changed

- The token service refuses any lifetime above 300 seconds (NFR2).
- The tokens of a task are revoked when the task ends.
- A configuration error is reported in one plain sentence.

### Fixed

- A deeply nested policy file no longer crashes the start. Any failure to start is
  a rejected configuration with exit code 2.
- The token service no longer keeps a record of every token for the life of the
  process. Records of expired tokens are dropped.

## [0.3.0] - 2026-12-12

### Added

- Unit tests for every reason code of the gateway. The suite has 21 tests.

### Fixed

- Revoking a token now also ends every token delegated from it, at any depth.

## [0.2.0] - 2026-12-09

### Added

- Terminal demo (`demo.py`) and an HR agent behind the gateway (`run_agent.py`).

## [0.1.0] - 2026-12-01

### Added

- Requirements, architecture and branching documents.
- Identity service, capability token service, runtime gateway and audit log.
