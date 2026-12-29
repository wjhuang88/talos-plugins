# 028 Regular Rust and Python releases and explicit discovery

Status: Accepted in [#206](https://github.com/wjhuang88/talos-plugins/pull/206) for
[plugin #205](https://github.com/wjhuang88/talos-plugins/issues/205)
under [I005](../iterations/I005-regular-languages.md).
See the [delivery record](../releases/languages-0.3.2.md) and
[discovery contract](../releases/index.md).

## Two direct releases

The [earlier decision](027-direct-language-releases.md#rust-and-python)
requires separate approval, new versions and fresh tags. The maintainer
approved the ordinary [0.3.2 packages](../tasks/language-extraction.md#portable-032-build-inputs)
from [b81af3db](https://github.com/wjhuang88/talos-plugins/commit/b81af3dbbcce7f91bb842a6152cbb1a33c065913)
after requalification. Use one regular immutable release with one
`<sha256>.talos-language-<id>-0.3.2-portable.tbnd` per ID. Keep the
[0.3.0 signed previews](../releases/language-0.3.0.md) available for
older clients and explicit recovery. Skip the synthetic upgrade versions.
Keep [#80](../tasks/github-releases.md#hold-on-2026-12-21) deferred.
No activation of production signing, key access, changes to permissions,
settings, installed grants or legacy preview publication.

1. Compare two clean, separate builds of each language with source CI and
   the approved archive and module hashes. Check licenses, notices,
   protocol, both package representations, failure cases and the installed
   host's ability to use each file and return to the previous version.
   Require independent source, API and security review before tag creation.
2. Retain [owner-only creation and immutable tag rules](017-publication-protection.md).
   Check the tag and release names are unused. Only the authorized owner
   creates the two protected tags `bundle-talos-language-rust-v0.3.2` and
   `bundle-talos-language-python-v0.3.2`, at the qualified source.
   Recheck their exact refs and commits. Stage one draft per tag and one
   verified attachment per draft. Keep the operator in exclusive control.
3. Apply [the direct publication controls](027-direct-language-releases.md#approval-and-transfer)
   with **existing protected tags**. Review the exact workflow, publisher,
   manifest, draft IDs, notes, assets and downloaded bytes independently.
   Run the temporary job only on protected main after its checks, owner
   dispatch, serialization and delegated `language-release` review.
   Limit writes to that job. Keep it independent of build outputs,
   signing material and administrator credentials.
4. The job must recheck both tags, source and publisher CI, main, the
   current draft and both asset listings before the write. A single
   request per ID can only publish that draft as a regular release with
   latest promotion disabled. No tag creation, target changes, uploads,
   overwrites or automatic retries. Check actual release and tag state.
   GitHub contents write is broader than the operation and the final
   read and write cannot be atomic.
5. Preserve evidence on any discrepancy. Inspect an uncertain operation
   before further work. Never reuse a failed tag or replace an attachment.
   Keep successful publications intact and review any remaining work
   separately. Verify the immutable status, anonymous downloads and GitHub
   release and file attestations before listing a package. Check both
   files again with the Kit and remove the temporary publisher after use.

For a regression stop recommending that version and restore the retained
preview in a compatible host after explicit review. Preserve other choices.
A repair requires a new version. GitHub attestations cover the tag and file.
They provide no independent Talos signature, signed expiry or withdrawal.
A release can disappear. Its notes are editable.

## Discovery only

A repository-wide latest release cannot identify the latest file for
each plugin. Provide `docs/releases/index.json` on main as a bounded
UTF-8 discovery document, with history pinned by commit. For each exact
package, target and channel select the highest reviewed numeric version
from verified releases. Keep stable and preview channels independent.
Use portable targets for languages and the five supported Computer
targets for native previews. Preserve the historical GNU download outside
the supported set. Exclude drafts, test artifacts and unpublished plugins.

Include the component, capability version, ABI, TBND and manifest versions,
protocol requirements, source, fixed tag and asset URL, sizes and SHA-256
digests. Validate against reviewed records and test conflicting rows,
stale output and incompatible inputs. Update via reviewed changes after
public verification. The file may lag GitHub or be unavailable.

The index enables explicit queries only. Clients must ignore invalid,
duplicate, unknown or incompatible results. A changing document cannot
authorize installation, alter pins, transfer trust, revoke a package or
trigger downloads. Keep [ADR-153](https://github.com/wjhuang88/talos/blob/a2033645cf417ab26c6a656a9039caa325619e59/docs/decisions/153-direct-releases.md)
and offline startup unchanged. Client integration requires a host decision.
