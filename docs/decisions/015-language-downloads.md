# 015 Compare one language download with a reviewed GitHub release

Status: Accepted under [#80](../tasks/github-releases.md#check-a-github-download) in [#119](https://github.com/wjhuang88/talos-plugins/pull/119). Effective at [08171929](https://github.com/wjhuang88/talos-plugins/commit/0817192981ea4f55bc45c028dfe3f1265c84f3c8) for offline qualification.

[Decision 008](008-github-releases.md) requires checking the draft and the public download. The existing CI example has exactly two targets and one root. A renewable snapshot can retain an older package, add numbered roots or withdraw all targets. The [inventory digest](../releases/README.md#stage-and-restore-renewable-assets) identifies the exact files, but does not identify a release, tag or source revision.

## Evidence for one snapshot

Add a read-only check to the Rust packager. Take the language, numeric snapshot version, release ID, draft or public phase, full source commit, initial root SHA-256 and asset inventory SHA-256 from the independent review. Require a tag that already exists at the time of the check. Compare the exact tag and its resolved commit in [Git tag output](https://git-scm.com/docs/git-ls-remote) with the review. A release's target branch alone cannot identify the source. Support lightweight and annotated tags.

Use fresh, separately collected [release details](https://docs.github.com/en/rest/releases/releases#get-a-release) and [all pages of release assets](https://docs.github.com/en/rest/releases/assets#list-release-assets) from the fixed plugin repository. Check release identity, phase and tag. Compare each uploaded asset's name, length and SHA-256 with the flat download and the approved inventory. For a public release check the exact download address used by Talos. Check the initial root separately. Reuse restoration limits and file checks. Keep the snapshot tag independent of signed role numbers and eligible package versions.

Read bounded regular files in stable private directories without links. Reject missing, extra, duplicate, malformed, mixed or mismatched evidence. On failure exit nonzero without a partial report or echoing input contents. On success report the reviewed identity, digests and counts. Keep evidence outside the assets. The check has no network, publishing or installation side effects.

## Acceptance and limits

Capture evidence directly from GitHub for each phase. Keep the same reviewed pins across both checks. File equality cannot prove the authenticity or completeness of a saved response, protection of a tag, or upload order. Record timestamp upload last in the publishing log. Qualify the restored files with the pinned Kit and Talos. Talos verifies signatures, freshness, policy and trust history. On a mismatch stop qualification and retain the prior verified release. On regression revert the new check and resume manual comparison under decision 008.

Use disposable signatures and recorded or simulated responses for rehearsal. Production custody, publication credentials, tags, the publishing job and approval of a real release remain separate.
