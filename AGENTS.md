# Plugin contributor guide

Start from the [migration register](docs/migration.md). Identify the source issue and receiving work slice before changing a component. Keep the host contract, permissions, and installed-host acceptance with the linked Talos owner.

For a guest extraction, use a standalone locked Rust workspace, pin the public protocol and Test Kit release, and build from a clean checkout. Record the source commit, artifact digest, conformance result and host consumption result in the receiving owner. For a native helper, also record the actual platform, authorization and device receipt. Retain the existing producer until equivalent coverage and host consumption pass.

Use the [procedure map](docs/procedures.md) for intake, claims, validation, handoff and release. Run `python3 scripts/governance.py` before submitting a change.

[Task and documentation router](docs/README.md) lists the accountable maintainer and the entry point for each record.
