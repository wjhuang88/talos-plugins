# Plugin pull request checks

Status: Complete

Completion Commit: 4d7adc0a36821759dae2c988dc7cc7c0cb8ca3f9

Use the existing required `Language delivery` result to enforce the selected
Language, Computer and Browser checks on pull requests. Keep the main
Language build and its exact release evidence. This task only owns workflow
orchestration, tests and the [CI guide](../language-ci.md).

## Selection on 2026-12-26

At `2461b37`, I001 has delivered and I002 remains with [Browser](browser-extraction.md)
under #186. Leave [Computer](computer-extraction.md) with #157, the completed
migrations closed and #80 and #81 deferred. No new migration or iteration.
The migration manifest and its derived Board continue to describe those
owners. The Talos CI task owns host changes separately.

## Execution

Use Standard mode with no deferred tracker. The maintainer authorized
registration, independent review and verified merges. Work in a separate
checkout with existing runners and locked dependencies. No new services,
product changes, device actions, branch rules, tags, signing or publication.

1. After the claim reaches main, test documentation, component, shared and
   uncertain diffs. Keep governance ahead of builds and run each selected
   matrix once. Reject missing, skipped, failed or cancelled required work.
2. Validate the routing and release job contracts, update the guide and run
   governance and its fixtures. Preserve the native and manual checks.
3. Check concurrent changes, independent review and exact-head CI before
   merging the implementation PR. Record the existing merge commit here and
   update the [task index](README.md).

On failure stop dependent work, preserve the example and retry after a fix.
Record any blocked check and the next command here. Roll back by reviewed PR.

## Verification on 2026-12-27

The PR workflow runs governance once, calls the selected workflows and checks
each result. The main and manual Language jobs retain their release contract.
The local routing test exercises all eight selections, unexpected skips,
missing outputs, failures, cancellations, renames and deletions. The Windows
fixture now writes the same LF build record as the Linux signing job.

The local governance, routing, release protection and five-target checks
passed. On Linux, Python 3.14 exercised the real Kit symlink case and
`cargo test --locked --workspace` passed. Windows verified the LF record.
The local Windows account could not create a symlink for the Linux fixture.

Independent agent review approved `64df2b2819aa1d4c39d42d6d78d9087ecbaa7c47`.
The maintainer’s authorization is recorded separately on
[#193](https://github.com/wjhuang88/talos-plugins/pull/193).
The [PR run](https://github.com/wjhuang88/talos-plugins/actions/runs/51972655258)
passed all 22 selected jobs. The nested Language governance job was skipped
because the caller had already checked governance.

On the merge commit, [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/51974002105)
passed all nine jobs in the first attempt.
[Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51974002050)
passed all eleven, including five inactive installations.
[Browser](https://github.com/wjhuang88/talos-plugins/actions/runs/51974002101)
passed its offline checks. These checks confer no device or publication authority.

## Collaboration Claim

| Field | Value |
|---|---|
| Claim State | Closed |
| Responsible Actor | @wjhuang88 |
| Executing Agent | Codex / GPT-6 |
| Work Slice | Plugin PR routing, prerequisite handling and result aggregation |
| Claimed At | 2026-12-26 |
| Source Issue | None |
| Governance Claim PR | #190 |
| Authorization Mode | Single-maintainer merge |
| Authorization Evidence | Maintainer requires independent agent review and passing CI before merge. The shared account records the merge decision separately. |
| Implementation PR | #193 |
| Last Updated | 2026-12-27 |
| Handoff / Release Condition | Record the merged checks and evidence here or hand off the remaining checks explicitly. |

[#190](https://github.com/wjhuang88/talos-plugins/pull/190) established the assignment on main.
