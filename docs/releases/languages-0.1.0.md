# Portable language packages 0.1.0

**Staged for independent review.** The [manifest](languages-0.1.0.json)
identifies 21 separate drafts. A URL in the manifest is a planned location
until the public download and attestation checks pass. The
[maintainer decision](../decisions/027-direct-language-releases.md)
authorizes this batch under [I004](../iterations/I004-language-releases.md).

## Which package to use

Each language has its own portable TBND v1 with schema 3, one WASM
component, a license and third-party notices. The component and bundle
share the ID `talos-language-<id>` and version 0.1.0. The capability
`language.<id>` is 1.0.0 with language ABI 2, symbol protocol 1 and
host protocol 1. JavaScript includes JSX, TypeScript includes TSX and
the C# ID is `c-sharp`. YAML is an embedded dependency only.

For compatible hosts use explicit selection. [Talos #616](https://github.com/wjhuang88/talos/issues/616)
owns installation, permissions, built-in defaults and any later retirement.
The [installed host check](../tasks/language-migration.md#final-local-handoff)
used Linux x86_64 GNU with the Clang 23.1.7 packages. It did not test
automatic download of these IDs. All 104 source queries matched the
built-in controls in each selection order. Some return empty or incomplete
results. Of 26 syntax samples, 24 matched highlighting exactly. Embedded
CSS and JavaScript in HTML and fenced code in Markdown can have less
highlighting. See the [individual results](../tasks/language-migration.md#results-by-language).

## Qualified inputs

The release target is [e58c2226](https://github.com/wjhuang88/talos-plugins/commit/e58c22266f9bf43112a4d1ac2663632e52fcfb46).
Its [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/52202789503)
passed all nine jobs. A separate clean Linux x86_64 checkout ran the
[locked producer](../language-ci.md#reproduce-the-local-set) offline with
Rust 1.99.0, Clang and LLVM ar 23.1.7, Python 3.14.10 and Node.js 26.15.1.
The 21 TBNDs (9,977,615 bytes) and 63 development files matched the
[accepted handoff](../tasks/language-migration.md#local-producer-receipt)
at `85f3048c` byte for byte. The two rebuild inventories record the new
source revision. CI used Clang 21.1.8 and produced distinct module and
archive digests. Only the approved Clang 23.1.7 outputs entered the drafts.

| Record | SHA-256 |
|---|---|
| [Release manifest](languages-0.1.0.json) | `0aa7ddb097a1d8e47998eda5474ab5e0ba2119f9afcf1e61731de926a9b4b523` |
| Rebuilt `providers.json` | `5113496bbef09fcce843620d1aaf84ee1c53dd14530eda53cfaf03c3bf43c894` |
| Rebuilt `SHA256SUMS` (86 files) | `5a15ab291811ae388e35521c8df8f2ffb6af52d8139c4a73e402aa7499d9fb7a` |
| [Test Kit 0.12.0-preview.2](../../.github/testkit-release.json) | `005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f` |
| [Test Kit 0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5) | `9c04a347b934d34d632e78bbd0ddd0d2811846774d8d1176feec071d116a14d4` |

The [producer checks](../../scripts/test_local_languages.py) verified the
locked dependency tree for each guest, parser and query credits, license
texts and WASM responses. Both Linux x86_64 musl Kits passed 42 checks
of the development directories and TBNDs and rejected 105 invalid cases
each. The producer also rejected changed notices and licenses with updated
digests and kept the guests out of the signed preview path.

## Transfer and approval

The owner staged one draft and one attachment per language, checking
both GitHub asset listings and downloading the bytes by ID. The first
Go upload from standard input returned HTTP 400. Both listings confirmed
an empty draft and the tag was absent. Uploading the regular file to
that same empty draft succeeded. No asset was replaced. Each of the 21
downloads matched the approved file and passed the archive comparison
and both Kits.

The [temporary workflow](../../.github/workflows/publish-i004.yml)
runs by owner dispatch on protected main under the `language-release`
environment. The reviewer must check the actual main SHA, successful
main run, manifest digest, immutable release setting and exclusive
control of the drafts. The source SHA above stays fixed when the
publisher is merged. The [publisher](../../scripts/publish_i004.py)
checks both builds and all drafts before its first write. It rechecks
each draft, downloaded bytes, protected main and unused tag before
its single publication request. GitHub cannot make the reads and
publication atomic. On interruption, inspect the actual state and
preserve successful releases. Never replay a failed write or reuse a
failed tag.

## Trust and recovery

GitHub's attestation covers the repository, tag and attached file.
Release text is editable. This channel provides no independent Talos
signature, signed expiry, automatic withdrawal or automatic update.
A compromised source can supply another structurally valid guest.
Check the exact versioned URL, bytes and digest independently of the
release text. Never select a moving latest URL.

For a suspect file, stop using that version, remove its explicit
selection and rebuild the session. A failing selected guest does
not switch providers during a request. There is no previous release
for these 21 IDs. Keep other selections and user data. A correction
needs a new reviewed version and tag. Report problems in
[#197](https://github.com/wjhuang88/talos-plugins/issues/197).

The immutable [Rust and Python 0.3.0 previews](language-0.3.0.md) remain
available. [Regular releases for those IDs](../decisions/027-direct-language-releases.md#rust-and-python)
require separate approval, real new versions, fresh tags, review and
verification of each file, installation, replacement and rollback to
the retained preview. The signed channel has separate custody requirements.
