# Use GitHub Releases for official Bundles

Status: Accepted under [#80](https://github.com/wjhuang88/talos-plugins/issues/80) in [#82](https://github.com/wjhuang88/talos-plugins/pull/82) at [941a3959](https://github.com/wjhuang88/talos-plugins/commit/941a3959c35ffe2ea877bc8a6afad9c96b60e815). Publication requires a separate decision.

## Channel and ownership

The maintainer selected GitHub Releases in `wjhuang88/talos-plugins` for initial publication and retrieval, including approved packages during first setup. Publish each language independently on demand. Keep Talos and Test Kit versions independent. The [additional channel study](../tasks/distribution-followup.md) follows separately. Its regional checks remain outstanding.

GitHub provides [named release assets](https://docs.github.com/en/rest/releases/assets). Keep one immutable [tag per package version](../proposals/language-releases.md#one-tag-per-bundle-id-and-version), `bundle-<id>-v<version>`. An approved host release points to a specific tag. Avoid `latest`, branch names and unversioned archives. Rehearsal tags are names in a local directory only. GitHub automatically generated source archives have no role in installation.

## File mapping

Use one release per signed repository snapshot. Flatten only the two known directories. Preserve every byte and use each original basename as the release asset name. The signed logical target name and custom schema 2 stay unchanged.

| Local signed path | Release asset |
|---|---|
| `metadata/N.root.json` | `N.root.json` for each numbered root |
| `metadata/timestamp.json` | `timestamp.json` |
| `metadata/N.snapshot.json` | `N.snapshot.json` |
| `metadata/N.targets.json` | `N.targets.json` |
| `targets/<sha256>.<id>-<version>-<target>.tbnd` | `<sha256>.<id>-<version>-<target>.tbnd` |

For production, stage a complete draft, check individual digests and upload the signed timestamp last. Verify the exact files before making the release public and repeat after publication. Keep the retained eligible versions in the same snapshot. Preserve every earlier tag. Renew metadata through a new reviewed release with a fresh patch version before expiry. A host still pinned to an expired snapshot must stop and obtain a current approved version. Never overwrite a published file, reuse a tag, alter a trust floor or repack a signed target.

## Trust and failure

The plugin repository owns signed assets and approval of the publisher. Talos owns reliable HTTPS retrieval, including GitHub's asset redirect. The initial root fingerprint comes from independent trusted configuration. A valid GitHub URL alone cannot establish that trust. Never save a temporary download URL in records or request credentials from the user. Tool requests have separate permissions.

Keep the formal [release checks](../releases/README.md) and approval of first-release recovery. A compromised release requires signed withdrawal, a newly reviewed version and fresh validation. Preserve previously verified local selections for recovery where signed policy permits. Until production custody and renewal are approved, exercise the mapping with disposable test inputs only.
