# Sign an independent language package offline

Use this procedure for **one independent portable language ID**. Start with a [verified unsigned TBND](../README.md#package-your-own-language). The packager accepts public keys and raw signatures. The signer and its private key stay outside this program. An operator must authenticate your identity and initial root independently. No Talos account or signing server is required.

Work in a private directory with a reliable clock. Keep other writers out. Finish one update before starting another. Use a new output name for every operation. Do not put the output inside the input directories or a previous export. The procedure assumes you control the local filesystem, directory parents and your retained history.

## Prepare the inputs

For the [plain-text example](../examples/plain-text/README.md), start in the example's work directory. Put only the files you want users to install or roll back to in `files/`. Give each the name `ID-VERSION-portable.tbnd`. Keep an empty `signatures/` directory for each new release.

```sh
mkdir files signatures
cp example-solo-1.0.0.tbnd files/example-solo-1.0.0-portable.tbnd
sha256sum files/example-solo-1.0.0-portable.tbnd
```

Confirm the version, language and complete file digest against the three Kit checks. Preserve the approved inputs and results. The packager compares the full digest, exact producer manifest and frame structure. The Kit checks the decompressed entries and guest. Repeat the checks after any rebuild.

Select a separate set of Ed25519 public keys for each role. The public value is the raw 32-byte key in lowercase hex. Protect root material offline with independent backups. Assign enough signers to survive loss of a device. Plan renewal before the earliest expiration. Shorten the validity of frequently used online roles according to the distribution schedule.

The following is a template for `plan.json`. Replace all angle-bracket values. The role thresholds here are for a disposable rehearsal. Choose your actual thresholds with the signers.

```json
{
  "bundle_id": "example-solo",
  "language": "example",
  "previous": null,
  "roles": {
    "root":      {"expires": "<UTC>", "keys": ["<ROOT_PUBLIC>"],      "threshold": 1},
    "snapshot":  {"expires": "<UTC>", "keys": ["<SNAPSHOT_PUBLIC>"],  "threshold": 1},
    "targets":   {"expires": "<UTC>", "keys": ["<TARGETS_PUBLIC>"],   "threshold": 1},
    "timestamp": {"expires": "<UTC>", "keys": ["<TIMESTAMP_PUBLIC>"], "threshold": 1}
  },
  "versions": {"1.0.0": "<FILE_SHA256>"}
}
```

Save the reviewed plan as **compact JSON with object keys sorted recursively**, without spaces. One final LF is optional in this plan only. Use UTC whole seconds such as `2030-01-02T03:04:05Z`. Each SHA-256 is 64 lowercase hex digits without a prefix. Reject duplicate fields before serialization. For example, with a reviewed in-memory object, Python's `json.dumps(plan, sort_keys=True, separators=(",", ":"))` produces the required text. No Python interpreter is needed by the packager.

## Request and collect signatures

```sh
./talos-plugin-package author-request plan.json files signatures root.body
sha256sum root.body
```

The file is the exact canonical role body. The JSON report on standard output gives its role, version, expiration, digest, Bundle ID, predecessor digest, verified signer IDs, current policy and any prior root policy. Match the digest and all policies. Have each signer independently reconstruct the body from the approved inputs and check the entire plan, predecessor and expected public files.

The key ID is the lowercase SHA-256 of the following compact object after substituting the public key. Exclude the newline.

```json
{"keytype":"ed25519","keyval":{"public":"<PUBLIC>"},"scheme":"ed25519"}
```

Have the external signer sign the **exact file bytes** using pure Ed25519. Do not sign the printed digest, add a newline, prehash or wrap the body. Return exactly 64 raw signature bytes per signer as `signatures/ROLE.KEYID.sig`. An external signing device may require format conversion outside the packager. Never place private key material in the plan, repository, signature directory or build.

Rerun `author-request` with a fresh destination until the role reaches its threshold. The same role and body are returned until then. Once the threshold is met the next invocation moves to the next role. Confirm the role from the report before handing out any file. Collect each role's signatures before the next command.

```sh
./talos-plugin-package author-request plan.json files signatures targets.body
# Collect targets signatures.
./talos-plugin-package author-request plan.json files signatures snapshot.body
# Collect snapshot signatures.
./talos-plugin-package author-request plan.json files signatures timestamp.body
# Collect timestamp signatures.
./talos-plugin-package author-export plan.json files signatures release-1
```

The snapshot signs the version, length and SHA-256 of the full targets envelope. The timestamp does the same for the snapshot. If a child changes, including an extra signature, discard dependent signatures and request the changed bodies again. An incomplete quorum cannot export. An unknown, premature, invalid or stale signature is an error. When all roles are signed, use `author-export`.

## Keep the right records

| Output | Handling |
|---|---|
| `release-1/repository/` | Verify the public contents before distribution. Share only this subtree, with numbered roots, current numbered targets and snapshot, timestamp, and hash-prefixed eligible files. |
| `root_sha256` | Confirm against the exact `repository/metadata/1.root.json`. Give operators this original digest, your identity and the Bundle ID over a separately authenticated channel. Preserve it across rotations. |
| `release-1/state.json` and `state_sha256` | Keep the complete export privately and retain the verified state digest independently. Back up every plan, signature set and approved input. The digest authenticates publisher continuity for the next update. |

Use the [operator checks](https://github.com/wjhuang88/talos/blob/507ae02e617cf272a2abf61f50ad32f2ffe9145a/docs/reference/OFFLINE-BUNDLES.md#independent-publishers) from the host. Verify a fresh installation and a continuing installation separately. Installation leaves the guest inactive. Independent publishers cannot use the official managed language selection path.

## Renew or rotate

Start a fresh signature directory. Put the latest independently retained `state_sha256` in `previous` and pass the matching export directory and digest to **every** request and export. For example, with an unchanged root, start with targets.

```sh
./talos-plugin-package author-request next.json next-files next-signatures next-targets.body release-1 "$STATE_SHA256"
# Collect targets, snapshot and timestamp signatures using the same predecessor.
./talos-plugin-package author-export next.json next-files next-signatures release-2 release-1 "$STATE_SHA256"
```

All three non-root versions advance together, including for renewal. Changing any role's keys or threshold, or extending root expiration, creates the next numbered root. Start with a root request in that case. Meet both the prior and new root thresholds over that body. A shared key counts once under each applicable policy. An unchanged root keeps its exact bytes and requires no new signatures.

Keep each rollback version in `versions` and `files/`. Remove a version from both to withdraw it. An empty map and empty directory withdraw all versions. Offline operators learn withdrawals when they receive the new metadata. Reintroduce a version only with its original bytes. Build changed content under a new version.

Each role accepts 1 to 8 distinct keys. No key is shared across roles. Each threshold must be positive and attainable. Up to 16 signatures fit a root during replacement. The tool allows 33 roots including the initial root, 256 eligible targets, 4,096 distinct lifetime release versions, 128 MiB per TBND, 256 MiB of eligible files together and 1 MiB per plan, state or metadata file. Reserve rotations for key changes and root renewal. Plan a separately reviewed transition before reaching a limit. The host can follow at most 32 new roots from the initial pin.

## Check the operator result

See the [published Kit and CLI checks](tasks/independent-authors.md#published-kit-acceptance-on-2026-12-18). Ask operators to check `preview.blocked` even when an offline install preview exits successfully. With an expired timestamp, obtain renewed metadata and verify it under the original root. A blocked preview offers no installation. Approval can still preserve authenticated trust progress. Inspect `talos bundle status ID` before retrying.

## Recover

On any error, withhold publication. Keep the last verified export and compare it with your independent records. A failed write can leave a hidden staging directory after an interruption. Ignore it and retry in a new destination once all writers have stopped. Never promote an incomplete output. Preserve every prior publication. Rehearse restoration using disposable keys.

If the latest digest is unknown, stop. A tool given an older valid digest cannot identify a fork. If a signer is lost, rotate with the remaining quorum before relying on the new policy. Without the old quorum, stop updating and notify users independently. Do not truncate history, lower a threshold unilaterally or replace the original root as a continuation.

See [decision 006](decisions/006-external-author-signing.md) and [acceptance](tasks/independent-authors.md#external-signing-assignment) for scope and release gates.
