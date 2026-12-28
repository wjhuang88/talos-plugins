# I004 · Public portable language releases

**Complete under [#202](https://github.com/wjhuang88/talos-plugins/pull/202) · 2026-12-28 · wjhuang88 / Codex · [Plugin #197](../tasks/language-migration.md#direct-release-assignment)**

[I001](I001-browser-local.md), [I002](I002-browser-session.md) and
[I003](I003-language-guests.md#delivery) are complete. No other numbered
iteration is active. Retain the Computer assignment and L1 proposal.
The [new decision](../decisions/027-direct-language-releases.md) selects
L3 for the same 21 [canonical IDs](../tasks/language-migration.md#inventory-on-2026-12-27).

## Delivery

[PR #203](https://github.com/wjhuang88/talos-plugins/pull/203) merged
the reviewed manifest and temporary publisher at
[7535cd75](https://github.com/wjhuang88/talos-plugins/commit/7535cd755d30e9a9dadf748322750de5853f81f0).
The [approved run](https://github.com/wjhuang88/talos-plugins/actions/runs/52220047183)
published all 21 regular releases on 2026-12-28. See the
[handoff](../tasks/language-migration.md#direct-release-handoff) and
[public results](../releases/languages-0.1.0.md#publication-and-verification).
The temporary publisher is retired. Claim #202 is released with both
trackers open. I001 through I004 are complete.

## Acceptance

Each user can download one versioned, verified portable TBND without a
combined archive. Compare the clean, locked Clang 23.1.7 rebuild with the
[approved bytes](../tasks/language-migration.md#local-producer-receipt)
and the installed-host evidence. Verify the pinned Kit, notices, failures
and recovery. Require review before a protected deployment. Record each
immutable public release, actual source, anonymous download, attestation,
test receipt and exact URL in a permanent manifest. Retire the temporary
publisher. Preserve failed evidence without reusing a failed tag.

[Talos #616](https://github.com/wjhuang88/talos/issues/616) owns integration
and any future retirement. Retain the two existing previews, standalone
YAML exclusion, default behavior, signed tooling and root README. Keep
both issue trackers open.

## Qualification

The [rebuild and draft downloads](../releases/languages-0.1.0.md#qualified-inputs)
matched all 21 accepted archives. The [manifest](../releases/languages-0.1.0.json)
binds each entry to one release and asset ID. The [public checks](../releases/languages-0.1.0-verification.json)
record both the statement and download digests.
