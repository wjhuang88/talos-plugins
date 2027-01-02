# CI-001 · Plugin workflow Action references

Status: In Progress / Claimed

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
| Claim State | Claimed |
| Responsible Actor | @wjhuang88 |
| Executing Agent | Codex / GPT-6 |
| Work Slice | CI-001 P1–P3 · plugin workflow Action references, enforcement and maintenance |
| Claimed At | 2027-01-03 |
| Source Issue | wjhuang88/talos#1543 |
| Governance Claim PR | #250 |
| Authorization Mode | Single-maintainer merge |
| Authorization Evidence | Sole maintainer authorized this scope after independent Agent review and passing exact-head checks. Only the shared account is available. |
| Implementation PR | Not started |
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
