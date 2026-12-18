# 013 Check the two language signing plans before a trial

Status: Proposed under [#80](../tasks/github-releases.md#review-both-language-plans). Effective only for the offline trial after review and merge of [#111](https://github.com/wjhuang88/talos-plugins/pull/111).

[Decision 011](011-language-release-signatures.md) checks each publisher independently. One person preparing both languages can accidentally reuse a key across two otherwise valid plans. Checking the latest public plans together also gives the maintainer two independent renewal dates. Keep separate versions, files, signatures and histories. Do not couple signing, withdrawal or recovery for one language to the health of the other.

## Inputs and output

Add a read-only `talos-plugin-package release-check-plans RUST_PLAN RUST_UTC PYTHON_PLAN PYTHON_UTC` for the [trial schedule](../proposals/official-language-signing.md#who-signs-and-who-renews). Use a stable private directory and the existing bounded canonical plan reader with the link checks from staging. Read two public plans only. The operator supplies each recorded signing time separately, in UTC to whole seconds. Compare those times with independent records. Neither the plan nor this command can prove when a signature was made.

Require the correct reserved language and ID in each position, the existing release role counts and thresholds, and 16 distinct valid public keys across both plans. Validate the version and digest fields, including the previous state digest when present. An initial plan must name a target. An update may propose an empty list for withdrawal. Use the plan digest to identify the exact input bytes reviewed, including any permitted final newline.

For each language require targets, snapshot and timestamp to expire exactly 30 days after its stated UTC time. Report the next renewal at day 14 and the root preparation date 90 days before root expiry. For an initial plan use a 365-day root. For updates require a remaining root lifetime of at most 365 days as of the stated time. A retained root can expire before the next renewal. Report the earlier of root and metadata expiry. Treat a day as 86,400 seconds. Use the local UTC clock to distinguish a renewal due, root preparation due and expiry. Refuse a future signing time or an expired role. Reject malformed or inconsistent inputs with a nonzero exit, no partial report and no reproduction of input text. For valid plans print one JSON report with both identities, plan digests and dates, without key data. A due date is a reminder for the maintainer. It does not revoke a valid installation.

## Limits and recovery

This comparison covers the two supplied plans. Check retired keys, every prior publication, the actual custody and backup paths and the independently approved fingerprints separately. Keep signature, artifact and history verification in the [existing export workflow](../releases/README.md#prepare-a-renewable-language-candidate). On a mismatch recheck both plans and the source of the dates before proceeding. A time-critical withdrawal still uses the individual signing workflow. On regression revert the new command and resume the manual comparison. Keep production custody, publishing and Talos admission separate.
