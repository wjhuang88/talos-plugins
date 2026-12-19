# 017 Protect publication of official language snapshots

Status: Proposed in [#130](https://github.com/wjhuang88/talos-plugins/pull/130) for [#80](../tasks/github-releases.md#protect-language-publication). Requires independent technical and security review. This is an infrastructure change.

## Scope and rationale

[Decision 016](016-language-transfer.md) requires a stable tag and an approved operator. At the preflight for `d0476d24` the repository had no protected branch, rulesets, release environment or immutable release setting. A successful build alone cannot preserve the tag or restrict who publishes. Keep GitHub Releases as the first channel under [decision 008](008-github-releases.md). Apply the following controls to `wjhuang88/talos-plugins` only.

- Protect `main` against deletion and force pushes. Require a pull request, resolution of review threads, a merge commit and the `Language delivery` check from GitHub Actions. Keep the independent technical review and maintainer decision in the PR. The sole maintainer cannot approve their own GitHub PR, so require zero GitHub approval votes. No bypass actor. Check base and head again at merge.
- [Layer two tag rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets#about-rule-layering) for `bundle-talos-language-rust-v*` and `bundle-talos-language-python-v*`. Only the repository owner may create these tags. Prohibit updates and deletion without exceptions, including for the creator. If GitHub rejects the individual owner exception, stop that step and record the gap. Do not expand it to all writers. Check the exact version and resolved commit separately.
- Configure the [environment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) `language-release` for branch `main` alone. Require the maintainer as reviewer. In the single-maintainer trial the initiator can review. Require separate evidence of disabled administrator bypass before release. These controls apply only to jobs referencing the environment. Keep the Actions default token read-only and PR approval disabled. Review the restricted publisher and all its permissions separately.
- Enable [immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) for future releases across this repository, including future native releases. Finish and verify attachments in draft before publication. Release descriptions can change and whole releases can still be deleted. Preserve signed history and recovery evidence independently.

## Validation and recovery

Use the existing operator prerequisites from decision 016 for a read-only command. Use fixed GitHub API reads, no signing material and no settings changes from the command. Test it offline with fixtures, then compare real settings and a protected merge. Fail on missing or inconsistent evidence. Keep explicit manual checks for controls the API cannot establish. Never treat a settings report as proof of publisher identity, independent key recovery, build qualification or permission to publish.

Recheck settings before each approved transfer. Administrators can alter policy after inspection. If settings drift or block legitimate work, stop publication, preserve tags and evidence, compare the before and after records, and obtain review for a targeted correction. Revert the checker on regression without silently disabling protections. No change to Talos, installed packages, signing roles or user permissions.
