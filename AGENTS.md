# Plugin contributor guide

Start from the [migration register](docs/migration.md). Identify the source issue and receiving work slice before changing a component. Keep the host contract, permissions, and installed-host acceptance with the linked Talos owner.

For a guest extraction, use a standalone locked Rust workspace, pin the public protocol and Test Kit release, and build from a clean checkout. Record the source commit, artifact digest, conformance result and host consumption result in the receiving owner. For a native helper, also record the actual platform, authorization and device receipt. Retain the existing producer until equivalent coverage and host consumption pass.

Use the [procedure map](docs/procedures.md) for intake, claims, validation, handoff and release. Run `python3 scripts/governance.py` before submitting a change.

[Task and documentation router](docs/README.md) lists the accountable maintainer and the entry point for each record.

For workflow changes follow [Reviewing external Actions](docs/language-ci.md#reviewing-external-actions). Governance checks the full commit and version of each external Action against `scripts/action_pins.py`.

Keep the host and receiving issue links together in the migration row and its task file. Register the task path in `.agent-governance/manifest.toml`. For a completed migration, record `Status: Complete` and one `Completion Commit: <full SHA>` in the task file before setting the claim to `Closed`. Cite an already merged implementation or evidence commit. Retain the actor and receiving claim PR for handoff, release and closure. Reviewers still check that the evidence satisfies the task.

Run `python3 scripts/governance.py --render` to refresh the Board. In a full checkout, run `python3 scripts/governance.py --base origin/main` after refreshing the base and `python3 -B scripts/test_governance.py` to check the fixtures. CI checks ancestry against the target commit before accepting a closeout.
