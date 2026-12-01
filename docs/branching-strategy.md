# Branching approach

The repository uses two long lived branches.

- `main` is the stable branch. It holds documentation, design files and code that passes its tests.
- `development` is the working branch. New modules and tests are committed here first.

At the end of each weekly phase, `development` is merged into `main` after the tests pass.
Larger pieces of work can use short feature branches created from `development`,
for example `feature/policy-engine`, and merged back when complete.

Commit messages start with a verb and name the artifact that changed,
for example "Add capability token service with delegation checks".
Documents and code live in the same repository, so a design change and the code
that implements it can be traced through the same history.
