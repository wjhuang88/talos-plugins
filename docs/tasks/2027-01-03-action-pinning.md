# CI-001 · Plugin workflow Action references

Status: Complete

Completion Commit: 701d7477e93d3007639acbe4df5d3c24dcafe294

This assignment and activation take effect together when #250 reaches main.

The [Talos issue](https://github.com/wjhuang88/talos/issues/1543) requests
verified, immutable external Actions and a reproducible update procedure.
This task owns this repository's CI inputs and checks. Follow the
[previous workflow task](2026-12-26-ci-workflow-gates.md) and its #190
assignment. The task index tracks infrastructure. No component is being
migrated and no migration register, manifest claim or Board row changes.

## Selection and authority

At `78272eb` I001–I005 are complete. Leave I006 and #210 with their owner,
retain #10, #197 and deferred #80 and #81, and start no product iteration.
No other open PR owns this change. Talos has its own assignment.
Use Standard mode, no deferred tracker. On 2027-01-03 (Shanghai) the
maintainer authorized isolated checkouts, local checks, commits, pushes,
claim, implementation and closure PRs, independent Agent review, verified
single-maintainer merges and updates to Talos #1543. Only existing runner
allowances. No paid, destructive, signing, publishing, device or branch
protection operations. Preserve guest, host and delivery behavior.

## Collaboration Claim

| Field | Value |
|---|---|
| Claim State | Closed |
| Responsible Actor | @wjhuang88 |
| Executing Agent | Codex / GPT-6 |
| Work Slice | CI-001 P1–P3 · plugin workflow Action references, enforcement and maintenance |
| Claimed At | 2027-01-03 |
| Source Issue | wjhuang88/talos#1543 |
| Governance Claim PR | #250 |
| Authorization Mode | Single-maintainer merge |
| Authorization Evidence | Sole maintainer authorized this scope after independent Agent review and passing exact-head checks. Only the shared account is available. |
| Implementation PR | #251 |
| Last Updated | 2027-01-03 |
| Handoff / Release Condition | Verify the checks below and cite the existing implementation on main before closing. |

## Checkpoints

1. **P1 · Inventory.** After this claim reaches main, verify each upstream
   version and commit, including write jobs and existing pins. At selection
   29 of 53 uses in eleven workflows were mutable. Keep the version visible.
   Reject an unverified origin and preserve local workflow calls.
2. **P2 · Enforce.** After P1, pin every external reference. Gate new
   references in the existing governance path. Exercise passing and failing
   fixtures and document verification, update and rollback in the
   [CI guide](../language-ci.md). Keep the existing Python runtime and
   block on missing evidence. Revisit the check if the workflow syntax
   or governance entry point changes. Keep Language delivery, all required
   component jobs, triggers, timeouts, permissions and release controls.
3. **P3 · Verify and close.** After P2, run `python3 scripts/governance.py
   --base origin/main`, the governance, routing and release fixtures,
   workflow lint and `cargo test --locked --workspace` with Rust 1.99.0.
   Verify the exact PR head, selected jobs and the main pushes. Require
   independent Agent technical and supply-chain review, a separate
   shared-account merge decision and a fresh conflict and claim check.
   Record the existing implementation commit before closing this task
   and updating the [index](README.md) and Talos #1543.

Append the current revision, results, risks and next check at each boundary.
On failure preserve the example, stop dependent checks and diagnose before
retry. Roll back through a reviewed change to a previously verified commit.
Keep incomplete work in Review and report the gap to the Talos issue.

## P1 and P2 · 2027-01-03 (Shanghai)

The claim landed at `4d4972c409f6336fff70eec72282aad8601af8b2`.
[Main](https://github.com/wjhuang88/talos-plugins/actions/runs/53322983798)
passed all nine jobs on attempt 1. The protected publisher already used
Checkout v7.0.1. It stays byte-identical. On 2027-01-02 UTC the GitHub API
matched the official repositories, release tags, verified commits and
`action.yml` at all five [pinned revisions](../../scripts/action_pins.py).
All are JavaScript actions with no nested `uses`.

| Upstream | Version | Direct uses |
|---|---|---:|
| [actions/checkout](https://github.com/actions/checkout/commit/11d5960a326750d5838078e36cf38b85af677262) | v4.4.0 | 9 |
| [actions/checkout](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) | v7.0.1 | 11 |
| [actions/download-artifact](https://github.com/actions/download-artifact/commit/d3f86a106a0bac45b974a628896c90dbdf5c8093) | v4.3.0 | 8 |
| [actions/setup-python](https://github.com/actions/setup-python/commit/a26af69be951a213d495a4c3e4e4022e16d87065) | v5.6.0 | 15 |
| [actions/upload-artifact](https://github.com/actions/upload-artifact/commit/ea165f8d65b6e75b540449e92b4886f43607fa02) | v4.6.2 | 10 |

Compared the parsed YAML and each changed line with that base after
resolving the previous inputs. All 53 external uses now have reviewed
40-digit commits and versions. All five local calls across eleven files
are intact. No exceptions. The existing governance job checks the list,
including new workflows. See the [procedure](../language-ci.md#reviewing-external-actions)
for updates and rollback. The runners still report Node 20 actions running
on Node 24. A runtime upgrade needs its own compatibility review.

### P3 · Local checks

With Rust 1.99.0, formatting, locked workspace tests (74 passed, zero
ignored) and locked workspace Clippy with all targets and denied warnings
passed. Governance render and base comparison left the migration register
and Board unchanged. All 77 tests across governance, routing, protection,
GitHub staging, language transfer, Kit, draft, Computer targets and release
index passed. actionlint 1.7.12 passed with shellcheck and pyflakes disabled.

The first staging attempt lacked `target/bundles`. Recovered the development
and two test repositories from the main run above (artifacts 18475897833,
18476058320 and 18476675816), matched all three GitHub SHA-256 digests and
regenerated the 40-line record with `scripts/record_language_files.py`.
Used the local packager with offline doubles for the release APIs. No live
signing or publishing. Next check the exact PR commit, all three component
outputs, independent review and the resulting main runs before closure.

### P3 · Verification and closure

[PR #251](https://github.com/wjhuang88/talos-plugins/pull/251) reached main at
`701d7477e93d3007639acbe4df5d3c24dcafe294` with the reviewed tree.
[Attempt 1](https://github.com/wjhuang88/talos-plugins/actions/runs/53325685649)
at `c087e92ae565ea9f1b11a4af72abb63324d30f56` passed 22 jobs.
Only the duplicate governance job was skipped. The [Language delivery summary](https://github.com/wjhuang88/talos-plugins/actions/runs/53325685649/job/165149403012)
verified all three selected components. The [independent review](https://github.com/wjhuang88/talos-plugins/pull/251#issuecomment-8311778470)
covered Action origins, permissions, workflow routing and checks. The
[sole-maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/251#issuecomment-8311779164)
recorded the shared identity separately. Both merge parents matched.

The first main attempts passed all 21 selected jobs across
[Browser](https://github.com/wjhuang88/talos-plugins/actions/runs/53327469607) (1),
[Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/53327469608) (11)
and [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/53327469636) (9).
No test carried forward. The check covers the documented workflow layout.
Revisit the scanner before changing that syntax and review runtime
compatibility on the next Action update. This closes only P1–P3 under
#250. Keep Talos #1543 open, including its separate Desktop work.
The Talos claim landed at `1369df2e58e9bd79b90a4bdf8f20c68c0315222b`.
@wjhuang88 will verify this record on main and sync the result there.
