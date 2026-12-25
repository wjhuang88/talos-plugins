# Talos Computer 0.1.0 for macOS

## Scope of approval

The maintainer approved one immutable GitHub **developer prerelease** containing
both Mac packages under [#10 and claim #157](../tasks/computer-extraction.md#macos-preview-support).
Use tag `bundle-talos-computer-v0.1.0-macos`. [Talos #1192](https://github.com/wjhuang88/talos/issues/1192)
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

## Publication and withdrawal

The [restricted job](../../.github/workflows/publish-computer-macos.yml) can
publish only draft 496935672. The maintainer verified that GitHub release
immutability is enabled. Require the exact protected main commit, accepted
source jobs, unchanged draft notes, four matching file IDs and complete
downloads, original native archives and an unused tag. Verify the immutable
release and every public file after publication. Retire this job after use.

Use the [host instructions](https://github.com/wjhuang88/talos/blob/e72782b262e76fd45e823abd6fe7a50a035d50dc/docs/reference/COMPUTER.md)
and select a verified file matching `talos diagnostics computer`. The helper
can replace the entire value of a text control. If an effect is uncertain,
never retry the write. Inspect the application and confirm exit of the old
helper before manual reconciliation. To withdraw, stop sessions, resolve
any uncertain writes independently, stop selecting the package and remove
the local copy. There is no previous macOS release. Keep the immutable
record and use a separate release for any correction.
