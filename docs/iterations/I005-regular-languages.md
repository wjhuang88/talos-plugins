# I005 · Regular Rust and Python downloads and a plugin version index

**Complete under [#206](https://github.com/wjhuang88/talos-plugins/pull/206) · 2026-12-29 · wjhuang88 / Codex · [#205](../tasks/regular-languages.md#public-handoff)**

At `b81af3db`, I001 through I004 are complete. No other numbered
iteration is in progress, planned, in review or blocked. Retain the
separate Computer assignment, L1 proposal and the holds on #80 and #81.

## Delivery

The [protected publication](https://github.com/wjhuang88/talos-plugins/actions/runs/52457024623)
delivered [two regular 0.3.2 releases](../releases/languages-0.3.2.md).
The [host receipt](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499) covers installation and
independent rollback. The [public index](../releases/index.md) and
publisher removal landed at [3ac277f0](https://github.com/wjhuang88/talos-plugins/commit/3ac277f0e9a261804931b6d072ad639eb1207478).
The [handoff](../tasks/regular-languages.md#public-handoff) records
the main checks and all 30 downloads. I001 through I005 are complete.

## Acceptance

- Qualify and publish the two [approved inputs](../tasks/language-extraction.md#portable-032-build-inputs)
  as independent 0.3.2 GitHub downloads. Verify their immutable release
  and file identities, host replacement and restoration. Keep all old
  releases and remove temporary publication code.
- Make the latest verified packages queryable by ID, target and channel
  in one public JSON file. Demonstrate explicit lookup and deterministic
  validation from a clean checkout. Retain historical manifests.

[Decision 028](../decisions/028-regular-languages-and-discovery.md)
defines approval, verification and recovery. Record the two outcomes
independently. The host owner handles installation and compatibility.
