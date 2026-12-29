# Rust and Python 0.3.2

Choose one portable TBND for a Talos host that explicitly supports its
version and digest. Each link downloads a separate regular GitHub Release
asset. Clients pinned to the [0.3.0 previews](language-0.3.0.md) can keep
using those files under their existing policy.
[Compatible Talos builds](#install-or-roll-back) support explicit
updates and rollback. Publishing the files does not change installed choices.

## Downloads

| Download | Release | Asset ID | TBND bytes | TBND SHA-256 |
|---|---:|---:|---:|---|
| [Rust](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-rust-v0.3.2/e92bb289b152ca83adb4cc36d50564aacb7f1a882fcd257b0252679dc6050d47.talos-language-rust-0.3.2-portable.tbnd) | [501188030](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-rust-v0.3.2) | 959726963 | 535,922 | `e92bb289b152ca83adb4cc36d50564aacb7f1a882fcd257b0252679dc6050d47` |
| [Python](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-python-v0.3.2/8c92eaaaf6636b1a3062709af1c82d11f43a0ae9bfa1be334837523bf7189933.talos-language-python-0.3.2-portable.tbnd) | [501188468](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-python-v0.3.2) | 959728681 | 430,942 | `8c92eaaaf6636b1a3062709af1c82d11f43a0ae9bfa1be334837523bf7189933` |

The [manifest at the reviewed commit](https://github.com/wjhuang88/talos-plugins/blob/10127a8a533fd6d86bf5ecf0a44cc06b5a159bc7/docs/releases/languages-0.3.2.json) has SHA-256
`6c92aabe5116efd63c4dbe264bdd3485b31f3045c384f6beed1e19a2ffaabc61`. The
[verification record](languages-0.3.2-verification.json) binds the
release and asset IDs to the observed download sizes, hashes and
verified GitHub release statements. See the
[version index](index.md) for the other languages and Computer targets.

Each TBND v1 file uses manifest schema 3 and carries one WebAssembly
component with the same ID as its bundle, `talos-language-rust` or
`talos-language-python`. The corresponding capability is `language.rust`
or `language.python` 1.0.0. Both use ABI 2, host protocol 1 and symbol
protocol 1. Each archive also contains the license and third-party notices.

| Language | Module bytes | Module SHA-256 |
|---|---:|---|
| Rust | 3,304,357 | `9fc56d315df56ca4a26eddce40ed24ad97cfc559ef656d70070c95ba26531fd5` |
| Python | 1,721,507 | `ecb167f943fb30997eff752d97341225f11021fab396c96bdcd51f9f1a1932ef` |

The ordinary archive differs from its 0.3.0 preview at just one byte
in the version field. The executable, license and notices are identical.
Use the complete TBND digest to distinguish the packages. This release
does not change highlighting, symbol queries or their limits.

## Install or roll back

Use a CLI containing [Talos #1579](https://github.com/wjhuang88/talos/pull/1579).
Save the original file before updating. Run only the command for the
language you want, then inspect the saved version with `talos bundle list`
and start a new session.

```sh
talos bundle add rust
talos bundle add python
```

Online installation pins 0.3.2. For offline installation or rollback,
pass the exact original 0.3.0 or 0.3.2 TBND for that language, for
example `talos bundle add rust --from-file /path/to/rust-0.3.0.tbnd`.
Restore or remove newer files before switching to a preview-only CLI.
Check the [host instructions](https://github.com/wjhuang88/talos/blob/a88da4972818a4c67691bcb24ad28022e0730475/docs/reference/LANGUAGE-DOWNLOAD.md#update-or-roll-back-rust-and-python)
for signed choices and old profiles. This host change was verified on
main. The plugin release does not ship a new Talos CLI.

## Download and verify

Run in a fresh directory with GitHub CLI and curl. Set `lang=python`
to check Python instead. These commands do not install a plugin.

```sh
set -eu
lang=rust
case "$lang" in
  rust) sha=e92bb289b152ca83adb4cc36d50564aacb7f1a882fcd257b0252679dc6050d47 ;;
  python) sha=8c92eaaaf6636b1a3062709af1c82d11f43a0ae9bfa1be334837523bf7189933 ;;
  *) exit 1 ;;
esac
repo=wjhuang88/talos-plugins
tag=bundle-talos-language-$lang-v0.3.2
file=$sha.talos-language-$lang-0.3.2-portable.tbnd
curl -q --proto '=https' --proto-redir '=https' --max-redirs 5 -fsSL \
  --max-filesize 1048576 --max-time 120 \
  "https://github.com/$repo/releases/download/$tag/$file" -o "$file"
printf '%s  %s\n' "$sha" "$file" | sha256sum --check -
gh release verify "$tag" -R "$repo"
gh release verify-asset "$tag" "$file" -R "$repo"
```

Use an independent approved digest for installation. For macOS,
`shasum -a 256 -c -` can replace `sha256sum --check -`. A compatible
[Test Kit](../language-ci.md#published-kit-record) can inspect a file
with `talos-plugin-testkit verify "$file"`.

## Publication and verification

Both direct tags point to [b81af3db](https://github.com/wjhuang88/talos-plugins/commit/b81af3dbbcce7f91bb842a6152cbb1a33c065913).
The [source run](https://github.com/wjhuang88/talos-plugins/actions/runs/52228346798)
and two clean Linux builds with Rust 1.99.0 and Ubuntu LLVM 21.1.8
agreed on all eight files. The
[qualification record](../tasks/regular-languages.md#qualification-before-publication)
covers the independent source reviews, notices, Test Kit rejection
cases and host recovery. The [host owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8156830437)
checked both real packages across five states including replacement
and rollback. The ten original files were restored byte for byte.
Near 256 KiB, highlighting can degrade and reference or import
queries may exhaust the host budget.

Under [decision 028](../decisions/028-regular-languages-and-discovery.md),
the maintainer approved these two archive digests, owner tag creation
and delegated environment review. Only the owner can create the tags.
The other ruleset prevents moves and deletion. The two read-back drafts
and [publisher PR](https://github.com/wjhuang88/talos-plugins/pull/207) passed independent technical,
security and API review. The [PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52343202739)
and all nine [main jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52455086430)
passed. The reviewed [workflow](https://github.com/wjhuang88/talos-plugins/blob/10127a8a533fd6d86bf5ecf0a44cc06b5a159bc7/.github/workflows/publish-i005.yml)
and [script](https://github.com/wjhuang88/talos-plugins/blob/10127a8a533fd6d86bf5ecf0a44cc06b5a159bc7/scripts/publish_i005.py) ran only on that
protected main commit. The operator rechecked both tags, complete
drafts, builds, settings and the single pending environment before
approving the [first and only run](https://github.com/wjhuang88/talos-plugins/actions/runs/52457024623/job/162276616609).

Each draft became a regular release with latest promotion disabled.
The operator verified both immutable releases, read back the public
files anonymously, checked the release and file attestations and
compared their subjects to the approved commits and complete archives.
The two pinned Linux x86_64 musl Kits, 0.12.0-preview.2 and
0.12.0-preview.5, passed all 16 checks on the public files and
controls. All 16 rejection cases passed. Both prior previews and
all other earlier releases retained the original IDs, files and tags.

## Host verification of public downloads

The [host receipt](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499)
covers [863887a2](https://github.com/wjhuang88/talos/commit/863887a25fa764ccb2e5eb11595481c5385616fd)
on Linux x86_64 GNU and musl. Both installed builds passed independent
online updates, offline restoration, older reader checks, TUI consent,
disabling and signed selection controls. Each upgrade run exercised
198 sessions across three CLI builds. The first GNU candidate download
of Swift failed for an unknown reason. The unchanged repeat and the
[merged builds](https://github.com/wjhuang88/talos/blob/a88da4972818a4c67691bcb24ad28022e0730475/docs/iterations/I432-rust-python-releases.md#verified-merge)
passed. The host retains the built-in Rust and Python grammars and the
separate signed preview route. It does not query the index at runtime.

## Trust and recovery

GitHub attests the tag and asset digest. The 0.3.0 signatures cover the
old previews alone. The direct channel offers no independent Talos
publisher signature, signed expiry, automatic withdrawal or automatic
updates. Notes remain editable and a whole release can disappear.

On a regression, stop recommending the affected version, notify the
host owner, remove the selection and rebuild the session. If supported,
explicitly restore the previously verified preview, leaving unrelated
selections intact. Follow the [original preview deadlines](language-0.3.0.md#deadlines-and-recovery)
for signed clients. A fix needs a new version, separate release and
fresh review. Keep both 0.3.2 tags and files unchanged.
