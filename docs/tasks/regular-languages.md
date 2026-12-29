# Rust and Python releases and plugin discovery

Status: Complete

Completion Commit: 3ac277f0e9a261804931b6d072ad639eb1207478

[Plugin #205](https://github.com/wjhuang88/talos-plugins/issues/205) ·
[Host #616](https://github.com/wjhuang88/talos/issues/616) ·
[Claim #206](https://github.com/wjhuang88/talos-plugins/pull/206) ·
wjhuang88 / Codex

## Public handoff

[PR #208](https://github.com/wjhuang88/talos-plugins/pull/208) merged at
[3ac277f0](https://github.com/wjhuang88/talos-plugins/commit/3ac277f0e9a261804931b6d072ad639eb1207478) after
independent security and API review. Its [PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52494173363)
passed all 22 selected jobs. The language workflow skipped duplicate
governance. All nine [main jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52496480916)
passed. The merge tree matches the reviewed commit. Both builds
reproduced the eight Rust and Python inputs and the module and TBND
digests for the other 21 languages from the [source run](https://github.com/wjhuang88/talos-plugins/actions/runs/52228346798).
The protected publisher ran once. Main no longer contains that workflow
or its scripts. The original signed preview workflow is unchanged.

The [live index](https://raw.githubusercontent.com/wjhuang88/talos-plugins/main/docs/releases/index.json) and
[fixed snapshot](https://raw.githubusercontent.com/wjhuang88/talos-plugins/3ac277f0e9a261804931b6d072ad639eb1207478/docs/releases/index.json)
returned the same 42,859 bytes as the [offline check](#version-discovery).
The [lookup example](../releases/index.md) returned 0.3.2 for Rust and
Python. The operator downloaded all 30 listed TBNDs anonymously and
checked each tag, release and asset ID, size and digest against GitHub
and the verified statements. Each component, license and notice matched
its archive manifest. The Computer checks were static. The nine index
tests also passed in a clean checkout with Git line ending conversion
enabled.

Use the [versioned downloads](../releases/languages-0.3.2.md#downloads)
and [host recovery instructions](https://github.com/wjhuang88/talos/blob/a88da4972818a4c67691bcb24ad28022e0730475/docs/reference/LANGUAGE-DOWNLOAD.md#update-or-roll-back-rust-and-python)
with a compatible build. The [host team](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499)
verified online installation of 0.3.2 and offline recovery of each
language to 0.3.0 or 0.3.2 on Linux x86_64 GNU and musl. The original
signatures apply only to the previews. The JSON file supports explicit
discovery. It does not change installation, trust or saved versions.
Future guest changes require a new assignment. Keep plugin
[#197](https://github.com/wjhuang88/talos-plugins/issues/197) and
[Talos #616](https://github.com/wjhuang88/talos/issues/616) open.

## Assignment

[I005](../iterations/I005-regular-languages.md) covers two direct releases
and a machine-readable record of current packages. Follow
[decision 028](../decisions/028-regular-languages-and-discovery.md).
The maintainer approved the exact two ordinary files in the
[0.3.2 build record](language-extraction.md#portable-032-build-inputs),
their protected tags, environment review after qualification, public
delivery and a discovery index. Preserve the 0.3.0 previews, their signed
history and all existing releases. Leave the original #4 closed, other
language delivery under #197 and host decisions under #616.

Use [b81af3db](https://github.com/wjhuang88/talos-plugins/commit/b81af3dbbcce7f91bb842a6152cbb1a33c065913)
and its [nine successful main jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52228346798).
Compare each locked build to the original Kit, module, archive, license
and notices. Obtain independent technical, API, security and notice
review, check installed-host replacement and rollback and retain the
host receipt. Publish one regular immutable release per language and
verify the public bytes and attestations. Record each URL, length, ID,
digest, source and run before retiring the temporary publisher.

## Discovery boundary

The host owner and producer agreed to a schema version and unique
(package ID, target, channel) rows with numeric release versions,
component and protocol information, exact source, tag and file pins.
Provide a public raw JSON endpoint and a commit-specific copy for review.
Test the generated file and invalid inputs offline. Verify it against
public releases after publication. Discovery is informational. The
[host contract](https://github.com/wjhuang88/talos/blob/a2033645cf417ab26c6a656a9039caa325619e59/docs/decisions/153-direct-releases.md)
retains fixed installation inputs. The host team handles installer
changes and any later client for this index.

## Qualification before publication

[Claim #206](https://github.com/wjhuang88/talos-plugins/pull/206)
merged at [8b73bf65](https://github.com/wjhuang88/talos-plugins/commit/8b73bf658edb6975a76094af8fddc18db2093a72).
Its [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/52336258829)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/52339590129)
checks passed. Keep the package source at
[b81af3db](https://github.com/wjhuang88/talos-plugins/commit/b81af3dbbcce7f91bb842a6152cbb1a33c065913).

On Linux x86_64, two independent clean checkouts used Rust 1.99.0,
the checked-in lockfile and Ubuntu Clang and LLVM ar 21.1.8-6ubuntu1.
Each build had a fresh target directory per guest. With the two
`*_wasm32_unknown_unknown` variables pointing to those tools, repeat
the [guest build](../../scripts/build-language-guests.sh) as follows.

```sh
export CC_wasm32_unknown_unknown=/usr/bin/clang-21
export AR_wasm32_unknown_unknown=/usr/bin/llvm-ar-21
work=$(mktemp -d)
for lang in rust python
do
  CARGO_TARGET_DIR="$work/target-$lang" \
    bash scripts/build-language-guests.sh "$work/$lang" --language "$lang"
done
```

Both archives and all six development files matched the source CI
and the installed-host inputs. The independent security and license
reviewers reproduced the files again. A trial with system Clang 23.1.7
gave different Rust bytes and was excluded. The API reviewer confirmed
that only the version byte at offset 87 in Rust and 89 in Python changed
from the published 0.3.0 files. The WebAssembly modules, license,
third-party notices and compressed data are byte-identical. The
notice review covered 20 runtime dependencies per guest, 21 distinct
dependencies, parser licenses and Unicode terms.

The pinned Linux x86_64 musl Test Kits 0.12.0-preview.2 and
0.12.0-preview.5 checked both TBNDs, restored files, development
directories and original previews. All 16 checks passed. All 16
truncated, extended or modified license and notice cases failed
as expected. The producer also rejected the changed entries with
recomputed digests. Independent security and API checks added
module changes and header damage. The locked workspace tests,
formatting, Clippy and archive regressions passed.

[Talos 1ba64517](https://github.com/wjhuang88/talos/issues/616#issuecomment-8156830437)
installed the two candidates one at a time, checked the five combinations
through rollback and recovered all ten initial files byte for byte.
The GNU and musl CLI checks matched the preview controls with explicit
development directories in either order. Compare print, pipe, inline and
RPC separately. RPC retains its `./` prefix. Near 256 KiB, highlighting
can degrade and import and reference queries can exhaust the host budget.
The existing public installer still pinned 0.3.0 at this check. The host
owner manages any later changes to the installer.

## Reviewed transfer

Retain the exact [release manifest](../releases/languages-0.3.2.json)
with SHA-256
`6c92aabe5116efd63c4dbe264bdd3485b31f3045c384f6beed1e19a2ffaabc61`.
The owner created both protected tags on the approved commit after
checking GitHub rules, the environment, exclusive names and source CI.
Each draft carries one ordinary TBND. The operator verified the release,
both attachment listings and exact downloaded bytes. Both Kits passed
the same checks on the retrieved files.

## Public verification

The [publisher](https://github.com/wjhuang88/talos-plugins/pull/207)
merged at [10127a8a](https://github.com/wjhuang88/talos-plugins/commit/10127a8a533fd6d86bf5ecf0a44cc06b5a159bc7).
Its [main checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52455086430)
passed before the [protected publication](https://github.com/wjhuang88/talos-plugins/actions/runs/52457024623).
The [download and verification record](../releases/languages-0.3.2.md)
and [machine-readable receipt](../releases/languages-0.3.2-verification.json)
identify both regular releases, their original attachments, public
downloads and GitHub proofs. The temporary workflow, publisher and
simulations are retired with the record. The signed preview workflow
is unchanged. [Talos #616](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499)
confirmed the [installed host and recovery checks](../releases/languages-0.3.2.md#host-verification-of-public-downloads)
on the two Linux builds of its main merge. The host uses fixed pins.
It keeps the index outside the installation path.

## Version discovery

The [index](../releases/index.json) has SHA-256
`36f48caa25d43219060018d0234f2a40366b7cf3bb925bb3568b5c6b872dd2b9` in the initial delivery.
The [schema and update instructions](../releases/index.md) cover
23 stable and seven preview entries. The producer verified all 27 earlier
release statements, downloaded all 45 earlier assets anonymously and
checked each file proof. Both Linux musl Kits checked all 29 previous
TBNDs and each rejected 30 mismatched native targets. Computer checks
were static. The GNU preview remains accessible outside the active set.

The index was generated only after both new archives passed verification.
The producer compared each row against GitHub IDs, the tag object,
the resolved source, the verified release payload, the archive digest,
the internal component and the two bundled assets. Check a fresh checkout
with `python3 -B scripts/release_index.py` and
`python3 -B scripts/test_release_index.py`. Keep [#197](language-migration.md)
and Talos #616 open. Client discovery requires a separate host decision.
