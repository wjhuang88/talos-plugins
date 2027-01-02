# Language producer and consumer handoff

[Direct host delivery](tasks/language-extraction.md#current-language-handoff) uses only the requested GitHub Release TBND. [Talos consumer CI](https://github.com/wjhuang88/talos/blob/56b45f39cbb36f14336d3860eb6c740c4685838a/scripts/validate_language_plugins.sh) no longer builds guests. This repository builds and tests them. To reproduce ordinary package checks without a host checkout, follow [Build and check one language](../README.md#build-and-check-one-language) and omit the optional signing steps. The published CLI, signing checks and release preparation below cover separate workflows.

For the two [public 0.3.0 developer previews](releases/language-0.3.0.md), use the [release download check](releases/README.md#check-a-downloaded-github-snapshot). Each preview has five files and one eligible version. The [opt-in check](#check-the-public-030-previews) uses these public downloads. Regular CI builds 0.3.2 with disposable roots and a synthetic 0.3.3 upgrade. The [regular 0.3.2 downloads](releases/languages-0.3.2.md) match the independently built ordinary archives. Their WASM bytes match the corresponding 0.3.0 modules. Exclude both synthetic versions (0.3.1 and 0.3.3) and all CI metadata.

The [21 additional language releases](releases/languages-0.1.0.md#packages)
use direct versioned URLs. See the [published source and compiler versions](releases/languages-0.1.0.md#qualified-inputs)
for byte comparisons. For the anonymous downloads, use the
[release and asset check](releases/languages-0.1.0.md#download-and-verify-one-package).

CI checks the [discovery index](releases/index.md#maintain-the-index)
from versioned verification records. The check runs offline and never
selects a new package or changes a build input.

## Build an additional local language

The [I003 inventory and receipts](tasks/language-migration.md#local-producer-receipt)
cover 21 additional canonical IDs. Use a clean checkout of the recorded
producer commit. Each package contains one ABI 2 provider. No additional
language is selected when you omit `--language`. The default build still
produces Rust and Python.

With Rust 1.99.0, the WASM target, Clang, LLVM ar and Python 3.14 available,
run these commands from the checkout root on Linux. Use the published
Linux x86_64 musl Test Kit binary at `$KIT`. The wrapper checks a private
copy against the version and digest in the [reviewed record](../.github/testkit-release.json).

```sh
rustup target add wasm32-unknown-unknown
export CC_wasm32_unknown_unknown="$(command -v clang)"
export AR_wasm32_unknown_unknown="$(command -v llvm-ar)"
scripts/build-language-guests.sh target/local-go --language go
python3 -B scripts/check_language_set.py target/local-go --language go
scripts/verify-language-bundles.sh "$KIT" 0.12.0-preview.2 \
  005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f \
  target/local-go --language go
```

The development directory is `target/local-go/go/`. Its
`manifest.toml` binds the digest of `provider.wasm`. Use the separate
`talos-plugin.toml` only in a trusted local development checkout.
The ordinary file is `target/local-go/talos-language-go-0.1.0-portable.tbnd`.
Choose a fresh destination and the same canonical ID for all three commands.
For C# use `c-sharp`. JSX and TSX use `javascript` and `typescript`.
An installation or a successful Kit check grants no activation or access.

### Reproduce the local set

For all 21 guests use the following [producer check](../scripts/test_local_languages.py)
with Node.js available on the build machine. It verifies the release tag,
downloads the pinned Kit and builds every language separately. With a
verified local copy of the Kit and a populated Cargo cache, the second
command reproduces those checks offline in another new directory.

```sh
python3 -B scripts/verify_published_kit.py --local-guests target/local-guests
CARGO_NET_OFFLINE=true python3 -B scripts/test_local_languages.py "$KIT" target/second
(cd target/local-guests && sha256sum -c SHA256SUMS)
diff -r target/local-guests target/second
```

Use one compiler and toolchain for the byte comparison. The runner takes
the source from Git, checks each isolated dependency tree and the
[license inventory](../package/language-notices/inventory.tsv), compares
the Cargo module with the directory and TBND, and matches both Kit
reports. The [WASM tests](../scripts/check_language_wasm.mjs) run only
the trusted local build outputs against [literal fixtures](../scripts/language_fixtures.json).
Node.js and Python are producer tools. Neither runs inside a guest.

On success, retain `source.txt`, `providers.json` and `SHA256SUMS`.
Give the recipient the source revision and the hashes of the two lists
through a trusted channel. The JSON maps canonical IDs to both digests,
sizes and relative paths. The checksums also cover the development
manifests. Use a new directory after a change or failed check.

In [Language bundles](../.github/workflows/language.yml) this step runs
in the Linux build job and records the result in its summary. The local
set stays outside `target/bundles`, `target/signed`, the upload list and the
signed preview commands. The [independent author rules](decisions/005-independent-author-archives.md)
continue to apply. A matching local ID implies no publisher reservation.

## Reviewing external Actions

Use the [reviewed commits](../scripts/action_pins.py) in every workflow,
including manual jobs. Governance checks direct `uses` in both `.yml` and
`.yaml` files offline. Keep the existing indentation and one plain line per
step with `owner/repo@<40 lowercase hex digits> # vX.Y.Z`. Only jobs may
call a local file under `./.github/workflows/` with `workflow_call`.
The check enforces this repository's syntax. It reserves quoted, escaped,
explicit and flow forms of the key. Run actionlint as well when editing
workflows. Review composite dependencies separately. No exceptions are registered.

1. Follow [GitHub's guidance](https://docs.github.com/en/actions/reference/security/secure-use).
   Verify the original repository and release, starting with write jobs.
   For example, inspect `gh api repos/actions/checkout/git/ref/tags/v7.0.1`.
   Follow any tag object through `git/tags/{sha}` to a commit. Match the
   release, full SHA and verification at `repos/actions/checkout/commits/{sha}`.
   Inspect the diff, `action.yml`, nested calls, runtime, credentials, permissions
   and artifact compatibility at that revision. Stop on missing evidence.
2. Update the list and every intended caller together. Remove unused entries.
   Preserve the [protected publisher](../.github/workflows/publish-language.yml)
   and its [separate assertion](../scripts/test_language_draft.py).
   Run `python3 -B scripts/governance.py --base origin/main`,
   `python3 -B scripts/test_governance.py`, `python3 -B scripts/test_plugin_ci.py`
   and `actionlint -shellcheck= -pyflakes=`. Review the selected components
   and their verification outputs in **Language delivery** on the exact PR head.
3. For a regression, restore the previous verified full commit, version comment,
   list and affected assertions in one reviewed PR. Repeat the checks above.
   Keep the default release controls and require independent supply-chain review.

## Receiving checks

The workspace tests exercise the [author command](../README.md#package-your-own-language) with the compiled plain-text example, separate directories and rejected inputs. The archive regression step also packages the two actual WASM builds under example IDs with distinct attribution files. The independent Python decoder checks their manifest, frame, lengths, digests and contents using the supplied inputs. These temporary unsigned files stay outside the official upload directories. The [signing tests](../package/tests/author_sign.rs) run within `cargo test --locked --workspace`. They use disposable external signers for the [independent workflow](author-signing.md). They check body and envelope bytes, detached signatures, rotation, renewal, withdrawal, restoration and rejected input. Keep author state, detached signatures and exports outside both official upload paths. Follow the [published Kit and CLI qualification](tasks/independent-authors.md#published-kit-acceptance-on-2026-12-18) when the author tools or consumer change. Copy and hash the packager immediately after `cargo build --locked -p talos-plugin-package`. A workspace test build can replace the executable at the same path. Record the digest of the file you actually run.

On a PR, inspect **Language delivery** in [Plugin pull requests](../.github/workflows/pull-request.yml) at the candidate commit. One governance job runs the register checks, the missing-source regression and the [routing tests](../scripts/test_plugin_ci.py). A failed prerequisite blocks all three builds. Updated commits cancel earlier checks for that PR.

The [target branch policy](../scripts/plugin_ci_scope.py) compares the PR head with its merge base. Regular additions and edits under `computer/`, `browser/` and `languages/` select their respective workflows. Examples select Language. Combine selections across files. Markdown under `docs/`, `README.md` and `AGENTS.md` adds no build. Shared package inputs, including Browser notices and language bundle versions, select all three workflows. Unknown files, deletions, renames, invalid input and an unavailable policy or diff also select all three.

The gate requires governance, all three decisions, successful selected workflows and their verification outputs. Computer must report all five installations. Only an unselected workflow may be skipped. Main pushes and manual **Language bundles** runs keep both producers and all installed consumers. The [draft check](../scripts/check_language_draft.py) still requires the same nine successful jobs from one main push attempt. A PR result cannot qualify a draft.

The build compares each packaged provider with its Cargo output and rejects duplicate Rust and Python payloads before artifact upload. Python 3.14 independently decodes the single Zstandard frame. The archive checks compare every payload and digest with the development directories and license files, reproduce the TBND file and reject modified or missing entries. They also compare the locked WASM dependency set with the notice inventory. Manual and pinned checks require a released Test Kit supporting directories and TBND v1 files with schema 3 manifests. The job passes `target/signed` to the [Kit wrapper](../scripts/verify-language-bundles.sh). After checking the complete inventory, the wrapper runs `verify` on the example, two development directories, two development files and the four hash-prefixed original and upgrade files. A missing file, failed Kit check or mismatched Kit pin stops the job before upload. Talos verifies the metadata signatures separately. Record the run and check repository settings separately for publication decisions.

The `language-development-bundles` artifact contains the directories and unsigned individual files for author checks. For an older signed client installation, download only the corresponding signed artifact below. Keep the hash-prefixed TBND intact. Publisher signing, regional replication and rollback remain [release work](releases/distribution-options.md).

## Offline release rehearsal

The [staging command](../README.md#rehearse-github-release-assets) uses both development directories, both signed repositories and the complete 40-line file record from a single attempt. Use clean private input and output paths without links or concurrent writers. In a CI download, point the source at the parent of `bundles/` and `signed/` and supply the separately recorded file list. The output parent must exist. The tag directory must be absent.

The command checks all 20 inputs and their metadata relationships, then copies only the selected repository into a private temporary directory. It checks lengths, digests and basenames before renaming that directory into place. On failure leave the input unchanged and retry in a new directory after correcting the source. The check assumes a trusted build record. Use Talos with an independent pin to verify actual signatures.

Run `python3 -B scripts/test_github_release.py -v` from a checkout with both signed candidates and `target/language-files.txt`. The read-only CI job uses this test before uploading the three existing artifacts. It restores each flat directory into a new repository, puts the four JSON files under `metadata/` and the two hash-prefixed packages under `targets/`, and compares all six files byte for byte with their originals. The flat directories are never uploaded. The tests also cover mixed keys, changed files, bad tags, linked paths, interrupted writes and existing destinations.

For host acceptance use the [signed repository procedure](#signed-test-repository) with the reconstructed files. Use a fresh store for each language, reject a wrong root, verify and approve the original and synthetic upgrade separately, then approve rollback and check the selected digest. Record the actual host, candidate Kit, inputs and result in [#80](tasks/github-releases.md).

## Published Kit record

The Linux job reads [.github/testkit-release.json](../.github/testkit-release.json) on a main push or a PR that builds the guests. The [first pin](tasks/language-extraction.md#published-kit-record) uses [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2). Keep the original record in place. The historical `null` value skips published checks and qualifies only the producer. A missing, unreadable or malformed file fails the job.

1. Review the release on the [Talos releases page](https://github.com/wjhuang88/talos/releases). Verify the Linux x86_64 musl executable digest independently. Check the annotated tag commit, version, record digest and compatibility fields against the host handoff.
2. Use the manual **Language bundles** run to qualify the chosen version before changing the pin. Manual inputs select that run's release only.
3. Copy the original `talos-plugin-testkit-x86_64-unknown-linux-musl.json` into `.github/testkit-release.json` without editing its contents. Review the change in a PR. The [verification script](../scripts/verify_published_kit.py) compares the downloaded record byte for byte before fetching the executable. All nine probes must pass before upload.
4. Record the consuming run and digests in the [language task](tasks/language-extraction.md#published-kit-record). Repeat the same process for upgrades. If the pinned files fail verification, stop delivery and restore the last qualified record through review. Keep a first release in review until it passes.

To repeat the pinned check on Linux after [generating the signed inputs](../README.md#generate-a-signed-test-repository), run `python3 -B scripts/verify_published_kit.py` from the checkout root. The command uses Git and curl with HTTPS. A configured pin requires the release to be reachable.

For a manual run, obtain the version and Linux x86_64 musl executable SHA-256 from a trusted Talos release. Leave off the leading `v`. Use the executable digest for the pin. Keep the Actions ZIP digest and the JSON digest separate.

Both modes use `git ls-remote` to read the commit behind the annotated `v$KIT_VERSION` tag from the public Talos repository. A missing, lightweight or ambiguous tag, or a failed lookup, stops the job. The job compares `source_commit` in the release JSON with the tag commit before downloading the executable.

For an offline check, set `KIT_COMMIT` to the full 40-character commit ID from your reviewed release record. Keep both original file names in the same directory and run

```sh
python3 scripts/check_testkit_release.py "$KIT_DIR" "$KIT_VERSION" "$KIT_SHA256" "$KIT_COMMIT"
```

The [consumer check](../scripts/check_testkit_release.py) requires the Linux file name and target, matching version, byte count, pinned digest and the exact [ADR-136 qualification fields](https://github.com/wjhuang88/talos/blob/332d34a3ce3eff4d8534cf11f513f0619a44fca9/docs/decisions/136-native-tbnd-inspection.md#commands-and-compatibility). Require `bundle_schemas` equal to `{"directory": 1, "tbnd": 1, "manifest": 3, "native_manifest": 4}`, `language_abi` equal to `[1, 2]` and `commands` equal to `["validate", "test", "verify", "inspect-native"]`. A missing, inconsistent or oversized record (over 64 KiB) stops the job before execution.

### Check a protocol candidate offline

For a [Talos helper protocol candidate](https://github.com/wjhuang88/talos/blob/00742f595458be0ed0fd87757fef2653c309b893/docs/decisions/146-helper-protocol.md), obtain the Linux x86_64 musl pair from the reviewed Actions build. Use its exact source commit, version and independently checked executable SHA-256, even if its version string matches the preview. Run

```sh
python3 scripts/check_testkit_release.py --protocol-candidate "$KIT_DIR" "$KIT_VERSION" "$KIT_SHA256" "$KIT_COMMIT"
```

This offline mode requires exactly `["validate", "test", "verify", "inspect-native", "check-protocol"]` in that order. It checks the original file pair and reports the raw record digest without running the binary. Keep the candidate separate from the published pin. Both published download paths require the four-command record. For a future upgrade, review the new release and its consumer together before changing the pin.

### Published language checks

Keep using the three language commands for portable files. The fourth command describes offline inspection of native files by the same binary. It cannot qualify a device or authorize execution. An older candidate that lacks either new field fails the release check. Review future contract changes before replacing a pin.

The wrapper rechecks a private copy and its reported version. After all nine probes succeed, the job summary records the binary pin, raw JSON SHA-256 and the matching source commit. Compare the summary with the reviewed release record before accepting the handoff. The JSON alone cannot authenticate the source or establish the expected executable digest.

## Single-language checks

Use the [one-language commands](../README.md#build-and-check-one-language) to work on Rust or Python independently. The Kit checks the plain-text example, the selected development directory and its TBND. Supplying the parent of the selected signed repository adds its original and synthetic upgrade, for five inputs in total. Missing selected files or a failed probe stop verification. Files belonging to an unselected language are outside this check.

CI still requires both languages. It passes the same target compiler and archiver to the [archive tests](../scripts/test_language_archive.py) as to the original build. Each isolated build must produce just one directory and one TBND, and its archive must match the corresponding original byte for byte. A recording stand-in checks which inputs the wrapper sends to the Kit and how it handles failures. Both manual and pinned checks run the published Kit. Keep all nine inputs in those checks and the full twenty-file inventory for upload.

## Compare rebuilt files

For an independent Linux rebuild, start each toolchain pair in a clean checkout with an empty target directory. Match the recorded source, lockfile, Rust toolchain and target. Set `CC_wasm32_unknown_unknown` and `AR_wasm32_unknown_unknown` to the absolute paths of the chosen Clang and archiver. Export both for the [guest build](../README.md#build-the-language-guests) and the [disposable signing step](../README.md#generate-a-signed-test-repository). Run `python3 scripts/record_language_files.py` once after both languages are ready.

Compare the eight development files by relative path. Match the four targets by language, version and platform after verifying each filename's digest prefix against its own bytes. Compare lengths and SHA-256 before checking byte equality. Inspect the [compiler comparison](tasks/language-extraction.md#reproducing-the-ci-files-on-2026-12-15) if the same version yields different bytes. Check each run's signed metadata against its own independently verified roots. Replicate the complete signed repository from one approved build at every site.

## Candidate build record

Check the **Language candidate build** and **Checked language candidate files** sections in the build summary or the corresponding step logs. Match the exact commit, run and attempt before comparing files. The job checks the tracked checkout and reports the Cargo.lock SHA-256, Rust, Cargo, Clang and target archiver versions. For the two locked release builds in [the guest script](../scripts/build-language-guests.sh), Ubuntu uses Clang and its resolved `llvm-ar`, falling back to the system `ar` if unavailable. Keep the build script, release profile and compiler versions with the source revision when investigating different bytes.

[The upload check](../scripts/record_language_files.py) verifies the full inventory and reports the SHA-256 and byte length of each file. The development download has eight files under `target/bundles`. Each separate signed download has six under `target/signed/<id>`. The Actions wrapper has its own digest.

For each disposable candidate, the [producer check](../scripts/check_language_set.py) matches all four signing key IDs to the root's role assignments. It compares the version, length and SHA-256 in the snapshot and timestamp with the actual targets and snapshot files, respectively. If metadata from another build or language was mixed in, recover the complete set from one attempt or regenerate it. These checks apply to the initial test repositories produced by `sign-candidate`. Talos verifies signatures, freshness and publisher trust separately.

### Check a download offline

In a checkout of the reviewed build revision, use Python 3.14. Save just the 40 lines under **Checked language candidate files** as `record.txt` outside the download. Copy both lines per file, without headings, timestamps or fences. Get the record from the build independently of the downloaded files. Check the [signing fingerprints](#signed-test-repository) for the same attempt.

For Rust alone, unpack only the `talos-language-rust` Actions artifact into an empty private directory named `rust-download`. It should contain `metadata/` and `targets/`. Keep the directory unchanged during verification.

```sh
python3 -B scripts/verify_language_downloads.py record.txt rust-download --language rust
```

Use `--language python` with the Python download for the same six-file check. Both commands validate the structure of the full record and read only the selected download. Neither needs a guest build, the development files or the other language's download.

To check all twenty files, unpack the development artifact under `downloads/bundles/` and the two signed artifacts under `downloads/signed/talos-language-rust/` and `downloads/signed/talos-language-python/`. Keep the record outside `downloads/`.

```sh
python3 -B scripts/verify_language_downloads.py record.txt downloads
```

[The verifier](../scripts/verify_language_downloads.py) checks the exact names, sizes and SHA-256 values. It rejects extra entries, links, missing files and mismatched targets. If a check fails, confirm the revision and attempt and unpack fresh copies. Matching bytes establish consistency with that record. Use [Talos](#signed-test-repository) for signature verification with the independently checked root. The record grants no publisher trust or release approval.

## macOS producer

The [language workflow](../.github/workflows/language.yml) requires both `build` on Linux and **macOS language producer** on `macos-15` whenever it selects a full build. Both are skipped together on PRs outside the Language scope. Check **Language delivery** before using any download, even if Linux has uploaded its files.

The macOS job runs the [author checks](../README.md#build-the-language-guests) with the pinned Rust toolchain, Homebrew LLVM and Python 3.14. It builds the guests separately, reproduces both archives, checks the packaged modules against Cargo output and records compiler versions and SHA-256 values in the job log. The archive suite uses disposable signing fixtures and a Kit stand-in. A toolchain change can produce different bytes across systems. Compare each platform's outputs with its own inputs.

Only the Linux job uploads candidates and runs the optional published Linux Kit check. The [host checks](#host-baseline) and the released Kit handoff remain separate.

## Host baseline

The following inventory describes the previous host producer and the checks that moved here.

Source inventory at [Talos e9c764d81](https://github.com/wjhuang88/talos/tree/e9c764d81dd6195fef8597853d329159ce305e4e). The existing macOS language job runs on macos-15 after governance and full-validation classification, with a 35-minute acceptance step. It pins Rust 1.99.0, installs the wasm32-unknown-unknown target and LLVM tools, and selects Homebrew LLVM clang and llvm-ar for the guest target. Its registry-only cache saves on main pushes.

| Existing step in scripts/validate_language_plugins.sh | Receiving responsibility and cutover check |
|---|---|
| Verify clang advertises wasm32; build each guest separately with the lockfile and release profile | Plugin CI builds Rust and Python separately to preserve grammar isolation. Record toolchain, target, source SHA and both guest digests. |
| Format, test and lint the plugins workspace | Plugin CI runs the workspace checks on the extracted source with its own lockfile. |
| Package each guest with talos-plugin-package | Plugin CI publishes candidate bytes once. Both consumers verify matching digests. |
| verify_language_guests and verify_installed_languages | Host CI consumes the candidate bytes using the production loader. The independent Test Kit also needs conformance vectors against the same contracts. |
| TUI installed-language segments, tools integration and CLI permission tests | Host CI retains all three suites. Check both installed guests in one real session at cutover. |

The Talos release workflow accepts a version tag or a manual dispatch, runs its release gate, builds macOS ARM and Intel, Linux x86 and ARM, and Windows packages, then downloads those artifacts for publication. These jobs deliver the host. The [restricted preview publisher](releases/README.md#review-one-prepared-draft) uses a separate tag and verified Bundle bytes per language. For each replacement record the job URL, candidate SHA, digests and consumer result before retiring the corresponding host producer. The [language workflow run](https://github.com/wjhuang88/talos-plugins/actions/runs/48927767088) built both development bundles in the plugin repository. The [receiving task](tasks/language-extraction.md#receiving-build-evidence) records the CI digests and the host consumers that exercised those exact bytes. The [author commands](../README.md#check-the-packaged-language-guests) also validate each bundle with the standalone development Test Kit. The [first two previews](releases/language-0.3.0.md) passed the released Kit and Linux CLI session checks. The [current handoff](tasks/language-extraction.md#current-language-handoff) records replacement coverage and retirement of the host producer.

## Signed test repository

Select the exact run and attempt in **Language bundles** or the Language jobs in **Plugin pull requests**. In **Sign offline test candidates with disposable keys**, find the chosen language's `disposable test root SHA-256` line. Match it to the SHA-256 for `target/signed/<id>/metadata/1.root.json` in **Checked language candidate files** before checking the download. Stop if either record is absent or they disagree. The earlier archive regression step creates separate temporary repositories and prints fingerprints for them. Those roots cannot authenticate the upload.

The read-only workflow verifies both providers against their own locked Cargo builds before signing. Choose `talos-language-rust` or `talos-language-python` in the run artifacts. Each is retained for seven days. Record the run, exact revision, target digest and the selected root SHA-256 independently from the workflow log. Only unpack the Actions wrapper into a fresh directory such as `target/signed/talos-language-rust`. Expect four JSON files under `metadata/` and two hash-prefixed files under `targets/`. Compare every digest with the same run's summary. Neither file requires the other language.

For an author check with matching development inputs and the recorded Rust fingerprint, run

```sh
python3 scripts/check_language_set.py target/bundles --language rust \
  --signed target/signed --root-sha256 "$RUST_TEST_ROOT_SHA256"
```

This checks the chosen initial digest, file inventory and both payloads against the build. For signature verification use [Talos offline verification](https://github.com/wjhuang88/talos/blob/a7e654679054986ecb16bab7eeb6fd1f04b9a059/docs/reference/OFFLINE-BUNDLES.md) with that fingerprint, the selected repository and a private disposable store. Verify an original file, its synthetic patch update and an explicit rollback. Check both installation orders in one test store, unchanged files for the other ID, denied cross-ID approvals, wrong roots, changed signatures and incomplete downloads. A fresh run requires new test stores. Record results under [#4](tasks/language-extraction.md#per-language-packages). Preserve [#31](tasks/tbnd.md) as historical combined-format evidence. Keep published Kit pinning, actual production trust, automatic startup and session routing separate.

### Check one download with the standalone Kit

Use the [40-line build record](#check-a-download-offline) from the same commit, run and attempt. Keep the six files in a private directory without concurrent writers. Obtain the Kit executable, version and SHA-256 independently from a trusted source. On Linux or macOS, set `KIT_PATH`, `KIT_VERSION` and `KIT_SHA256` to those values. Use Python 3.14 in the plugin checkout. Choose the command that matches your download.

```sh
# One Actions download with metadata/ and targets/
python3 -B scripts/verify_language_downloads.py record.txt rust-download \
  --language rust --kit "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256"

# The same six files in a flat rehearsal directory
python3 -B scripts/verify_language_downloads.py record.txt bundle-talos-language-rust-v0.3.3 \
  --language rust --github-assets --kit "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256"
```

For Python, change the language and directory together. The flat directory name must match the [rehearsal tag](#offline-release-rehearsal) for the synthetic upgrade. Both layouts use the same signed bytes. Omit `--kit` and its three arguments for an inventory check only.

The verifier checks all six names, lengths and SHA-256 values before running a private copy of the pinned Kit. It compares both complete reports against the expected package ID, version, TBND digest, language capability, ABI and module digest. Each invocation has a 30-second limit. Expect `Both Test Kit reports match.` only after both versions pass. The check needs no development outputs or other language download. Use Talos for signature verification with an independent root.

To inspect the two reports manually, use a Kit supporting TBND v1, manifest schema 3 and language ABI 2. Match its executable digest, platform and source revision to the reviewed [Kit record](https://github.com/wjhuang88/talos/blob/09a04dafbe5cce7eb0418259660e4b99decd14ca/crates/talos-plugin-testkit/README.md#release-binaries). Set `KIT_PATH` to its absolute path and `DOWNLOAD` to the directory containing `metadata/` and `targets/`. Run this Bash snippet for either language.

```bash
(
  set -eu
  targets=("${DOWNLOAD:?}"/targets/*.tbnd)
  [[ ${#targets[@]} == 2 ]] || exit 1
  for target in "${targets[@]}"; do
    "${KIT_PATH:?}" verify "$target"
  done
)
```

For each file, match the first line to the expected Bundle ID, version and full TBND SHA-256 from **Checked language candidate files**. The second line must name the same ID, `language.rust` or `language.python` as selected, ABI 2 and the digest recorded for `target/bundles/<language>/provider.wasm`. Both versions in this rehearsal use the same module. Stop on any mismatch. A successful probe checks the guest contract. Use the [host procedure](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/reference/OFFLINE-BUNDLES.md) with the independently checked test root to verify the publisher and test installation separately.

In a fresh private store, run `bundle verify` before installing the original and again before the upgrade. Check each installation preview and approve it separately. After each change, restart the CLI and run `bundle list` with the same store. Expect the selected ID to show `verified` and the other language to show `missing`. With no earlier version, a rollback preview can exit successfully with a reason in `preview.blocked`. Leave that preview unapproved. After the upgrade, use `bundle rollback` to preview restoration of the retained original. Check that `blocked` is null and review the proposed version and digest before approving. Between upgrade and rollback approval, `bundle verify` rejects a request for the older version as a downgrade.

## Check the public 0.3.0 previews

The [first manual run](tasks/language-extraction.md#public-installation-on-2026-12-21) records the executable SHA-256, native job and observed behavior for each target. Recheck the approvals and release state for every repeat.

Before testing, verify both [public releases](releases/language-0.3.0.md), confirm that the two preview grants still apply and check for withdrawal notices. Stop on revocation or any change. The CLI has no built-in publisher record. The [test](../scripts/check_published_languages.py) pins both initial roots, four metadata files per release, TBND sizes and digests and the two guest digests. These pins apply only to the reviewed 0.3.0 previews. The test stops at the earlier grant expiry on 2027-01-19 at 14:10 UTC. A disconnected client may miss a withdrawal.

On a reviewed revision, run **Language bundles** manually with the [pinned Kit](../.github/testkit-release.json) version and executable SHA-256 and select **public_previews**. This opt-in step uses the same five native jobs and read-only access. Ordinary builds keep testing disposable candidates independently. Inspect the public preparation and result lines in all five jobs. Only a run with the extra step successful on every architecture qualifies the previews. No publication or signing occurs.

For a Linux x86_64 check use a disposable account or isolated environment with Python 3.14 and curl for the test harness, system certificates, GitHub access and loopback networking. Other targets use the native triple in the [CLI record](../.github/computer-hosts.json). Windows requires a clean GitHub-hosted runner as described [below](#check-the-same-downloads-on-four-more-runners).

```sh
python3 -B scripts/test_published_languages.py
python3 -B scripts/check_published_languages.py x86_64-unknown-linux-musl
```

The test compares the CLI archive and executable with their pins, then launches Talos with an empty PATH and a disposable profile. It verifies a read-only offer before approving one exact GitHub download. A second check compares the inactive installation, publisher status, selection, trust, receipt and guest identity before passing a separate session choice. Both installation orders must show four guest symbol calls per explicitly selected session. With no choices before and after, the same requests must make zero guest calls. Go stays built in.

In the same disposable profile, migrating the selections must leave both guests inactive. After a separate choice for each, a restart must use both. A one-time bypass skips both and the following restart must use both again. Forgetting the first choice must leave just the second guest in use. Forgetting both returns dispatch to the built-ins. Only the approved selection can change in each step. Every session uses a fresh CLI process.

The [loopback test model](../scripts/check_language_sessions.py) uses generated source samples. The download uses the live network. The test does not establish interactive acceptance, regional availability or rollback to another public release.

## Check four CLI entry points

Both the [disposable check](../scripts/check_language_sessions.py) and the [manual public check](../scripts/check_published_languages.py) use the same pinned Talos CLI. For each installation order, run the following cases in fresh processes. Each case asks the local model to list symbols in the first language, second language, Go and then both languages again.

| Entry point | Input | Expected reply |
|---|---|---|
| Print | `--print probe` with closed stdin | The single completion marker |
| Pipe | Send `probe` and a newline on stdin with no mode flag | The same marker |
| Inline | Send `probe` and `/quit` on separate lines to `--inline` | Inline banner and prompts with the marker between them |
| RPC | Send one non-streaming `agent.run` line to `--mode rpc` | One JSON-RPC 2.0 success matching the request ID, the [pinned CLI’s turn ID](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/crates/talos-rpc/src/methods/agent.rs#L88) format `turn-<digits>` and the final marker |

For each entry point expect zero guest calls before selection, four after explicit selection, four on a saved restart and zero with `--no-saved-languages`. Check the trace order, all five symbol results and the store after each process. A correct symbol name by itself can come from the built-in provider. A stray marker, a missing reply or a mismatched RPC frame fails the check. The remaining restart, forget and candidate version changes use print mode. Keep [interactive TUI acceptance](#check-an-installed-session) separate.

## Test installed candidates in Linux CI

The [language workflow](../.github/workflows/language.yml) saves public signing output in `target/language-signing.txt` and checks [the build record](#candidate-build-record) before upload. To repeat this on Linux x86_64, start with a fresh build and keep stdout from both `sign-candidate` commands in that file. Keep `target/bundles`, `target/signed` and `target/language-files.txt` from the same attempt. Use a private, stable checkout. Run the following with Python 3.14 on the build machine.

```sh
python3 -B scripts/test_language_sessions.py
python3 -B scripts/check_language_sessions.py
```

For a local copy of the CLI archive add `--archive-dir DIRECTORY` to the second command. Otherwise the script downloads the [pinned Linux archive](../.github/computer-hosts.json) from GitHub Releases. It checks both the archive and executable against their reviewed sizes and digests. The CLI version and source commit must match the repository's [published Kit pin](../.github/testkit-release.json). Manual Kit trials still use the pinned CLI for this separate check.

The [session check](../scripts/check_language_sessions.py) matches each disposable signing fingerprint with its build record and checks the 20 files. It uses private temporary homes, empty PATH and a loopback model fixture that asks only for symbols in three sample files. It installs the original candidates in both orders and verifies the version, archive and WASM digests before passing temporary session choices. Use the [four entry points](#check-four-cli-entry-points) for each installation order. The inactive control expects no guest dispatch. Each explicitly selected session must call each guest twice, keep Go on the built-in path and return all five expected symbols. Every session must leave the installed files intact. The check inspects requests and process output for private approvals and paths. It does not audit local log files. A CLI timeout reports the operation without its arguments.

Use this check only for disposable CI inputs. If either fingerprint, package or route differs, regenerate the complete test set and investigate the producer and host logs. Linux and macOS also save choices inside the temporary profile and discard it at the end of the check. [Release acceptance](tasks/language-extraction.md#resume-from-this-repository) still requires the public plugin files.

## Check the same downloads on four more runners

The Linux x86_64 job checks both installation orders before upload. The four `installed languages` jobs use the same [CLI pins](../.github/computer-hosts.json) on Linux arm64, Intel and Apple silicon macOS, and Windows x86_64. Each runner downloads the three artifacts produced by that Linux job. The language packages stay portable.

1. Open the producer's **Check installed Rust and Python with the published Linux CLI** step. Keep the build record digest with the commit, run ID and attempt. The producer passes the checked record and disposable signing receipts to the other jobs. The earlier archive regression test uses separate roots.
2. Match the build record digest in each session job to the producer. Each job checks its target, all 20 files and the two signing receipts before using the published CLI. Both installation orders must report the inactive control, four guest calls after selection and a built-in Go result. Require two `Passed print, pipe, inline and RPC` lines per job. In a public run also require the two `Public 0.3.0` lines reporting all four states.
3. If an attempt changes, rerun all jobs together. A consumer cannot combine an earlier producer with the current attempt. Investigate mismatched files before replacing a pin.

Installation, `bundle session` and explicit `--use-language` runs name a private store. The CLI accepts `--bundle-root` only with a language selection. The control without choices and the saved restarts use the CLI's default store. Linux and macOS set a fresh temporary home for each order. The [language task](tasks/language-extraction.md#installed-sessions-on-five-platforms) retains release acceptance with Talos.

Use the Windows check only on a fresh GitHub-hosted Windows runner. The [published CLI](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/crates/talos-cli/src/bundle.rs) resolves the default store through [the Windows profile folder](https://docs.rs/dirs/7.0.0/dirs/fn.home_dir.html). The workflow compares that folder with `USERPROFILE`. The script requires a new `.talos` directory for each order. An existing path, an unexpected profile or a replacement directory stops the job. Discard a failed runner and rerun the full workflow. Never clear an existing profile to run this check.

### Saved choices on five platforms

For each installation order, the pinned CLI uses the same store through the disposable home's default path. The script checks each preview against the installed package, the prior selection digest and the expected generation change. A preview must leave the store intact. Approval must change only the chosen `selection.json` to the proposed digest.

1. Prepare both records. A new `--print` process must still dispatch zero guest calls.
2. Remember each language with its own approval. Both guests must handle two symbol requests each on restart. Run once with `--no-saved-languages` and expect zero guest calls. Restart normally and require both guests again.
3. Upgrade the first language to the next patch candidate from the same build. The new selection must match the reviewed version, length and archive digest, retain the original for rollback and clear its saved choice. On restart only the other guest may run. Its files must stay unchanged. Remember the upgraded language again and require both guests on restart.
4. Roll back to the retained original. Require a fresh choice again, even though the archive matches the first installation. Check both the single guest before approval and both guests after approval.
5. Forget the first language. A new process must use only the other guest and still return the expected symbols for all three languages. Look for two `Passed upgrade and rollback` and two `Passed saved restart` lines in each of the five jobs.

Keep the [manual TUI checks](#check-saved-choices-across-restarts) for interactive startup, upgrade and rollback.

## Check an installed session

Use the [host procedure](https://github.com/wjhuang88/talos/blob/a7e654679054986ecb16bab7eeb6fd1f04b9a059/docs/reference/LOCAL-BUNDLES.md#choose-an-installed-language) in the same private test store. Review each publisher fingerprint, version and module digest using `talos bundle session rust` and `talos bundle session python`. For a custom store, add `--root "$STORE"` to each preview. Supply the separately reviewed session approvals in a new invocation.

```sh
talos --tui --bundle-root "$STORE" --use-language rust="$RUST_SHA" --use-language python="$PYTHON_SHA"
```

Check `/plugins` for the two bound versions. Exercise both highlighters and symbol tools and capture guest dispatch separately from matching output. Repeat with the arguments reversed. Retain the control without either choice. Neither installation nor the Kit authorizes execution. Record the [host evidence](tasks/language-extraction.md#installed-language-sessions-on-2026-12-14) alongside the exact producer revision. Keep the guest build and Kit workflow independent of a Talos checkout.

## Check saved choices across restarts

Use the [host from #1402](https://github.com/wjhuang88/talos/blob/08d64ff0bf2eccaf629e10ed114affa4a3266038/docs/reference/LOCAL-BUNDLES.md#remember-an-installed-language) or a compatible build for this optional host check. Start with the independently verified test roots and both installed 0.3.2 test packages in **a disposable user's default store**. A saved choice applies across workspaces, including scripted runs. Upgrade all clients sharing the store first. Older clients can reject the entire inventory after migration. Keep publisher evidence and approvals private.

1. For an older selection run `talos bundle prepare-choice rust`. Review the migration and repeat with `--approve` and that preview's `approval_sha256`. Skip preparation if the selection already has a generation. Check that preparation alone leaves the guest inactive.
2. Run `talos bundle remember rust`. Check the publisher pin, version, expiry, hashes and source access. If accepted, repeat with `--approve` and the new digest. Repeat both steps independently for `python`.
3. Check `talos bundle list`, restart with `talos --tui` and inspect `/plugins` before and after a permitted symbol query for each language. Verify independent first use. Restart with `talos --tui --no-saved-languages` and check that neither guest is bound. The saved records should survive this run.
4. Review `talos bundle forget rust` and repeat with its own approval. On restart only the Python choice should remain. Rust should still be installed. Upgrade Python to the synthetic 0.3.3 candidate. Check that the previous choice is gone. A rollback also requires a fresh decision.

Record the host and build identifiers with the [observations](tasks/language-extraction.md#saved-choices-on-2026-12-18). Keep this separate from standalone guest builds. The Test Kit checks package compatibility. Only a host session can establish which guest actually handled a request.

## Verify a host without guest sources

This optional handoff belongs to [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Guest authors can run the [standalone checks](#check-one-download-with-the-standalone-kit) independently.

1. In a temporary export of the selected Talos revision, exclude the entire `plugins/` tree. With the locked dependencies already cached and an empty target directory, run `cargo build --release --locked --offline -p talos-cli --bin talos`. Record the host revision, platform and binary digest.
2. Give the CLI a private profile and one verified language repository at a time. Check the initial fingerprint independently. Install each 0.3.2 test package, then remove access to the downloads. Keep source checkouts, interpreters, shell tools and external network access out of the client environment.
3. Use a loopback model fixture to request `list_symbols` on known Rust, Python and Go functions. Compare dispatch before and after [saving the choices](#check-saved-choices-across-restarts). Capture `talos_plugin::language` trace events and function names for each CLI mode. Matching output alone can come from a built-in parser.
4. With only the Rust download available, upgrade to synthetic 0.3.3 and roll back. Verify Python still handles its requests and Rust requires fresh approval. Record the [result](tasks/language-extraction.md#host-build-without-the-producer-on-2026-12-18) with the exact build attempt and digests. Repeat with released bytes before retiring the original producer.

## Check an embedded session

Guest authors build packages here and can verify them with a compatible standalone Kit candidate. The following optional exercise belongs to an application using [the Talos SDK](https://github.com/wjhuang88/talos/blob/ebd0f6bbdb9b8871ab26652dbafaf5e02cba7bcc/docs/reference/RUNTIME-SDK-CONTRACT.md#installed-languages-in-one-runtime). It needs a compatible host and a private test profile. Keep it out of the guest build.

1. [Check the downloads](#check-a-download-offline) and verify each initial fingerprint independently. Install the signed candidates in the same private test store. Ordinary runtime construction should bind no guest, even if the CLI has saved choices.
2. In a host with `managed-languages`, show the application, workspace, session, full preview and digest privately. Obtain a separate decision for each package. Decline the second and check that the host withholds the batch. Repeat with fresh decisions and call `build_with_languages` once.
3. Inspect `managed_languages()` before and after permitted `list_symbols` calls on known Rust and Python functions. Check first use for each guest and Go on its built-in route. Tool permissions still apply. Keep previews, private store paths and approvals out of model inputs, logs and history.
4. Interrupt a first query and verify the next turn receives no stale result. Check shutdown and version release before removing files. Report unresolved cleanup if a worker outlives the deadline.

Record the producer revision, build attempt, verified package digests and host revision with the [observations](tasks/language-extraction.md#embedded-host-handoff-on-2026-12-18). A new runtime needs fresh decisions.
