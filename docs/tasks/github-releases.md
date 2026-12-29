# Signed GitHub publishing and developer keys

Status: Deferred / Released

## Hold on 2026-12-21

[Receiving #80](https://github.com/wjhuang88/talos-plugins/issues/80) now retains the signed release work for [Talos #1447](https://github.com/wjhuang88/talos/issues/1447). Release [claim #144](https://github.com/wjhuang88/talos-plugins/pull/144) without completing the original two-version signing plan. [#145](https://github.com/wjhuang88/talos-plugins/pull/145) built the two ordinary 0.3.2 inputs. At that time neither had a developer signature, tag, uploaded asset or public release. The later [regular 0.3.2 releases](../releases/languages-0.3.2.md) under [#205](regular-languages.md) use GitHub attestations alone. Both tags are taken. The signed plan below stays on hold. The 0.3.0 public previews and their existing expiry rules are unchanged.

Keep the plans, tools and records below for later review. Do not resume signing, use keys, change repository settings or publish as part of this migration. [Language delivery](language-extraction.md#current-language-handoff) uses the GitHub Release TBND directly. [Platform selection](distribution-followup.md) remains independent. A future signing effort needs a separate decision and assignment.

## Previous scope

[Receiving #80](https://github.com/wjhuang88/talos-plugins/issues/80) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) cover the initial official channel for signed packages and first setup. Use [decision 008](../decisions/008-github-releases.md). Talos owns retrieval, approval, installation and startup behavior.

## Two-version language previews

On merge of [#144](https://github.com/wjhuang88/talos-plugins/pull/144), the assignment resumes #80 for wjhuang88 / Codex after [#138](#preview-acceptance-on-2026-12-21) was released. On 2026-12-21 the maintainer requested separate Rust and Python 0.3.2 candidates with unchanged guest code and a return path to [0.3.0](../releases/language-0.3.0.md). Keep [#4](language-extraction.md#four-entry-points-on-five-targets) responsible for the two builds. This assignment takes effect only on main.

1. From a reviewed build with all nine jobs passing, verify the original 0.3.2 archives and match both WASM digests against the first release. Reject the old synthetic 0.3.1, the new synthetic upgrade and all CI signatures.
2. For each language use the [renewable export](../releases/README.md#prepare-a-renewable-language-candidate) with its own retained history and initial root. Retain exactly the authenticated 0.3.0 archive and the reviewed 0.3.2 archive. Verify both with the published Kit. The [first draft limit](../releases/README.md#developer-previews) applied to 0.3.0. This update needs six assets per language under [decision 008](../decisions/008-github-releases.md#file-mapping), including four metadata files. Upload the timestamp last if approved.
3. In fresh private stores use the published CLI to install 0.3.0, upgrade one language, roll back to its verified prior bytes and check fresh consent and peer behavior in both orders. Keep the newer trust history. Also verify a clean installation of 0.3.2.
4. Apply [decision 019](../decisions/019-developer-preview.md#restricted-publication) to each snapshot. Stop for review before a permanent tag or any transfer and again before publication. After an approved publication repeat with public downloads and record the release, checks and remaining host gates here. On failure preserve both histories and report the failed step. No stable trust, automatic loading, host source removal or release approval follows from this claim.

## Developer preview publication

[Claim #138](https://github.com/wjhuang88/talos-plugins/pull/138) assigns wjhuang88 / Codex the [developer preview procedure](../decisions/019-developer-preview.md) on merge after #133 was released. The maintainer authorized local custody and activation after review. Work mode is Standard. Keep #80 open through delivery.

1. Test and activate the restricted, manually dispatched job for prereleases only. Bind the preview flag to the reviewed digest. Check changes before and after the write, both languages, branch and identity restrictions, environment protection, rejection of re-runs and ambiguous outcomes. Run the offline draft and transfer tests, workflow lint, locked workspace checks, read-only CI, independent security and API review, then recheck the protected branch and workflow. Update the README, release guide and handoff.
2. Verify the actual build and both original 0.3.0 archives with the published CLI and Kit. Use fresh local keys, verify encrypted file restoration, check the plans, independently verify signatures and reproduce the complete public inventories. Keep the custody record and release history private. Hand off only public evidence for each ID. Track platform admission in [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).
3. Stop before a permanent tag or transfer without approval of the actual snapshot and its limitations. After authorized transfer, record the draft verification and obtain the publication decision. Verify the downloads, release attestation and installed behavior. Keep each receipt with the exact commit, tag, deadlines and next step. Preserve partial results. Do not automatically retry a write.

Only the job activation and developer preparation are authorized here. No service provisioning, spending, stable release, host trust update or automatic selection. On failure preserve history, suspend promotion and follow decision 019. Use a separate worktree for each review stage. Record remaining work under #80 and leave the existing producers in place.

### Preview job candidate

The [manual workflow](../../.github/workflows/publish-language.yml) requires the owner, protected main, a first attempt and environment approval. The operator checks the exact commit and preview flag before sending files. The independent review digest covers that flag. The job sends at most one publication request and requires an immutable prerelease in the response and readback. A stable draft previously passed transfer while the inactive template refused a preview. The [transfer](../../scripts/test_language_transfer.py) and [draft](../../scripts/test_language_draft.py) regressions now cover both errors.

Follow the [preview procedure](../releases/README.md#developer-previews). Retain this claim through the main workflow check, independent build and signing verification, approval and actual download qualification. Simulated service tests cannot establish publication or platform recognition.

### Preview acceptance on 2026-12-21

[Claim #138](https://github.com/wjhuang88/talos-plugins/pull/138) reached main at [0288f162](https://github.com/wjhuang88/talos-plugins/commit/0288f16285c45f6c6b39d56930d294e39c7ea945). [Implementation #139](https://github.com/wjhuang88/talos-plugins/pull/139) merged [c51176b6](https://github.com/wjhuang88/talos-plugins/commit/c51176b6823d6e4d73f2013f7a1a64838c7f0dc9) at [41d9ac7c](https://github.com/wjhuang88/talos-plugins/commit/41d9ac7cee3fe34f26836d36205d5e02992ebac6) after the restricted publisher tests, workflow lint, locked checks, independent technical, security and API review and maintainer decision. All nine [main jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/50598062168) passed on attempt 1. The operator checked the deployed workflow, tag rules, immutable setting, protected main and environment before transfer and publication.

The maintainer confirmed each root separately and accepted the single-workstation limitation. Each of the 16 fresh role keys passed local file recovery and signature verification. The [Rust](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7888428801) and [Python](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7888429650) applications received separate developer preview decisions after proof of possession. The maintainer authorized the two permanent tags and transfers, then approved publication of the two specific verified drafts separately from that decision.

The [release record](../releases/language-0.3.0.md) covers the live runs, attachment digests, proof checks, published host behavior and deadlines. This releases [claim #138](https://github.com/wjhuang88/talos-plugins/pull/138). Keep [#80](https://github.com/wjhuang88/talos-plugins/issues/80) in progress for renewal, independent recovery, stable qualification and future releases. Keep installed publisher policy and setup with [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Neither language enters first setup.

## Rehearse the restricted publisher

On merge [claim #133](https://github.com/wjhuang88/talos-plugins/pull/133) assigns wjhuang88 / Codex the offline rehearsal in [decision 018](../decisions/018-restricted-publisher.md). [Protection acceptance](#protection-acceptance-on-2026-12-19) released #130. Keep #80 in progress.

Use the existing operator tools to bind a reviewed language draft to the exact source, main CI, tag, root, inventory, attachments and release text. Deliver an inactive workflow template, an offline test with a simulated GitHub service, read-only CI coverage, README and [release instructions](../releases/README.md). Verify rejection before the write on any mismatch, one publication request on success, no retry on an uncertain result and comparison of the immutable public response. Cover both languages, renewal and withdrawal. Record the test results and independent technical, security and API review.

Keep activation, production custody and signing, real tags, drafts, publication and installed-host acceptance separate. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) retains publisher admission and runtime behavior.

### Local publisher rehearsal on 2026-12-19

[Claim #133](https://github.com/wjhuang88/talos-plugins/pull/133) reached main at [`2efd45fc`](https://github.com/wjhuang88/talos-plugins/commit/2efd45fc3e06d7987a840e3ea58bbd615c6735c6). Both the [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50484734039) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50485340624) passed nine checks. The [local rehearsal](../releases/README.md#review-one-prepared-draft) used the 20 files from the main build, record SHA-256 `bc49726742f887896456b79d55960d7f5e9d52d20093739b5da43b6d89c54e17`, the locked Rust packager and the published Linux x86_64 musl CLI and Kit from Talos 0.12.0-preview.2.

In a network-isolated workspace with an empty tool search path, disposable signers prepared an initial snapshot, a renewal, a withdrawal, a correction and a root rotation for each language. The template sent one simulated publication request per verified draft. All ten public copies matched the reviewed files. The Kit checked the restored packages. Talos retained exclusions and the other language, rejected stale evidence and accepted recovery with fresh approval.

Seven offline tests cover changed inputs, a replaced asset, an unexpected actor or ref, a different build attempt, incomplete checks, a changed download, redirects, lost replies and a mismatched public result. Actionlint 1.7.12 accepted the template. A separate read-only query matched all nine jobs of [a real main run](https://github.com/wjhuang88/talos-plugins/actions/runs/50483241717). The release responses, environment and approvals were simulated. Keep activation, real signing and publication under #80.

### Publisher acceptance on 2026-12-19

[PR #134](https://github.com/wjhuang88/talos-plugins/pull/134) delivered the [draft check and inactive workflow](../releases/README.md#review-one-prepared-draft) at [`bbba3230`](https://github.com/wjhuang88/talos-plugins/commit/bbba32306685c2ededffcd4175ee098ec54ee92a). Independent technical, security and API review covered the read-only check, the simulated publication request and handling of an uncertain outcome. The maintainer authorized the [merge](https://github.com/wjhuang88/talos-plugins/commit/06827071188928e4e94262ff2171a1e728942f25) after checks. Its tree matched the reviewed change. All four main protections passed in [rule suite 5951727606](https://api.github.com/repos/wjhuang88/talos-plugins/rulesets/rule-suites/5951727606).

| Language build | Build record SHA-256 | First language in the offline publication exercise |
|---|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50486580752) | `f857f15f36a57e07027c9e78e7ff7c947f4e5f8d37113ed6404e990f9f26c111` | Rust |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50487299073) | `8901bb47d7096270d8d65ef0dec2bcdae215c969daf271a4ecf962605ce25341` | Python |

Each build passed all nine checks, including seven offline publisher tests in the build job. Three downloads per build matched all 20 files. The five platform receipts for each build confirmed both installation orders, restart, upgrade and rollback with the published Talos preview and disposable candidates.

The [offline exercise](#local-publisher-rehearsal-on-2026-12-19) ran again on each set of downloads. Each run covered ten snapshots across Rust and Python. Initial publication, renewal, withdrawal, correction and root rotation each produced one simulated publication request per language. The withdrawn snapshots had zero targets. The restored files matched and the published Kit and CLI verified recovery in isolation.

This releases [claim #133](https://github.com/wjhuang88/talos-plugins/pull/133). Keep [#80](https://github.com/wjhuang88/talos-plugins/issues/80) open. The template remains outside `.github/workflows`. Production custody and recovery, activation, approval of each signed snapshot, real draft and immutable release verification, attestation and installed-host acceptance remain open. No plugin tag, draft or release was created.

## Protect language publication

On merge [claim #130](https://github.com/wjhuang88/talos-plugins/pull/130) assigns wjhuang88 / Codex the repository protections and operator check in [decision 017](../decisions/017-publication-protection.md). The [transfer exercise](#transfer-acceptance-on-2026-12-19) released #122. The maintainer authorized applying the available safeguards to this repository. Keep any setting the service cannot enforce visible as a publication blocker.

Record the prior settings, the change and readback under #80. Verify the pull request requirement on a real merge. Deliver a read-only operator command, offline tests in read-only CI, README and [release instructions](../releases/README.md). Cover both tag patterns, unexpected exceptions, inactive or partial rules, a different check provider, the environment reviewer and branch policy, mutable releases and unavailable evidence. Compare the results with fresh GitHub reads. Record independent technical, security and API review, checks and remaining work before releasing the claim.

No workflow gains write permissions. Leave production key custody, signing, tag and draft creation, upload, publication and actual host acceptance open. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns the official trust list, verification and installation.

### Repository settings on 2026-12-19

[#130](https://github.com/wjhuang88/talos-plugins/pull/130) merged at [d590b955](https://github.com/wjhuang88/talos-plugins/commit/d590b955b895d9b82df9c1488f92c3dc000a47e3) after independent review. The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50480575894) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50481107645) each passed nine checks. Each set of 20 files matched its build record. Both retained the two reviewed 0.3.0 archives. Both orders passed offline installation, upgrade and rollback. The five published CLI receipts matched.

Before configuration, main was unprotected and the repository had no rulesets, environments, tags or releases. Immutable releases were off. After the maintainer authorized safeguards for this repository, the operator applied the settings and read them back using GitHub CLI 2.108.0.

| Control | GitHub evidence |
|---|---|
| [Main](https://github.com/wjhuang88/talos-plugins/rules/29980493) | Branch protected. The effective rules require PRs, resolved review threads, merge commits and `Language delivery` from GitHub Actions (15368). No bypass. |
| [Create](https://github.com/wjhuang88/talos-plugins/rules/29980488) and [retain](https://github.com/wjhuang88/talos-plugins/rules/29980490) | Active for both language snapshot patterns. The owner is the sole exception for creation. No exception for changes or deletion. No tag created to test the rules. |
| `language-release` (31395755764) | Only branch `main` (policy 71687895). Sole maintainer review with self-review allowed. Administrator bypass disabled. |
| Repository | Immutable releases enabled for all future releases. Actions defaults remain read-only with PR approval disabled. |

The initial environment read showed administrator bypass enabled. The [Go client](https://github.com/google/go-github/blob/698cfac0acf03ef30a8aa625f8f5e5ea62fe0c7a/github/repos_environments.go#L191-L195) includes `can_admins_bypass` even though the [OpenAPI snapshot](https://github.com/github/rest-api-description/blob/d8b85842374ccd9fcb57bcaddae461ed98274794/descriptions/api.github.com/api.github.com.json) omitted it. An explicit update preserved the reviewer and branch restriction. Fresh reads with both API versions returned `false`.

[Verify the settings](../releases/README.md#verify-repository-protections) before a transfer. The live command returned the protected main commit and all three rulesets. The offline checks include changed controls, a moving branch and failed reads. No workflow has been granted publishing rights. Keep #80 open for independent key recovery, the restricted publisher, approval of each snapshot and actual draft and public acceptance.

### Protection acceptance on 2026-12-19

[PR #131](https://github.com/wjhuang88/talos-plugins/pull/131) delivered the [read-only check](../releases/README.md#verify-repository-protections) at [`0f4c194c`](https://github.com/wjhuang88/talos-plugins/commit/0f4c194cc0bcfbace550c90d9e8629873d392287). Independent technical, security and API review covered the fixed GitHub reads, enforcement on both tag patterns, release environment, Actions permissions and failure cases. The maintainer authorized merging after checks. The [merge](https://github.com/wjhuang88/talos-plugins/commit/d41fb2bfce25b4cb17d065ea55c30cd7f4175031) preserved the reviewed tree.

GitHub blocked the PR while checks were pending. After all nine passed, [rule suite 5951293049](https://api.github.com/repos/wjhuang88/talos-plugins/rulesets/rule-suites/5951293049) recorded the change from `d590b955` to `d41fb2bf` on `main`. All four rules in [29980493](https://github.com/wjhuang88/talos-plugins/rules/29980493) passed without bypass, including the PR and required status checks. Live reads before and after the merge confirmed the corresponding protected commit and returned `settings_verified=true` and `publication_authorized=false`.

| Language build | Build record SHA-256 |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50481889289) | `5528067140913ef409447490006cc0dc25450f88973a677ef1b447a3dea95937` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50483241717) | `2dc898e7bfed632a522c8c3207e8985e135a13f19deb32e121fea18cce98a81f` |

All nine checks passed on each commit. Both runs passed the four offline protection tests. Three downloads per run matched all 20 files. The published Kit and CLI checked the disposable candidates in isolation. Five platform receipts per run confirmed both installation orders, restart, upgrade and rollback.

This releases [claim #130](https://github.com/wjhuang88/talos-plugins/pull/130). Keep [#80](https://github.com/wjhuang88/talos-plugins/issues/80) open for production custody and recovery, a restricted publisher, approval of each snapshot and qualification of actual draft and public downloads. No plugin tag, draft or release was created.

## Transfer one language snapshot

[Claim #122](https://github.com/wjhuang88/talos-plugins/pull/122) assigns wjhuang88 / Codex the transfer of approved public files to an existing GitHub draft and verification of draft and public downloads on merge. [Decision 016](../decisions/016-language-transfer.md) defines the operator boundary under #80. [Download acceptance](#download-comparison-acceptance-on-2026-12-19) released #119.

Deliver the operator script, tests, read-only CI coverage, README and [release procedure](../releases/README.md). Verify an explicit transfer against an isolated service double. Exercise both languages and the full renewal and recovery sequence with disposable signatures. Check download evidence with the Rust packager, released Kit and Talos. Record upload order, interrupted transfers, mismatches and actual limits. Require independent technical, security and API review, governance checks and CI before merge. Record the implementation and acceptance here before releasing the assignment.

This assignment excludes creating tags or drafts, configuring repository protections, changing write permissions, production signing and executing live transfers or publication. Keep #80 open for those decisions and real acceptance. Talos owns installation and user approval under [#1189](https://github.com/wjhuang88/talos/issues/1189).

### Local transfer exercise on 2026-12-19

[Claim #122](https://github.com/wjhuang88/talos-plugins/commit/19169037d21723f56abbe160f59e6183bbee9801) reached main before implementation. Use the [operator procedure](../releases/README.md#transfer-one-signed-language-snapshot) only on reviewed files. To repeat the offline tests, build the locked packager and disposable candidates as in [language CI](../../.github/workflows/language.yml), then run `python3 -B scripts/test_language_transfer.py -v`. This uses the real Rust packager and simulated GitHub requests.

On Linux the seven tests covered both languages, wrong review inputs including the initial root, occupied drafts, a changed inventory before and after the timestamp, lost acknowledgements, malformed responses, corrupt downloads, pagination and a stalled command. The [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/50446397171) supplied 20 files with build record SHA-256 `de9b7916fb95219b08f832ef876392bfbdaf30dbb7ea71acdb5b31ea5225667b`. A network-isolated run used fresh disposable signatures for each language, including renewal, withdrawal, a simulated repair and root rotation. All ten simulated drafts recorded the timestamp last. The 50 acknowledged files matched 150 file reads across transfer, draft recheck and public recheck. Each public copy restored byte for byte. The [published preview](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) Kit verified the packages and Talos checked installation and recovery in an isolated store.

Separately, GitHub CLI 2.108.0 retrieved the 519-byte macOS ARM Kit record and the 16,538,824-byte Linux x86_64 musl Kit binary from the Talos preview by numeric asset ID. Both matched their published SHA-256. These were read-only checks. No plugin tag, draft, upload or public download has been qualified on GitHub.

### Transfer acceptance on 2026-12-19

[PR #123](https://github.com/wjhuang88/talos-plugins/pull/123) delivered the [operator procedure](../releases/README.md#transfer-one-signed-language-snapshot) at [`2ffc9405`](https://github.com/wjhuang88/talos-plugins/commit/2ffc9405b8d222c353f6f573f1181fd6c88af87a). Independent technical, security and API review covered both read modes, upload order and interrupted transfers. The maintainer authorized the merge after review and checks. The [merge](https://github.com/wjhuang88/talos-plugins/commit/23a71fa70c55d6551f2694b3c0cbf28ef15c032f) preserved the reviewed tree. All five checks passed on both commits.

| Language build | First language in the transfer exercise | Build record SHA-256 |
|---|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50447451344) | Rust | `4ec9f3bd4a379431592a9eea0630655cf0713b8651779e4a4303ea1a2c0349f1` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50448047033) | Python | `cc47d433b1d651e29e72904c9dd5dfcb29827ac3a1092dfbf6e91c040d3a8c7e` |

Each build supplied 20 files. Installation, upgrade and rollback passed in both orders. We repeated the [isolated transfer exercise](#local-transfer-exercise-on-2026-12-19) on each set of downloads. For each build, ten simulated drafts recorded 50 acknowledgements with the timestamp last in each draft. All 150 file reads matched. All ten restored repositories matched the original bytes. The released preview Kit and CLI verified the packages and recovery using disposable signatures.

This releases [claim #122](https://github.com/wjhuang88/talos-plugins/pull/122). Keep [#80](https://github.com/wjhuang88/talos-plugins/issues/80) open for production custody, protected publication, real transfer receipts and qualification of draft and public downloads with the approved host. No live transfer took place.

## Check a GitHub download

[Claim #119](https://github.com/wjhuang88/talos-plugins/pull/119) assigns wjhuang88 / Codex the offline download check under [#80](https://github.com/wjhuang88/talos-plugins/issues/80) on merge. [Decision 015](../decisions/015-language-downloads.md) defines the review inputs, GitHub evidence and limits. The [plan comparison](#public-plan-acceptance-on-2026-12-18) released #111.

Document the Rust command in the README and [release procedure](../releases/README.md). Exercise both languages with disposable signatures. Cover draft and public snapshots, renewal with an unchanged package, signed withdrawal, repair, root rotation and mismatches in source, phase, tag, files and pins. Check rejection of incomplete or mixed evidence and linked inputs. Run locked tests, formatting, strict Clippy, governance, CI and download acceptance. Compare the restored repositories with the originals and test with the published Kit and host. Record the implementation, independent security and API review, checks and rehearsal limits here before releasing the claim.

Keep #80 open for protected publication, permanent custody and qualification of actual public downloads. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns host approval and installation.

### Local download check on 2026-12-19

[Claim #119](https://github.com/wjhuang88/talos-plugins/commit/0817192981ea4f55bc45c028dfe3f1265c84f3c8) reached main before implementation. Run `cargo test --locked -p talos-plugin-package --test author_sign` for the [download comparison](../releases/README.md#check-a-downloaded-github-snapshot) and restoration tests. The pagination test uses 201 small files to check missing pages and crossed asset IDs. It makes no claim about package eligibility.

The [main downloads](https://github.com/wjhuang88/talos-plugins/actions/runs/50442133872) matched 20 files with build record SHA-256 `0ed54e6c7fd3a3ba5b6876e93799f192639097068039049f8a3ad8ad4be38f8c`. A Linux rehearsal used temporary signatures and the published v0.12.0-preview.2 CLI and Kit in an isolated profile without network access. For each language test an initial export, renewal with the same payload, signed withdrawal, synthetic repair and root rotation. Compare simulated draft and public records independently with each staged inventory. All 20 comparisons matched. Changing the tag version, release ID, phase, source commit, root or inventory pin individually caused rejection in each case. All ten restored repositories matched the source bytes. Every restored package passed the Kit. Talos retained the disabled choice and the other language during recovery. Actual GitHub uploads, protection, custody and public downloads remain open under #80.

### Download comparison acceptance on 2026-12-19

[PR #120](https://github.com/wjhuang88/talos-plugins/pull/120) merged `14acd5f5073022b1d509600687d4aead4a9090c5` at [`5591eb1da373c9a15287dadb498b21704011018b`](https://github.com/wjhuang88/talos-plugins/commit/5591eb1da373c9a15287dadb498b21704011018b). Independent technical, security and API review verified the read-only check and the existing restore command. All 17 checks passed before the maintainer's merge decision. This releases [claim #119](https://github.com/wjhuang88/talos-plugins/pull/119).

| Language build | First language tested | Build record SHA-256 | Computer regression |
|---|---|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50442830136) | Python | `b408e5ce7dcdbc52cc503ecda0e24556fb913a0710274fbbe5ddc702951e08f5` | [50442830119](https://github.com/wjhuang88/talos-plugins/actions/runs/50442830119) |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50443370584) | Rust | `7192135870146cb4032a09867a811f770cd753cae5e2b6bb889268f9ee4e145d` | [50443370543](https://github.com/wjhuang88/talos-plugins/actions/runs/50443370543) |

Each set of 20 downloaded files passed the [offline rehearsal](#local-download-check-on-2026-12-19). For each build the check accepted 20 simulated GitHub records, rejected 120 individual changes to the reviewed values and restored all ten repositories byte for byte. The Kit and CLI verified the package and recovery behavior. Each Computer regression separately checked six fixture targets and five published CLI receipts. The Linux GNU check used the preview built from crates.io. No downloaded helper ran.

Keep [#80](https://github.com/wjhuang88/talos-plugins/issues/80) open for custody, tag and publication controls, timestamp upload evidence and qualification of real draft and public downloads. Follow the [operator procedure](../releases/README.md#check-a-downloaded-github-snapshot) using fresh evidence for each phase.

## Review both language plans

[Claim #111](https://github.com/wjhuang88/talos-plugins/pull/111) assigns wjhuang88 / Codex the offline comparison of the Rust and Python trial plans under [#80](https://github.com/wjhuang88/talos-plugins/issues/80) on merge. [Decision 013](../decisions/013-language-trial.md) defines the input, clock and limits. Claim #102 ended with the [asset handoff](#renewable-asset-acceptance-on-2026-12-18).

Add the comparison to the existing Rust packager. Document the command in the README and [release procedure](../releases/README.md). Use disposable inputs to test separate signing dates, renewal and root preparation boundaries, crossed keys and roles, malformed plans, links, expiry, withdrawal, repair and rotation. Verify the digests against the actual plans. Show that the individual signing and recovery commands remain usable. Run locked tests and Clippy, formatting, governance checks, the relevant CI and download acceptance. Record the implementation, review, checks and limits here before releasing the claim.

Keep [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) responsible for installation and trust. Keep #80 open for real custody, protected publication and acceptance of published downloads.

### Local trial comparison on 2026-12-18

[Claim #111](https://github.com/wjhuang88/talos-plugins/commit/e09b21f1a1b0d5ce9a3489fcb29dc34d1829b567) reached main before implementation. The [packager check](../releases/README.md#compare-the-public-signing-plans) uses only public inputs and one clock reading. Run `cargo test --locked -p talos-plugin-package trial_` to check leap day boundaries, early root expiry, crossed roles, links, withdrawals and rejection without a partial report.

The [language build](https://github.com/wjhuang88/talos-plugins/actions/runs/50328244308) supplied 20 files with record SHA-256 `9de73fbfa6dc55ccb8c37f7c4ba05e68b399aed47ad91f05e6a4682d5e134395`. A private offline Linux rehearsal used the published preview CLI and Kit and disposable signers. Set the two initial signing times 21 and 19 days before the exercise. Compare the plans after both initial exports and at each change. For each language renew on day 14, withdraw on day 15, install a synthetic correction on day 16 and rotate on day 18. Nine reports matched independent calculations and all ten exports matched reconstruction. In both withdrawal cases the comparison rejected an expired copy of the other plan. Individual signed withdrawals still worked. Recovery preserved disabled choices and the other language's files.

The [separate backup exercise](https://github.com/wjhuang88/talos-plugins/issues/80#issuecomment-7844559553) covered 16 disposable encrypted backups, loss of one root key and one targets key per language, and rejection of 12 exports or staging attempts with insufficient signatures. Real clean-device recovery and custody remain open.

### Public plan acceptance on 2026-12-18

[PR #112](https://github.com/wjhuang88/talos-plugins/pull/112) merged `d633c670203217185c0d0ec3bc34050d4985cc37` at [`29562d9a6dd9e8d88b493927a2effc564de79907`](https://github.com/wjhuang88/talos-plugins/commit/29562d9a6dd9e8d88b493927a2effc564de79907). Independent technical, security and API review checked the bounded public inputs, key separation, dates and failure behavior. The maintainer authorized the merge after all 17 checks passed. This releases [claim #111](https://github.com/wjhuang88/talos-plugins/pull/111).

| Language build | First language in rehearsal | Build record SHA-256 | Computer regression |
|---|---|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50329486192) | Python | `50aa8ebed90cf6a14146b433cfcaad60e0de772ae72fb3f56e37f39e2b2e3050` | [50329485871](https://github.com/wjhuang88/talos-plugins/actions/runs/50329485871) |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50330879744) | Rust | `098cc0ef0cecc9d597f08e5963b54c04dfe2505827e0f2e1183b46c1d19983e4` | [50330879624](https://github.com/wjhuang88/talos-plugins/actions/runs/50330879624) |

Each set of 20 files passed the [offline rehearsal](#local-trial-comparison-on-2026-12-18). For each run, nine reports matched independent date and digest calculations, ten exports matched reconstruction and the 32 initial and rotated key IDs were distinct. An expired peer blocked each paired check. Each language could still withdraw independently, then recover with a new version after the signed empty inventory. Both runs preserved disabled choices and the other language's files. The Computer regression covered six builds and five matching published CLI archives. GNU used the separate local check.

[Issue #80](https://github.com/wjhuang88/talos-plugins/issues/80#issuecomment-7845671009) stays open. The operator still needs to establish real custody, verify prior use of keys and actual signing times, protect publication and validate the public downloads with Talos. See the [trial limits](../decisions/013-language-trial.md).

## Single maintainer trial

On 2026-12-18 the maintainer requested a [one-person custody review](../proposals/official-language-signing.md#who-signs-and-who-renews), selected 30-day metadata with renewal every 14 days for the trial and chose [withdrawal before repair](../proposals/language-releases.md#recovery-before-a-previous-release-exists) for both languages. Keep #80 open. The release tools check roles and signatures. The operator must verify the calendar, independent storage and separation across IDs.

At [b037e410](https://github.com/wjhuang88/talos-plugins/commit/b037e4102d1788486bf4814624bb1e99d2f2f6bb), [build 50310739167](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739167) supplied twenty verified files with build record SHA-256 `74f32b09bff6cccb22d08b53468be074fc73a0cb83c2b2b66f45cd7e2abf5c0f`. The offline Linux x86_64 rehearsal used the [published CLI and Kit](#local-asset-checks-on-2026-12-18), sixteen distinct initial test keys and private stores. Repeat the [export and restore procedure](../releases/README.md#prepare-a-renewable-language-candidate) separately for Rust and Python. Set the three non-root expirations to the simulated signing day plus 30 days. Keep the original 365-day root through day 16.

| Simulated day | Eligible package | Signatures per ID | Check |
|---|---|---|---|
| 0 | 0.3.0 | 6 | Record the initial fingerprint and install |
| 14 | Same bytes | 4 | Renew with another pair of targets keys and reject the old index |
| 15 | None | 4 | Disable the ID, preview the withdrawal and then accept the new metadata |
| 16 | Synthetic 0.3.1 | 4 | Install in an empty store and the original store with its exclusion intact |
| 30 | Same successor | 8 | Replace all keys using both root thresholds and retain the initial pin |

Each export reproduced byte for byte. The ten staged inventories round-tripped. An empty store refused the withdrawn version. Preview left existing trust unchanged. Accepting the withdrawal on the released CLI advanced trust even though installation failed. Status reported `withdrawn` and rejected older evidence on recheck. Both repairs preserved the disabled choice and the other language. This exercise simulated expiry dates without advancing the clock. It did not test physical custody, backup restoration, unattended renewal, a real correction or public delivery.

## Renewable GitHub assets

[Claim #102](https://github.com/wjhuang88/talos-plugins/pull/102) assigns offline preparation and verification of flat GitHub assets to wjhuang88 / Codex on merge under [#80](https://github.com/wjhuang88/talos-plugins/issues/80). The [disposable rehearsal](#offline-acceptance-on-2026-12-17) expects six files. [#98](#offline-signing-acceptance-on-2026-12-18) supports one initial target, multiple roots, retained versions and withdrawal of the last target. Apply [decision 008](../decisions/008-github-releases.md#file-mapping) to the [decision 011](../decisions/011-language-release-signatures.md) export without changing the signed format.

1. Reuse the Rust release signer checks for an optional staging command. In a new private output retain publisher state and the repository. Prepare a separate flat directory containing only the exact public files. Bind the selected language, every basename, byte length and digest to an inventory digest for independent review. Preserve the existing export and author interfaces. No signing keys, state, extra files or receipts belong in the upload directory.
2. From a copy of the flat files, check that digest against an independent pin and reconstruct a new repository for the Kit and Talos. Retain every numbered root, the current targets, snapshot and timestamp files and all eligible targets including none after withdrawal. Refuse missing, extra, changed, linked or mixed assets and existing destinations. Require bounded reads, private single-writer staging, no partial destination and no changes to earlier exports. File equality alone grants no trust. Check freshness, root continuity and signatures with Talos.
3. Exercise both languages, renewal, rotation, retention, rollback, withdrawal and recovery using disposable keys. Run locked tests, format, strict Clippy, governance and producer CI. Compare actual downloaded inputs, original and reconstructed bytes, the pinned Kit and isolated published CLI results. Update the README, release instructions and this owner. Require independent technical, security and API review and maintainer authorization before merge. Stop on mismatch and preserve the previous export.

Keep #80 open. A tag, approved publication version, protected delivery, root custody, initial recovery decision and acceptance of public downloads require separate work. [#4](language-extraction.md) retains language builds. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns download policy, trust, installation and execution. No service, native target or starter set changes.

### Local asset checks on 2026-12-18

[Claim #102](https://github.com/wjhuang88/talos-plugins/commit/6ea4308f266b9e8eede237e183bf6a478045c9cd) was effective before implementation. Follow the [staging and restoration procedure](../releases/README.md#stage-and-restore-renewable-assets) with the detached signatures and an independently retained inventory digest. The first tests reproduced acceptance of a directory link with a trailing slash and a hard-linked signing input. The staging and restoration checks now reject linked inputs. Rust 1.99.0 passed 39 locked workspace tests, formatting, strict Clippy and the Windows MSVC cross-check with tests.

The [language build](https://github.com/wjhuang88/talos-plugins/actions/runs/50283531106) at that merge supplied twenty files with build record SHA-256 `b63dc4e7560ce1d181c85cad68993c867410586b491f306cdf5adec68bc294bd`. A separate process reconstructed the canonical inventory from each signed repository and compared it to the staged receipt. Fourteen copied asset sets matched the original public bytes after restoration. None contained publisher state. An altered timestamp and a wrong pin each failed without leaving a destination.

With networking disabled and an empty PATH, the [pinned Kit](../../.github/testkit-release.json) checked both versions of each language. The [published Linux musl CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) used the restored repositories and temporary trust for installation, renewal, rotation, withdrawal, recovery and rollback. The higher version was synthetic. Keep #80 open for the release handoff.

### Renewable asset acceptance on 2026-12-18

[PR #103](https://github.com/wjhuang88/talos-plugins/pull/103) delivered [`release-stage` and `release-restore`](../releases/README.md#stage-and-restore-renewable-assets) at [baec36f4](https://github.com/wjhuang88/talos-plugins/commit/baec36f4acc22348ad7e2d4e8b18aa8e93099334). Independent technical, security and API review covered this commit against [#102](https://github.com/wjhuang88/talos-plugins/pull/102). The maintainer authorized the merge after checks and review. The [merge](https://github.com/wjhuang88/talos-plugins/commit/ab214889eda7de3065533a7f1cbad5ba9b281835) preserved the reviewed tree. All twelve checks passed on both revisions.

| Revision | Language build | SHA-256 of the build record with LF endings | Computer regression |
|---|---|---|---|
| PR | [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/50285714711) | `a18ac63e57f2019b4e921074c9fcef393b4364422cbbf2e786edb0989fd155de` | [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/50285714568) |
| Main | [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/50287063332) | `5789a574f575473f054766e1263ca268624e3f44371445e108a6bbaa0577ba57` | [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/50287063315) |

Each build supplied twenty verified language files. Using disposable keys and the same [published Kit and CLI](#local-asset-checks-on-2026-12-18), we checked fourteen staged inventories and restored each repository byte for byte per build. Rust went first on the PR and Python first on main. Both languages passed renewal, dual-quorum rotation, withdrawal of the last target, recovery in new and existing stores, stale history rejection and rollback to a retained version. All seven Computer archives in each run matched the CI records. Linux x86_64 GNU and musl passed inactive installation and rollback without executing any downloaded helper. Five helper binaries matched across builds. The Windows binaries differed only in PE and debug timestamps and the CodeView GUID. Use the digest from the same run.

An extra offline check on the PR requested an absent 0.3.1 after renewing 0.3.0 and an absent 0.3.2 after withdrawing all versions. Each preview reported a block and left the store intact. After explicit approval, both installs failed while advancing trusted metadata. For both languages `talos bundle status` showed 0.3.0 as eligible after renewal and withdrawn after withdrawal. Its stored bytes stayed identical. The host rejected the older metadata. This check used restored files and no public endpoint.

Release claim #102. Keep #80 open. The [preview downloader](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/crates/talos-cli/src/bundle/transport/github.rs) derives the GitHub tag from the requested package version. Agree how clients obtain a new snapshot for an unchanged payload or a withdrawal before choosing production expiry times. Keep signing custody, first-release recovery approval, protected publishing and actual public download verification open.

## Renewable language candidates

[Claim #97](https://github.com/wjhuang88/talos-plugins/pull/97) assigns wjhuang88 / Codex the offline signing commands in [decision 011](../decisions/011-language-release-signatures.md) on merge. This continues #80 after #82 and [the staging receipts](#offline-acceptance-on-2026-12-17). [Language #4](language-extraction.md) retains the guest builds under #6. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) retains initial trust, retrieval and installed acceptance.

1. Prepare canonical role requests and export a signed repository for one reviewed language at a time. Reuse the external signature workflow. Keep its author identity checks intact. Reject crossed identities, wrong digests and notices, role or threshold errors, reused versions with changed bytes, predecessor mismatches and incomplete signatures. Preserve earlier exports on failure.
2. Test both languages with disposable keys. Check repeated export, renewal, dual-quorum rotation, withdrawal, correction, retention and rollback. Run format, locked Rust workspace tests, strict Clippy, governance and CI. Verify actual downloads with the pinned public Kit. Use isolated stores and the published CLI to check both IDs, consent and rejection of stale data. Record both revisions and exact digests.
3. Document the commands, state backup, signature handling, recovery and limits in the project README, release instructions and this record. Release this assignment after independent technical, security and API review, maintainer authorization and final verification. Keep #80 open for the release handoff. Do not use credentials, change host trust, create tags or publish.

### Local signing checks on 2026-12-18

[Claim #97](https://github.com/wjhuang88/talos-plugins/commit/ff3774f132cfceff415a9a052378d336cdce4ffc) took effect before implementation. The old producer returned its usage text for the first request. The new [offline procedure](../releases/README.md#prepare-a-renewable-language-candidate) passed 36 locked workspace tests, strict Clippy, format and the MSVC cross-check including tests with Rust 1.99.0. The tests cover the two identity sets, role thresholds, incomplete signatures, altered content and the empty withdrawal inventory.

The [twenty downloaded files](https://github.com/wjhuang88/talos-plugins/actions/runs/50275744843) at `840769aebaea4aa44f0c85b4183f04c2f34d39cc` matched build record SHA-256 `568a9b377dfd78bc00b36e3006f298c1f0caa52cf6568b751d4c921b50a56d71`. The [published Kit](../../.github/testkit-release.json) and the [Linux x86_64 musl CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) at `bd9248f79a5dab4fd004543553781aefd23b33de` ran with networking disabled and an empty PATH. The Kit checked both versions of each language with all three portable commands.

| Language | Original 0.3.0 SHA-256 | Synthetic 0.3.1 SHA-256 |
|---|---|---|
| Rust | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` | `d3e8b39221c1fa188e564752acfcfd592a0594c10351e30aaaecd492dea39167` |
| Python | `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` | `434183dead130701d085b9e2975703b949248f762a2f1a7367828ec25e695cb8` |

Using disposable external signers, fourteen exports matched independent reconstruction and a second export each. Both languages passed initial install, renewal, dual-quorum rotation, withdrawal of the only version and recovery with the synthetic version from an empty and an existing store. Preview preserved the earlier selection. Confirming withdrawal made the older copy unusable. A different publisher and crossed approval failed. The other language stayed unchanged. A separate two-version history passed explicit rollback. A second Rust packager build with changed notices rejected an old file as new input but renewed its previously authenticated digest. This rehearsal establishes no production custody or publication authority.

### Offline signing acceptance on 2026-12-18

[PR #98](https://github.com/wjhuang88/talos-plugins/pull/98) delivered `release-request` and `release-export` at [409c1688](https://github.com/wjhuang88/talos-plugins/commit/409c1688a5744a3fe4fd6c524c0cc0513fda2b5f). Independent technical, security and API review and the maintainer's merge decision cover that commit. The [merge](https://github.com/wjhuang88/talos-plugins/commit/36ae8d00877e89c84e19c8b73dee8fd4ea9e3630) preserved the reviewed tree. All twelve checks passed on each revision.

| Revision | Language build | SHA-256 of the build record with LF endings | Computer regression |
|---|---|---|---|
| PR | [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/50277484401) | `c9d7a4ab65ec47cd8e0e7e3f7d7314bd9623941b07f340697630f5f7e16a61d6` | [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/50277484137) |
| Main | [Language](https://github.com/wjhuang88/talos-plugins/actions/runs/50278561257) | `1623e9ffc1da97539d0d59aa231f748cd00e8b5ceefa4ed90cee08f022958810` | [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/50278561249) |

For each revision, the three language downloads matched all twenty recorded files and the four TBND digests above. The same published Kit checked the four inputs. Fourteen exports per revision matched independent reconstruction and repeated export. The published CLI repeated the installation, renewal, rotation, withdrawal, correction and rollback checks above, starting with Rust on the PR and Python on main. The six Computer archives and the signed repository matched their respective jobs. Both Linux CLIs checked inactive installation and rollback without running downloaded helpers.

Release the assignment from [#97](https://github.com/wjhuang88/talos-plugins/pull/97). Keep #80 open. Next, claim the mapping of renewable exports to [flat GitHub assets](../decisions/008-github-releases.md#file-mapping) and check the reverse mapping byte for byte, including numbered roots and withdrawal. The staging command for the disposable two-version rehearsal cannot qualify these exports. Production custody, protected publication, first-release recovery approval and acceptance of public downloads remain outstanding.

## First delivery

[Claim #82](https://github.com/wjhuang88/talos-plugins/pull/82) assigned offline staging to wjhuang88 / Codex. The [acceptance record](#offline-acceptance-on-2026-12-17) releases that assignment. Keep formal publication separate.

Prepare one flat GitHub Release directory for one language from a verified signed candidate. Match the tag to the ID and version. Include the metadata, exact archive and eligible rollback targets. Exercise Rust and Python separately with the existing disposable CI inputs. Keep the synthetic higher version visibly test-only. The release pipeline must never publish these files as production.

1. Check a clean checkout using the locked producer and the [language CI procedure](../language-ci.md). Keep the existing build output intact. Require an empty output location. Reject a missing, unexpected, duplicate, linked, changed, mixed or foreign file. Verify names, lengths, digests and role relationships. Match every output byte to its input.
2. Verify reconstructing the repository from flat assets byte for byte. Use the current Kit qualification for the original bytes. Record a Talos check of both independent candidate releases in separate private stores with one language per request. Test rejection, upgrade and rollback with disposable trust. Keep release credentials and repository write access out of PR jobs.
3. Update the README, CI guide, release instructions and this record. Record source, commands, tested host and Kit, downloaded artifacts and independent review. A failed preparation leaves no publishable partial result. Keep existing public releases unchanged.

Limit this assignment to an offline staging command, tests, candidate CI and documentation. Production signing, a publisher job, tags, repository settings, publication, native programs, starter membership and other platforms remain outside the assignment. Require fresh review and a separate maintainer decision for implementation. If a candidate fails, suspend the staging step and continue retaining the original signed repository.

## Offline candidate on 2026-12-17

The [claim](https://github.com/wjhuang88/talos-plugins/pull/82) reached main at [941a3959](https://github.com/wjhuang88/talos-plugins/commit/941a3959c35ffe2ea877bc8a6afad9c96b60e815). A clean Linux build using Rust 1.99.0 passed formatting, both individual guest tests, locked workspace tests, strict Clippy and archive checks. Run the [rehearsal commands](../../README.md#rehearse-github-release-assets) after signing, then repeat the [round trip](../language-ci.md#offline-release-rehearsal).

Tested the clean local build and the three [main downloads](https://github.com/wjhuang88/talos-plugins/actions/runs/50012948364) separately. The latter matched the 20 checked files with build record SHA-256 `df7a3d8999ec72b36da1135ce6530aa8aa71bf266a71214f56ae876e07ab86e2`. For each build, both flat directories reconstructed the signed repositories byte for byte. The [candidate Linux x86_64 musl Kit](https://github.com/wjhuang88/talos/actions/runs/50009967798) with digest `a5cd2b7804a7fcc6bd855c39d869b2a08a32510008e6222736ad3c7f49bed182` passed nine inputs. The locked Linux x86_64 GNU [Talos build](https://github.com/wjhuang88/talos/commit/13230ee8a4d7da797b7b8bf21bd2c7f24c138886) used an empty PATH, no network and separate private stores. It rejected a wrong root before writing, verified and installed each 0.3.0 inactive, upgraded to the synthetic 0.3.1 and returned to the original digest after fresh approval. The downloaded originals were `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` for Rust and `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` for Python.

## Offline acceptance on 2026-12-17

[#83](https://github.com/wjhuang88/talos-plugins/pull/83) merged [e2b9f329](https://github.com/wjhuang88/talos-plugins/commit/e2b9f3299b39fb725309310ed575c91a0c5644f8) at [2f32e709](https://github.com/wjhuang88/talos-plugins/commit/2f32e709b6c89da6862a39a98a39e32ab73aa181) after [independent review](https://github.com/wjhuang88/talos-plugins/pull/83#issuecomment-7801038898) and a [separate maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/83#issuecomment-7801206697). Five checks passed on each commit, including the seven staging tests in the build job.

| CI run | SHA-256 of the 40-line record with LF endings |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50017749500) | `077472b153aa53fc5f0bec3504021e5ebb5d13197d014ac66cc10db8d414a55d` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/50019071013) | `798b69e96a74d2b9ab52fef4c89b01a2b591f10a1fd5e37374e7fc791b063fb7` |

For each run, the three downloads matched all 20 entries. Check the two root fingerprints against the signing step of the same run. The eight development files and four targets matched the earlier main build. The disposable keys and metadata change between builds. Both language directories each reconstructed six files exactly. The same Kit and Talos builds passed all nine Kit inputs and repeated the isolated wrong-pin, install, upgrade and rollback checks on both runs. No release attachment, startup request or production trust was tested. Keep #80 open.

## Release handoff

The maintainer chose [withdrawal before repair](../releases/README.md#language-release-units) for both first releases. The [trial](#single-maintainer-trial) exercised both IDs with temporary keys. A production incident still needs evidence for the affected ID, withdrawal, user exposure and corrected version.

No plugin Release exists at intake. Keep #80 open for permanent root custody and renewal, protected publication, use of the [pinned Kit](../../.github/testkit-release.json), approval of each production candidate and acceptance of the real downloaded bytes. Reuse this channel for each approved starter package when Talos provides a compatible profile. Keep languages on demand and simulated Computer fixtures out of setup. [Additional platforms](distribution-followup.md) are deferred.
