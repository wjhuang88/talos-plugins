# Contributor procedures

The links pin the Talos procedures used for the initial migration. The receiving maintainer reviews this mapping when updating the baseline.

| Talos procedure | Application in the plugin repository |
|---|---|
| [REQUIREMENT-INTAKE](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/REQUIREMENT-INTAKE.md) | Record the source issue, receiving owner, capability and acceptance in the migration register. |
| [NEW-FEATURE](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/NEW-FEATURE.md) | Identify the public host contract and Test Kit version before defining a plugin feature. |
| [AGENT-COLLABORATION](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/AGENT-COLLABORATION.md) | Claim a bounded slice in the receiving repository. Verify the effective claim on its default branch before implementation. Coordinate host work through its own owner. |
| [START-ITERATION](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/START-ITERATION.md) | Inventory planned and active work before allocating an iteration. Name a runnable plugin deliverable. |
| [ITERATION-WORKFLOW](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/ITERATION-WORKFLOW.md) | Keep an owner record with implementation commits, candidate digests and platform receipts. |
| [CHANGE-CONTROL](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/CHANGE-CONTROL.md) | Review changes to compatibility, supported platforms or release scope with affected host owners. |
| [GIT-WORKFLOW](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/GIT-WORKFLOW.md) | Review staged changes, use conventional commits, and obtain checks and review for the candidate SHA. |
| [LOCAL-DEV](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/LOCAL-DEV.md) | From a clean plugin checkout run python3 scripts/governance.py. Build extracted guests in their locked workspace against pinned published contracts. |
| [TESTING](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/TESTING.md) | Run contract vectors with the pinned Test Kit. Record native device results separately from mocks and installed-host results. |
| [DEPENDENCY-UPGRADE](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/DEPENDENCY-UPGRADE.md) | Review license, target support and ABI compatibility before updating a lockfile or pinned Test Kit. |
| [DOC-CHECK](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/DOC-CHECK.md) | Update the migration owner, manifest and derived board. Run python3 scripts/governance.py --render followed by python3 scripts/governance.py. |
| [LONG-RUNNING-TASK](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/LONG-RUNNING-TASK.md) | Record last verified SHA, command, evidence, residual and next executable step at handoff. |
| [RELEASE](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/RELEASE.md) | Use a protected immutable plugin tag. Record source SHA, target matrix, pinned host or Test Kit, signed digests and provenance. |
| [RELEASE-WORKFLOW](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/RELEASE-WORKFLOW.md) | Test the candidate bytes, publish through a restricted job after every required target passes, and roll back by selecting a previously verified release. |
| [EVOLUTION-FEEDBACK](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/EVOLUTION-FEEDBACK.md) | Record regressions with their reproduction, fix, verification and affected owner. |
| [GIT-COMPAT-001-I324-WINDOWS-VALIDATION](https://github.com/wjhuang88/talos/blob/e9c764d81dd6195fef8597853d329159ce305e4e/docs/sop/GIT-COMPAT-001-I324-WINDOWS-VALIDATION.md) | Host-only historical qualification for Talos Git compatibility. Plugin Windows helpers use their own device qualification under COMPUTER-001. |
