# Talos Computer 0.1.0 for macOS

## Scope of approval

The maintainer approved one immutable GitHub **developer prerelease** containing
both Mac packages under [#10 and claim #157](../tasks/computer-extraction.md#macos-preview-support).
Use the [published release](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-macos)
under tag `bundle-talos-computer-v0.1.0-macos`. [Talos #1192](https://github.com/wjhuang88/talos/issues/1192)
retains permissions and host acceptance. The approval covers explicit local
selection only. Keep Windows, stable releases, automatic downloads and a
separate Talos signing repository out of scope. Leave both Linux releases intact.

**Apple Silicon is primary.** The maintainer accepted the [historical AX
results](../tasks/computer-extraction.md#apple-silicon-interactive-evidence-on-2026-12-25)
for this preview after the [clean reproduction](../tasks/computer-extraction.md#apple-silicon-package-reproduction)
and matching installed-host checks. On macOS 26.5.2 arm64 a local operator
observed two windows, one eligible field and a confirmed Unicode replacement.
Refusal, interruption and stale references left fields unchanged. The
observations span development hosts and test apps. The original local files
are unavailable. Both recorded SHA-256 values match the selected release.

The error after changes to Accessibility permission was ambiguous. The
precise missing-reply error is unknown. One recovery lacked visual confirmation.
A separate instrumented run counted one attempt, one flush and one AX setter,
with visual confirmation before recovery. A standalone driver observed logout.
Keep the full AX suite on a single unmodified installed host outstanding.

**Intel Mac — Secondary support. Interactive AX behavior unverified.** As
[decision 022](../decisions/022-computer-intel-mac.md) specifies, the native Intel
build and installed-host checks qualify this secondary preview. There is no
operator-led Intel result for grants, observation, replacement, lock, logout
or recovery.

## Qualified packages

[Source f41ec29d](https://github.com/wjhuang88/talos-plugins/commit/f41ec29d6de7c9bb6f7158a3c78d83034403bf5f)
passed [20 main checks](../tasks/computer-extraction.md#joint-mac-candidates-on-2026-12-25)
and the [complete native dispatch](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372).
Use the [versioned instructions](https://github.com/wjhuang88/talos-plugins/blob/f41ec29d6de7c9bb6f7158a3c78d83034403bf5f/computer/README.md#check-a-current-build-with-the-installed-host).
The locked Rust 1.99.0 configuration enables `macos-ax`. The [notices](../../package/COMPUTER-MACOS-NOTICES.txt)
cover the 16 normal dependencies per Mac target excluding procedural macros.
Each native job built the release helper twice, with identical executable and
TBND bytes. The installed debug CLI and Kit from [Talos e72782b2](https://github.com/wjhuang88/talos/commit/e72782b262e76fd45e823abd6fe7a50a035d50dc)
verified each package. Both jobs exercised refusal, session setup, teardown,
TUI selection, file withdrawal and restoration without desktop operations.
Each hosted record retains `device: false`.

| File | Bytes | SHA-256 |
|---|---:|---|
| [talos-computer-0.1.0-aarch64-apple-darwin.tbnd](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372/job/159894046627) | 351,900 | `0aa620a30384568128dc30fb3907cf0dd4087f6d5fd973e232da85ee8323cc99` |
| Apple Silicon helper | 945,648 | `11e157d414ef92eafe7147e645d3b4ccbdf2cd1d3e14f67894bd691d8197c798` |
| [talos-computer-0.1.0-x86_64-apple-darwin.tbnd](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372/job/159894047013) | 362,128 | `148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52` |
| Intel helper | 935,336 | `93fe4335d62cfc03d20c6379563e586b7b3f259ca57c2d22efdc92f81f415eb0` |
| SHA256SUMS | 225 | `be4de798cb53217b8b37b782fdff8f5af993ebcd892e8515bec948e71648cdb3` |
| provenance.json | 12,663 | `adc5b08fca1b79c924005ed2b7f30325d1a1f66731df2940331918fd6748e954` |

## Public verification on 2026-12-25

[Run 51728612658](https://github.com/wjhuang88/talos-plugins/actions/runs/51728612658/job/159912092514)
published immutable prerelease 496935672 at 05:01:26 UTC. The tag resolves to
`f41ec29d6de7c9bb6f7158a3c78d83034403bf5f`. The [single-use publisher](https://github.com/wjhuang88/talos-plugins/blob/ef5b3f055c2508cc10d67dfab6809d55491283f2/.github/workflows/publish-computer-macos.yml)
from [#175](https://github.com/wjhuang88/talos-plugins/pull/175) ran once on
protected main. After independent review and a fresh check of the repository's
immutability setting, it verified the three source runs, both original native
archives, the unused tag and the exact draft metadata, file IDs and downloads.
The workflow was retired after verification.

The [Apple Silicon TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-macos/talos-computer-0.1.0-aarch64-apple-darwin.tbnd),
[Intel TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-macos/talos-computer-0.1.0-x86_64-apple-darwin.tbnd),
[checksums](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-macos/SHA256SUMS) and
[provenance](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-macos/provenance.json)
downloaded anonymously and matched the reviewed files byte for byte.
`gh release verify` and all four `gh release verify-asset` calls verified
the same release ID, tag, source commit and four SHA-256 values.

The [pinned CLI](../../.github/computer-hosts.json) and [Kit](../../.github/testkit-release.json)
and the pair installed from Talos `e72782b2` repeated the offline checks on
Linux. All 16 original and restored inspections agreed with the prepublication
reports. Across both pairs, all 64 wrong-target, missing, truncated, appended
and modified inputs were rejected. These checks did not run the downloaded Mac helpers.
The [Talos v0.12.0-preview.5 verification](../tasks/computer-extraction.md#talos-v0120-preview5-on-2026-12-25)
also covers both public packages.

## Download and verify

Use a recent GitHub CLI and [Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5)
or a Talos source build with the [macOS lifetime fix](https://github.com/wjhuang88/talos/pull/1507).
Run `talos diagnostics computer` and set `target` in a fresh private directory to the exact
CLI target. For example, use `target=aarch64-apple-darwin` if diagnostics reports that
triple, or `target=x86_64-apple-darwin` for Intel.

```sh
set -eu
case "${target:-}" in
  aarch64-apple-darwin) expected=0aa620a30384568128dc30fb3907cf0dd4087f6d5fd973e232da85ee8323cc99 ;;
  x86_64-apple-darwin) expected=148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52 ;;
  *) echo "Set target to the Mac CLI target from diagnostics." >&2; exit 1 ;;
esac
file="talos-computer-0.1.0-$target.tbnd"
repo=wjhuang88/talos-plugins
tag=bundle-talos-computer-v0.1.0-macos
gh release download "$tag" -R "$repo" -p "$file" -p SHA256SUMS -p provenance.json
gh release verify "$tag" -R "$repo"
for asset in "$file" SHA256SUMS provenance.json
do
  gh release verify-asset "$tag" "$asset" -R "$repo"
done
printf '%s  %s\n' "$expected" "$file" | shasum -a 256 -c -
talos bundle inspect-native --target "$target" "$file"
```

Check the package and helper digests against the [qualified packages](#qualified-packages).
Expect `computer 1.0.0`, ABI 1 and `static-only publisher=unverified`. GitHub's
immutable release attestation covers the tag and files. The preview has no
separate Talos signing repository, Apple Developer ID signature or notarization.
Follow the [local selection steps](../../computer/README.md#use-the-macos-preview-in-chat)
to use the package.

## Publication and withdrawal

Use the [host instructions](https://github.com/wjhuang88/talos/blob/e72782b262e76fd45e823abd6fe7a50a035d50dc/docs/reference/COMPUTER.md)
and select a verified file matching `talos diagnostics computer`. The helper
can replace the entire value of a text control. If an effect is uncertain,
never retry the write. Inspect the application and confirm exit of the old
helper before manual reconciliation. To withdraw, stop sessions, resolve
any uncertain writes independently, stop selecting the package and remove
the local copy. There is no previous macOS release. Keep the immutable
record and use a separate release for any correction.
