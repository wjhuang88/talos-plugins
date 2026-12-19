# 016 Transfer one approved language snapshot to a GitHub draft

Status: Accepted for the operator procedure under [#80](../tasks/github-releases.md#transfer-one-language-snapshot) at [19169037](https://github.com/wjhuang88/talos-plugins/commit/19169037d21723f56abbe160f59e6183bbee9801) in [#122](https://github.com/wjhuang88/talos-plugins/pull/122). Review the implementation separately. Publishing, provisioning access and approving production inputs require separate maintainer decisions.

## Why

[Decision 008](008-github-releases.md) requires the signed timestamp to arrive last. [Decision 015](015-language-downloads.md) compares downloaded files with approved inputs after the fact. A matching inventory cannot tell the operator which request completed first. A bulk upload can run concurrently, and looking up a draft by tag can select a different release ID. The [GitHub asset API](https://docs.github.com/en/rest/releases/assets#upload-a-release-asset) accepts a file body under the numeric release ID and returns its identity and digest.

## Operator procedure

Use a separate operator script in this repository with the release team's GitHub CLI, Git, Python standard library and locked Rust packager. Reuse the packager's checks and the [existing evidence layout](../releases/README.md#check-a-downloaded-github-snapshot). Keep the packager offline and keep these operator tools out of Talos and installed packages. Stop on missing prerequisites. Revisit these tools if the publisher moves away from GitHub.

Only an explicitly authorized operator in a private, stable, single-writer workspace may transfer public files to an already authorized, empty draft. Establish tag and publication protections, custody, the exact signing and recovery approvals, and released Kit and host verification first. Keep signing material and private publisher state away from the transfer. Use a trusted checkout and installed tools. Do not grant write credentials to PR jobs.

1. Require the independently reviewed language, snapshot version, numeric release ID, source commit, initial root and inventory digests. Check the staged files with `release-restore`. Transfer from its verified copy. Check the exact tag, repository, draft identity and empty inventory before the first upload. Require an explicit upload selection. Keep draft and public checks read-only.
2. Use fixed GitHub endpoints for `wjhuang88/talos-plugins`. Compare the upload URL with the expected release before use. Send one file per request. Record each attempt and acknowledged asset ID, name, size and digest in order. Check the remote inventory before sending `timestamp.json` alone as the final upload. Stop on the first error or uncertain result. Preserve the log and partial draft for review. Never overwrite, retry an upload automatically or delete an asset.
3. Download the completed draft into a fresh directory and repeat the read-only comparison after a separate publication decision. Retrieve the complete release and paged asset list and match the remote files by numeric ID. Bound transfers, use local verified names and run `release-check-download` for both phases with the same review inputs. Reject missing, extra or changed evidence. Retain the receipts outside the public files. Recheck the public tag URLs with the actual host before announcing the package.

A single writer and a stable tag are operational requirements. The service provides no multi-request transaction. An upload that lost its reply may have reached GitHub. Review the draft independently before deciding how to recover. Preserve prior tags, inventories and signing history. On regression stop transfers and revert the script. Retain the existing offline commands.

## Verification

Use an isolated GitHub test double with disposable signatures, the real packager and no live writes. Cover both languages, metadata renewal, signed withdrawal, recovery and root rotation. Verify order, both download phases and stops on wrong pins, mixed identities, occupied drafts, bad responses, partial uploads and interrupted transfers. Keep live validation of protections, upload order, public downloads, host trust and installed acceptance under [#80](../tasks/github-releases.md) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).
