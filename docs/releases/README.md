# Release evidence

Owner: wjhuang88

Use the [plugin version index](index.md) or request the
[current JSON](https://raw.githubusercontent.com/wjhuang88/talos-plugins/main/docs/releases/index.json)
to look up a package by ID, target and channel. Each installation still
requires a compatible host and a separately approved version and digest.

[Rust and Python 0.3.2](languages-0.3.2.md#downloads) are regular
portable releases. Use [the exact file and verification commands](languages-0.3.2.md#download-and-verify)
for the language you need. The two
[0.3.0 developer previews](language-0.3.0.md) remain available to
older hosts under their original terms.

Download [one of the 21 portable 0.1.0 language packages](languages-0.1.0.md#packages)
and [check its release and file](languages-0.1.0.md#download-and-verify-one-package).
The [manifest](languages-0.1.0.json) gives the versioned URLs. See
[public verification](languages-0.1.0.md#publication-and-verification)
and [decision 027](../decisions/027-direct-language-releases.md) for the
direct channel. The signed preview workflow remains specific to Rust and Python.

For window actions on Windows x64, see the
[Computer 0.2.0 developer preview](computer-0.2.0-windows.md#download-and-verify).
The distributed TBND supports static verification. The I436 TUI and SDK
require a [trusted local build](computer-0.2.0-windows.md#isolated-execution-and-rollback).
Keep the original package for the legacy path.

The [Windows x64 Computer 0.1.0 developer preview](computer-0.1.0-windows.md#public-verification-on-2026-12-25) includes [download and verification steps](computer-0.1.0-windows.md#download-and-verify). Review the [WinForms source acceptance and outstanding manual checks](computer-0.1.0-windows.md#windows-source-acceptance).

The [macOS Computer 0.1.0 developer preview](computer-0.1.0-macos.md#public-verification-on-2026-12-25) includes both [verified downloads](computer-0.1.0-macos.md#download-and-verify). Review the [Apple Silicon observations and limits of Intel Mac secondary support](computer-0.1.0-macos.md#scope-of-approval) before use.

For the two Linux release targets use the [Computer 0.1.0 musl developer preview](computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24). The [earlier GNU release](computer-0.1.0.md) remains available for compatible source builds.

For the [language handoff](../tasks/language-extraction.md#current-language-handoff),
select the exact archive the host supports. [Signed publishing](../tasks/github-releases.md)
and [regional distribution](../tasks/distribution-followup.md) remain
deferred. The procedures below retain the earlier signed workflow for
compatible clients and separately authorized work.

For each candidate record immutable tag, source SHA, host protocol and Test Kit versions, platform matrix, artifact digests, signature and provenance, CI and device receipts, approval and the eligible rollback release or [recovery plan](#language-release-units).

[Decision 028](../decisions/028-regular-languages-and-discovery.md) covers
the two regular 0.3.2 downloads. The retained 0.3.0 signatures do not apply
to them. Pull requests use read-only credentials.

Use [GitHub Releases](../decisions/008-github-releases.md) first, including official packages for initial setup. [#80](../tasks/github-releases.md) owns the asset layout and publication evidence. The regional checks below apply to [later distribution work](../tasks/distribution-followup.md). An initial GitHub release leaves mainland coverage unverified.

The [offline rehearsal](../language-ci.md#offline-release-rehearsal) checks only the disposable two-version language layout. Never publish its synthetic upgrade, temporary signatures or build record. A production draft needs an independently approved root, signed target history, first-release recovery plan and a qualified Kit. Verify the [exact names and bytes](../decisions/008-github-releases.md#file-mapping) before and after publication with the signed timestamp uploaded last. Preserve previous tags. The rehearsal has no publish step.

## Developer previews

[Decision 019](../decisions/019-developer-preview.md) permits local developer custody for GitHub prereleases. Restore encrypted copies and check each key before use. Keep the recovery record, unlock material, signing history and privileged operations private. Losing the trusted workstation or its credential store may prevent renewal and withdrawal. Independent recovery remains outstanding. Verify the developer application, initial root fingerprint, exact source and the original public bytes separately for each language. Keep previews in a separate Talos store. No change to host trust or automatic installation.

The first two previews used `bundle-talos-language-rust-v0.3.0` and `bundle-talos-language-python-v0.3.0`. Use the numeric tag suffix expected by the released CLI, mark each GitHub release as a prerelease and label the title and notes as a developer preview. Each initial draft contained only the original 0.3.0 target and four authenticated metadata files.

The [two-version signed preview plan](../tasks/github-releases.md#two-version-language-previews)
was [deferred](../tasks/github-releases.md#hold-on-2026-12-21).
Preserve the original roots and signed histories. Both 0.3.2 tags now
belong to the regular downloads. Any later signed snapshot requires a
separate decision and unused tag.

## Compare the public signing plans

Use the two [canonical plans](../author-signing.md) and the signing times from the maintainer's independent records. Run this check offline in a stable private directory. Use physical paths without links. Each file can contain up to 1 MiB, including one optional final LF. Do not supply keys for signing.

```sh
./talos-plugin-package release-check-plans rust/plan.json "$RUST_UTC" python/plan.json "$PYTHON_UTC"
```

Supply each time in whole UTC seconds, such as `2026-12-18T12:00:00Z`. The command reads the clock once. It checks both reserved IDs, all four role policies per plan and 16 distinct Ed25519 public keys. A first plan needs a target and a root valid for 365 days. Each update may retain an earlier root. An empty update is allowed for withdrawal. The three other roles must expire exactly 30 days after their own signing time. Each day is 86,400 seconds.

Read the `rust` and `python` entries separately. Check `plan_sha256` against the exact reviewed file, including its final newline if present. Compare `signed_at` with the independent record. Schedule renewal at `renew_at` (day 14) and prepare the root at `prepare_root_at` (90 days before expiry). The corresponding `renewal_due` and `root_preparation_due` flags become true at those instants. Act before `effective_expiry`, the earlier of `root_expiry` and `metadata_expiry`. It can precede the next renewal.

A malformed plan, future signing time, expired role or shared key stops the comparison with a nonzero exit and no partial report. Resolve the discrepancy before relying on the pair. To withdraw one language urgently, follow its [individual recovery procedure](../proposals/language-releases.md#recovery-before-a-previous-release-exists) even if the other plan has expired.

The report covers the two inputs at the time of the check. Independently verify prior key use, signature times, storage and backups. Use the [export procedure](#prepare-a-renewable-language-candidate) to verify actual signatures, previous state, eligible files and history. No reminders run in the background.

## Prepare a renewable language candidate

For the [single maintainer trial](../tasks/github-releases.md#single-maintainer-trial), use [the role schedule](../proposals/official-language-signing.md#who-signs-and-who-renews) and rehearse each language independently. Check the three 30-day expirations and next 14-day renewal separately from the root deadline. The packager checks future UTC dates at export. Record the deadlines and the alert owner outside the release site.

Use [decision 011](../decisions/011-language-release-signatures.md) to rehearse an update offline with disposable external signers. The request and export commands use the same repository layout as the [independent author workflow](../author-signing.md). They require the reserved ID and a specific signing policy. Publisher recognition requires a separately authenticated initial root and host approval.

1. Work in a private, single-writer directory. Copy in the locked build of `talos-plugin-package`. Review the source revision, version file, notices, build record and [pinned Kit](../../.github/testkit-release.json) results. Verify the exact unsigned file with `validate`, `test` and `verify`. Confirm that the module provides the selected language. The packager checks the WASM interface and reproduces new archives byte for byte. It cannot establish the source revision or tell whether an upgrade was synthesized. Never promote a disposable CI upgrade.
2. Use [the canonical plan format](../author-signing.md#prepare-the-inputs). Set `bundle_id` and `language` to `talos-language-rust` and `rust`, or `talos-language-python` and `python`. Select one language per repository. For each of root and targets set three independent public keys and threshold 2. For each of snapshot and timestamp set one dedicated public key and threshold 1. Compare both plans to ensure distinct keys across languages. Keep all private keys outside the checkout, CI and packaging process.
3. Start with `previous` set to null and at least one reviewed version. Put only eligible `ID-VERSION-portable.tbnd` files in `files/` and bind their exact SHA-256 values in `versions`. Start with an empty `signatures/`. Run the first command below. Compare the body, plan, source and digest independently before each signer returns a [detached signature](../author-signing.md#request-and-collect-signatures). Collect the required signatures before requesting the following role. Choose a new output name for every request.

```sh
./talos-plugin-package release-request plan.json files signatures root.body
# Add the required signatures for each body before the next command.
./talos-plugin-package release-request plan.json files signatures targets.body
./talos-plugin-package release-request plan.json files signatures snapshot.body
./talos-plugin-package release-request plan.json files signatures timestamp.body
./talos-plugin-package release-export plan.json files signatures first
```

Back up the full export privately. Keep `state_sha256` and the original `root_sha256` in independent records. Only `first/repository/` contains distribution files. Verify the root chain and exact targets with Talos in an isolated store. The [disposable staging script](../language-ci.md#offline-release-rehearsal) expects a different test inventory.

For renewal set `previous` to the retained state digest. Supply the previous export and that digest to every invocation, starting with fresh input and signature directories. For an unchanged root, begin with targets. For rotation first collect both the old and new root quorums over the same new root body. Check the entire root chain against the original fingerprint. Stop if either quorum or the authenticated state is lost.

```sh
./talos-plugin-package release-request next.json next-files next-signatures next.body first "$STATE_SHA256"
# Repeat with fresh body names and detached signatures until each role is complete.
./talos-plugin-package release-export next.json next-files next-signatures second first "$STATE_SHA256"
```

Retain an eligible predecessor by supplying its exact bytes. An archived version must match the authenticated history, including its original notices. A changed release requires a new version. To withdraw the last target, sign an empty `versions` object with an empty file directory after the initial export. Review and confirm the update on the host before relying on it. A disconnected host can keep earlier metadata until expiry. Qualify a correction under a new version and verify exclusions and stale-copy rejection. Roll back only to a retained eligible target. Follow the [first-release recovery procedure](../proposals/language-releases.md#recovery-before-a-previous-release-exists) before seeking publication approval.

## Stage and restore renewable assets

After collecting the detached signatures above, run `release-stage` with the same inputs as `release-export` and a new output path. For a first export omit the final two arguments. For an update supply the preceding export and its independently retained state digest. Use private directories with one writer and physical paths without links. The examples show alternative invocations.

```sh
./talos-plugin-package release-stage plan.json files signatures first-stage
./talos-plugin-package release-stage next.json next-files next-signatures next-stage first-stage "$STATE_SHA256"
```

Keep the entire export private. Only the individual files **inside** `assets/` belong in a draft. This directory contains every numbered root, the current targets and snapshot files, `timestamp.json` and the eligible hash-prefixed TBND files. An approved withdrawal can leave no TBND files. Keep `state.json`, `repository/` and the command output outside the upload. Compare `repository/` with the [signed paths](../decisions/008-github-releases.md#file-mapping). Retain these values independently.

| Value | What to check |
|---|---|
| `root_sha256` | Compare the first root with the approved publisher fingerprint. Keep this pin across updates. |
| `state_sha256` | Preserve publisher history for all subsequent requests. |
| `assets_sha256` | Bind the exact files to the reviewed language, source, version and release record. Obtain this digest separately from any download. |

The last digest is SHA-256 of compact JSON with ASCII keys sorted recursively and no trailing newline. The top level contains `bundle_id`, `files` and `schema_version` (1). Each key in `files` is an asset basename. Its value contains `length` in bytes and lowercase hex `sha256`. The digest covers those fields. Record the intended immutable tag separately.

Copy only the flat files into a clean directory. For Rust run the following with the independently recorded asset digest. Use `python` and its own digest for Python.

```sh
./talos-plugin-package release-restore rust "$ASSETS_SHA256" downloaded restored
```

Compare `restored/metadata/` and `restored/targets/` with the original repository. A mismatch, linked file, extra entry, missing file or existing destination stops restoration. Leave the original and any earlier verified copy intact. Use the [pinned Kit](../../.github/testkit-release.json) on every restored TBND. Talos checks the publisher pin, signatures, freshness, eligibility and rollback history in an isolated store. Matching the inventory proves file equality only. Rehearsals grant no publication authority. For an approved publication upload the timestamp last and repeat verification on actual downloads.

## Verify repository protections

From a trusted checkout on a POSIX operator machine, use Python 3.14 and GitHub CLI with read access to repository administration, environments and Actions settings. Do not give those credentials to PR jobs or the installed Talos application.

```sh
python3 -B scripts/check_release_protection.py
```

The [read-only check](../../scripts/check_release_protection.py) applies [decision 017](../decisions/017-publication-protection.md). It reads the plugin repository identity, protected main commit, required PR and GitHub Actions check, both language tag rulesets, deployment reviewer and branch, administrator bypass flag, immutable release setting and Actions defaults. Keep the JSON result and UTC check time with the review. A changed main commit during the check, missing fields or inaccessible settings stop the command. If a rule or environment is replaced, review its new identity and policy before updating the pinned IDs. Never infer a disabled bypass from an omitted field.

Before each transfer, compare the recorded main commit with the approved build and verify the exact tag and version, signed history, independent root and recovery evidence. Check the actual publisher workflow, including the `language-release` environment, initiating ref, approval and job permissions. The environment applies only to jobs that reference it. Workflow permissions can override repository defaults. A sole reviewer can confirm their own deployment. The report cannot establish independent custody or authorize publication. Recheck after any change.

Use `python3 -B scripts/test_release_protection.py -v` for offline tests. CI uses fixtures and never reads administration settings.

## Transfer one signed language snapshot

The [operator script](../../scripts/transfer_language_release.py) implements [decision 016](../decisions/016-language-transfer.md). Only `upload-draft` sends files to GitHub. It can write to an **existing empty draft** using credentials already available to GitHub CLI. It never creates a release, edits a tag or publishes a draft. The other commands read release assets into a new local directory. No command here grants approval.

Before any write, verify the [developer preview](#developer-previews) signing and recovery record, tag protections, [immutable release setting](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), restricted publisher, approved source, exact build, pinned Kit and installed host results. Obtain a maintainer decision on this source, root, package, inventory and custody limitations before creating a permanent annotated tag or transferring any files. Create one empty draft with the full target commit, prerelease enabled and latest disabled. The transfer and review scripts reject stable releases. A single operator must control the private working directory and draft through the entire check. Keep temporary candidates out of this procedure. See [#80](../tasks/github-releases.md) for outstanding requirements.

On a POSIX publishing machine use a trusted tools checkout and physical paths without links. Use Python 3.14, Git, GitHub CLI with access to the selected draft and the locked Rust packager. Confirm the tools, Git configuration and GitHub account before use. Give the transfer process only reviewed public assets. On the trusted preview workstation isolate the transfer from the signing files, credential service and publisher history. Keep all private material off the Actions runner. Only the protected job may publish. Use a directory containing only the public files from `release-stage`. Each operation needs the original reviewed files. Check the packager and the values below independently of GitHub.

```sh
set -eu
cargo build --locked -p talos-plugin-package
PACKAGER="$PWD/target/debug/talos-plugin-package"
transfer_snapshot() {
    python3 -B scripts/transfer_language_release.py "$1" "$LANGUAGE" "$SNAPSHOT" \
        "$RELEASE_ID" "$COMMIT" "$ROOT_SHA256" "$ASSETS_SHA256" "$ASSETS" "$2" \
        --packager "$PACKAGER"
}
```

Set `ASSETS` to the staged public directory. Review `LANGUAGE` (`rust` or `python`), `SNAPSHOT`, `RELEASE_ID`, `COMMIT`, `ROOT_SHA256` and `ASSETS_SHA256` as described [below](#check-a-downloaded-github-snapshot). Use an unused private output directory for each command. Keep the same values throughout.

| When | Command | Expected result |
|---|---|---|
| Authorized operator with an empty draft | `transfer_snapshot upload-draft draft-transfer` | Check the reviewed files and initial root, compare the tag and empty draft, send each file once and read back the completed draft. |
| Independently checking a complete draft | `transfer_snapshot check-draft draft-check` | Verify all draft assets without adding files to GitHub. |
| After separate approval and public release | `transfer_snapshot check-public public-check` | Require an immutable release, the same release ID and exact tag URLs. Verify the public assets again. |

Each output holds `verified/` from the staged source, `evidence/` with the tag, release and all asset pages, and `downloaded/` from GitHub. The script addresses each [asset](https://docs.github.com/en/rest/releases/assets) by numeric ID. It runs the offline check below on the downloaded bytes and prints the resulting JSON. Each invocation of Git, GitHub CLI or the packager has a 180-second deadline. The tool bounds each response by the expected file length, 1 KiB for the tag or 2 MiB for a GitHub JSON response.

Preserve `transfer.jsonl` privately. An upload records the reviewed inputs, each attempt, the acknowledged file name, ID, byte count and SHA-256, then the final verification. Compare the acknowledgements with the draft. The operator checks the intermediate inventory before uploading `timestamp.json` last. Each check needs a final `verified` record and a successful exit. Restore from `downloaded/` for the Kit and Talos checks. Verify the [GitHub release attestation](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity) separately. Establish trust using the independently reviewed initial root.

Stop on any failure. An attempt without an acknowledgement can mean GitHub received the file. Preserve the draft and receipts, inspect GitHub independently and use `check-draft` if every file arrived. Never restart uploads against a partial draft, reuse a failed tag or overwrite attachments. Keep exclusive access through verification. GitHub offers no transaction across requests. The [offline tests](../../scripts/test_language_transfer.py) use a simulated service and disposable files. They cannot establish actual GitHub protections, publication authority or host compatibility.

## Review one prepared draft

The [publisher workflow](../../.github/workflows/publish-language.yml) implements [decision 019](../decisions/019-developer-preview.md). Enabling it gives no release approval. [Decision 018](../decisions/018-restricted-publisher.md) records the rehearsal.

On the same trusted workstation, complete [the transfer checks](#transfer-one-signed-language-snapshot) first. Keep the verified draft under exclusive control. Set its target to the full reviewed main commit, use a nonempty title and a text body, and keep prerelease on. Set `BUILD` to the numeric ID of the successful `Language bundles` push run on that commit. With the inputs above and the output of `transfer_snapshot check-draft draft-check`, run the [read-only checker](../../scripts/check_language_draft.py).

```sh
python3 -B scripts/check_language_draft.py "$LANGUAGE" "$SNAPSHOT" "$RELEASE_ID" \
    "$COMMIT" "$ROOT_SHA256" "$ASSETS_SHA256" "$BUILD" draft-check --packager "$PACKAGER"
```

The Rust packager rechecks the downloaded files and saved evidence. The checker reads the live draft, all asset pages, tag, protected branch and build. It requires the nine successful jobs for this workflow and attempt. Retain the `review` digest independently. It binds the source, run and attempt, tag object, release ID, title, notes, prerelease flag, initial root, inventory and attachment IDs. A replacement upload invalidates the digest even if its bytes match. Any change requires a fresh review. The output always reports `publication_authorized=false`.

After independent review of the draft and explicit approval for publication, recheck the exact workflow, job permissions, runner tools, repository protections and release environment again. Only the maintainer may dispatch the reviewed job from the current protected main commit. Use **Publish one reviewed language preview** once. Before approving the pending `language-release` deployment, independently repeat the read-only checks and compare the run SHA, actor, first attempt and all eight inputs (`language`, `snapshot`, `release_id`, `commit`, `root`, `inventory`, `build`, `review`) with the approved record. Confirm preview custody, recovery, freshness, the timestamp-last acknowledgements and Kit and installed-host results. Keep the submitted JSON and the [dispatch response](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event) that directly identifies the run. The run details endpoint can omit inputs. Compare all eight submitted values with the independent record and match that run ID before approving. These inputs are public. Keep private material off the runner.

The job uses a pinned checkout without persisted credentials, Actions read and contents write. GitHub gives this token broader write access than one request. The job checks the draft again and sends one request for the existing release ID with `draft` false, `prerelease` true and `make_latest` set to `"false"`. It checks the response and rereads the immutable release. GitHub cannot lock the draft across these calls. A timeout, redirect or failed comparison can leave a published release. Inspect its state independently, retain all records and never retry automatically or rerun the job. Run `check-public`, verify GitHub's attestation and qualify the real downloads with the Kit and Talos before announcement.

Run `python3 -B scripts/test_language_draft.py -v` after building the packager and the two disposable repositories. The test runs the workflow's Python step against simulated GitHub responses. It cannot confirm live runner permissions, approval, service behavior or production trust.

## Check a downloaded GitHub snapshot

Use [decision 015](../decisions/015-language-downloads.md) before approval of a draft and again after publication. Start with the independently reviewed language, snapshot version, existing release ID, full source commit, initial root and asset inventory digests. The release ID is the positive numeric GitHub ID. Keep those inputs fixed across checks. The snapshot can renew an older package or withdraw every target. Review its version independently of the package versions and signed metadata numbers.

For each phase use a fresh private working directory and physical paths without links. The following read-only example assumes that an authorized operator has already created a tag and a complete draft. Substitute the reviewed values in the shell variables. The local `gh` and Git commands collect evidence for the operator. The packager itself runs offline.

```sh
set -eu
tag="bundle-talos-language-$LANGUAGE-v$SNAPSHOT"
repo=wjhuang88/talos-plugins
mkdir evidence
git ls-remote --tags --exit-code "https://github.com/$repo.git" \
  "refs/tags/$tag" "refs/tags/$tag^{}" > evidence/tag.txt
gh api --hostname github.com "repos/$repo/releases/$RELEASE_ID" > evidence/release.json
gh api --hostname github.com --paginate --slurp \
  "repos/$repo/releases/$RELEASE_ID/assets?per_page=100" > evidence/assets.json
```

Download all attachments into a separate empty `downloaded` directory. Use the numeric release ID for the draft and the exact public tag for the public check. Exclude GitHub's generated source archives. Draft assets can use a temporary `untagged-*` path in the same repository. Collect both responses again after publication. Every public URL must use the exact reviewed tag. Keep the upload log showing that the signed timestamp went last. Record the collection time and phase. Use `draft` or `public` for `PHASE`.

```sh
./talos-plugin-package release-check-download "$LANGUAGE" "$SNAPSHOT" \
  "$RELEASE_ID" "$PHASE" "$COMMIT" "$ROOT_SHA256" "$ASSETS_SHA256" evidence downloaded
```

Use `rust` or `python`, three decimal version fields, a 40-character lowercase Git commit and two 64-character lowercase SHA-256 values. The tag file may contain the reference and its peeled object, up to 1 KiB. Each JSON file can be up to 2 MiB. Keep every page, with 100 entries per full page. Keep the directory stable until verification and restoration finish.

The command checks the resolved tag, release ID and phase, both GitHub inventories and the exact local files. It checks public download URLs against the reviewed tag. It prints one JSON record with the tag, source, release ID, phase, bundle ID, initial root, inventory digest, signed file version number, file count and target count. Keep it with the review. On error stop, preserve the last verified release and check the source records. Run [restoration](#stage-and-restore-renewable-assets), the pinned Kit and Talos separately. Saved responses cannot establish the authenticity of the capture, upload order, tag protection or publication authority.

## Platform archives

The [TBND producer](../tasks/tbnd.md) owns signing test metadata for the exact `.tbnd` bytes under target custom schema 2. Official releases require separate key custody and authorization.

Use one bundle ID and version across supported platforms. Publish one portable `.tbnd` file for a bundle containing only portable WASM and data. For a bundle with native CLI tools or managed services, publish one self-contained `.tbnd` file per qualified target triple, including the required executables, resources, licenses and notices. Document OS, architecture and ABI where applicable. Test the packaged bytes on every advertised target and record the archive digest with each result.

Provide an unambiguous target-to-archive mapping in the signed release index. Talos owns automatic archive selection, verification, installation and process supervision. The plugin release record links the corresponding host acceptance and prior verified version for rollback. Track the schema and carrier design in the [host delivery proposal](https://github.com/wjhuang88/talos/pull/1283).

[Distribution research](distribution-options.md) compares HTTPS object storage, OCI registries and generic package registries for hosting the same verified archives.

[Free hosting research](free-hosting.md) records no-cost starting options for independent publishers, billing risks and regional checks. No provider is approved.

## Regional qualification

For each advertised region, record the approved endpoints, operator, release and previous eligible version, trust metadata revisions, signed index digest, archive digests and publication order. Retain evidence that the regional origin can serve a cold request without the global origin. Verify fresh installation, upgrade, failure recovery and explicit rollback. Link [mainland network samples](distribution-options.md#mainland-china-access) before claiming mainland availability. The first regional qualification is pending.

### Compare two language repositories

For one Bundle ID, take the approved file list, lengths, SHA-256 values and initial root fingerprint from the publisher's independent records. Compare each origin with that record. Two sites can agree on the same stale files. Never regenerate the signatures separately at each site.

1. Before publishing the timestamp, verify the immutable files at both sites. Include every numbered root from 1 through the approved root, the versioned snapshot and targets metadata, and every referenced archive including the prior eligible release. The [six-file CI example](../language-ci.md#signed-test-repository) has only one root and a synthetic update. Use the actual release inventory after rotation.
2. Publish the same signed `metadata/timestamp.json` last. Fetch it and repeat the checks from each [direct HTTPS base](free-hosting.md). Record the exact paths, status codes, byte counts, digests and time. Require a 404 for the absent next root. Stop the rollout if either site is incomplete, stale or inconsistent.
3. With the independently confirmed initial fingerprint, run [host verification](https://github.com/wjhuang88/talos/blob/9dbc268340fac9d9578d0c2659f16d2f987d0502/docs/reference/OFFLINE-BUNDLES.md) on each downloaded copy. Use empty private stores to check the current and previous eligible versions separately. Then test upgrade and explicit rollback in a retained store. Rollback can use local bytes even when the site lacks the previous file. Keep the two results separate.

See the [offline rehearsal](../tasks/language-extraction.md#two-copies-of-one-language-repository-on-2026-12-15). Attach the independent carrier results to the regional qualification record.

## Disposable signing qualification

Use the [candidate procedure](../../README.md#generate-a-signed-test-repository) and [CI handoff](../language-ci.md#signed-test-repository) to exercise offline compatibility before release. A test root has no recoverable signing keys. A candidate's synthetic upgrade version has no release standing. Preserve the failed evidence and regenerate in a new directory. Keep prior stores intact. Fall back to explicit development directories if necessary.

For a production repository the authorized publisher must retain the versioned root chain, verify each hash-prefixed target and versioned targets and snapshot file at each origin, and publish timestamp last. Production key custody, release approval, rollback eligibility, provenance and regional checks are outstanding.

## Language release units

[Decision 004](../decisions/004-language-packages.md) defines independent Rust and Python packages. The [language release proposal](../proposals/language-releases.md) describes a tag per ID and version, the compatibility matrix and recovery when no earlier package is eligible. Keep the full signed repository on GitHub and on any later qualified endpoint. Record the [snapshot tag and eligible package versions](../proposals/language-releases.md#renew-or-withdraw-without-a-new-package) separately. Verify each ID’s current and previous eligible targets where available. For a complete withdrawal verify that no target remains eligible. The earlier combined candidate remains [historical evidence](../tasks/tbnd.md#cross-repository-qualification).

For the first Rust and Python releases the maintainer chose [signed withdrawal before repair](../proposals/language-releases.md#recovery-before-a-previous-release-exists). Apply it to the affected language only. When no safe predecessor exists, use a new snapshot tag with a signed empty target set. Preserve the original tag and local exclusions. Verify that a fresh store refuses installation and that an existing store stops offering the affected package after accepting the withdrawal. Allow a temporary service gap. An offline client can still rely on its earlier signed evidence until expiry.

Record the affected ID, version and digest, when the withdrawal became available, the earlier metadata expiry and how users can obtain the update. Verify the repaired package under a new version and tag. Confirm that the other language and prior disable choices survive. Keep publication blocked until the maintainer approves the actual release evidence and protected publication for that snapshot. The recovery choice alone grants no permission to publish.
