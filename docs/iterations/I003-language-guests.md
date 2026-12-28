# I003 · Independently selectable language guests

**Complete under [#199](https://github.com/wjhuang88/talos-plugins/pull/199) · 2026-12-27 to 2026-12-28 · wjhuang88 / Codex · [Plugin #197](../tasks/language-migration.md)**

## Delivery

[PR #200](https://github.com/wjhuang88/talos-plugins/pull/200) merged at
[`70617f02`](https://github.com/wjhuang88/talos-plugins/commit/70617f02483a9c5c81c725b5ff7ccb1d3eccae84).
The [producer verification](../tasks/language-migration.md#mainline-verification)
and [installed handoff](../tasks/language-migration.md#final-local-handoff)
cover all six batches. The [query results](../tasks/language-migration.md#results-by-language)
retain existing omissions and the embedded highlighting limits of
single-grammar guests. Keep #197 and Talos #616 open. Further distribution,
semantic changes and grammar retirement each require a separate decision.

## Original scope

Use the [local build commands](../language-ci.md#build-an-additional-local-language)
and [per-language evidence](../tasks/language-migration.md#local-producer-receipt).

The [implementation request](https://github.com/wjhuang88/talos-plugins/issues/197#issuecomment-8122377566)
selects the [six batches](../tasks/language-migration.md#inventory-on-2026-12-27).
Start with a runnable Go development directory and one ordinary portable
TBND. Send them to [Talos #616](https://github.com/wjhuang88/talos/issues/616)
for explicit local selection. Repeat independently for the other 20 IDs.

## Acceptance per language

1. Use the existing ABI 2 guest and queries without changing their semantics.
   Build with the selected grammar only from a clean locked workspace.
   Check the dependency inventory, parser license and included notices.
2. Exercise highlighting and the four existing source queries. Check the
   actual WASM, including the language identity and rejection of another ID.
   Record empty results or other limitations without inventing new semantics.
3. Match the development provider to its Cargo output and the single
   component in its [portable file](../decisions/004-language-packages.md).
   Check the schema 3 manifest, license, notices and exact payloads. Verify
   the directory and file with the [pinned Test Kit](../../.github/testkit-release.json).
   Include negative controls and automate producer checks in CI.
4. Record the clean commit, commands, versions, module and archive digests,
   reviews, checks and host consumption in the [receiving task](../tasks/language-migration.md).
   If a candidate fails, withhold it and keep existing providers available.

## Host boundary

Keep the original built-in Go control. In a separate explicit selection
check, verify dispatch and preserve unrelated languages. Under
[ADR-121](https://github.com/wjhuang88/talos/blob/58ac3a645e80180d1f5e333df35384108615247c/docs/decisions/121-explicit-language-routing.md#decision)
and [ADR-122](https://github.com/wjhuang88/talos/blob/58ac3a645e80180d1f5e333df35384108615247c/docs/decisions/122-cli-language-routing.md#decision),
a failed provider leaves plain text or an unavailable operation. Do not
retry that request through a different provider. Verify built-in restoration
after removing the choice and rebuilding the selection or starting a new
session. Talos owns these checks and any host changes.

Retain the Rust and Python defaults and their existing CI, signing and
release inputs. This iteration excludes semantic improvements, YAML, grammar
retirement, new download mappings, tags, publication and root README edits.
