# Look up plugin versions

Request [the current JSON index](https://raw.githubusercontent.com/wjhuang88/talos-plugins/main/docs/releases/index.json)
to check which packages are available. To reproduce an earlier result,
replace `main` in the URL with the full plugin repository commit ID.
The [file history](https://github.com/wjhuang88/talos-plugins/commits/main/docs/releases/index.json)
lists reviewed snapshots. Each release keeps its own versioned URL.

```sh
url=https://raw.githubusercontent.com/wjhuang88/talos-plugins/main/docs/releases/index.json
curl -q --proto '=https' --max-time 20 --max-filesize 131072 -fsS "$url" |
  jq -e 'select(.schema_version == 1 and .repository == "wjhuang88/talos-plugins")
    | [.packages[] | select(.id == "talos-language-rust" and
      .target == "portable" and .channel == "stable")]
    | select(length == 1) | .[0] | {id, version, target, channel, bytes, sha256}'
```

This example displays information for a person. A compatible host still
needs its own reviewed URL and digest, explicit user selection and normal
verification. The index cannot authorize an installation, grant trust,
change saved choices, withdraw a file or trigger an update. Fetch it only
on explicit request. A cached index can lag the public releases. The
[Talos integration](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499)
uses fixed installation pins and makes no runtime request to this file.

## Contents

The current 30 rows cover [21 languages at 0.1.0](languages-0.1.0.md),
[Rust and Python at 0.3.2](languages-0.3.2.md), the two retained
[0.3.0 previews](language-0.3.0.md) and five Computer previews.
The Windows x64 row lists 0.2.0. The two macOS and two Linux rows list 0.1.0.
Select `portable` for a language. Select an exact host target for Computer.

| Computer target | Device evidence and limits |
|---|---|
| `x86_64-unknown-linux-musl`, `aarch64-unknown-linux-musl` | [AT-SPI checks](computer-0.1.0-linux-musl.md) |
| `aarch64-apple-darwin` | [Apple Silicon AX evidence across host revisions](computer-0.1.0-macos.md#scope-of-approval) |
| `x86_64-apple-darwin` | [Secondary support without interactive AX coverage](computer-0.1.0-macos.md#scope-of-approval) |
| `x86_64-pc-windows-msvc` | [0.2.0 actions and host requirements](computer-0.2.0-windows.md#source-and-device-evidence). [Original 0.1.0](computer-0.1.0-windows.md#download-and-verify) for legacy sessions. |

The Windows versions share a host protocol and ABI. Check the bundle
version and entry point as well. Talos v0.12.0-preview.5 cannot activate
0.2.0. The [I436 action path](computer-0.2.0-windows.md#isolated-execution-and-rollback)
requires a trusted local build. Do not change an existing 0.1.0 pin
based on this lookup.

The [GNU preview](computer-0.1.0.md) remains historical. Local Browser
fixtures and synthetic package versions have no entry. A Computer
preview in this list does not imply automatic retrieval, device access
or identical coverage on all targets. The original signed Rust and
Python previews retain their [separate expiry and recovery rules](language-0.3.0.md#deadlines-and-recovery).

## Schema 1

The UTF-8 JSON object is at most 131,072 bytes. Its only fields are
integer `schema_version` (1), `repository` (`wjhuang88/talos-plugins`)
and a nonempty array `packages`. A row is unique by the exact tuple
`(id, target, channel)`. The producer compares the three numeric
parts of each version within that key. Neither release date nor
GitHub's repository-wide latest flag determines the result.

| Field | Meaning |
|---|---|
| `id`, `target`, `channel`, `version` | Bundle ID, exact target, `stable` or `preview`, and numeric `major.minor.patch` string without leading zeros. Preview is a separate channel. |
| `source`, `tag`, `tag_sha` | Full 40-digit commit ID, exact tag and 40-digit Git object ID. The original language previews have annotated tags. Other entries use direct tags. |
| `release_id`, `asset_id`, `asset`, `url` | Positive GitHub IDs, exact TBND filename and versioned HTTPS URL under `https://github.com/wjhuang88/talos-plugins/releases/download/<tag>/<asset>`. A native release can have two targets with distinct assets. |
| `bytes`, `sha256` | Positive length and 64 lowercase hexadecimal digits for the entire download. |
| `published_at`, `attested_payload_sha256` | UTC publication time and SHA-256 of the verified GitHub release statement payload. Verify the release and file directly when checking provenance. |
| `tbnd_version`, `manifest_schema` | TBND v1 with schema 3 for portable archives and schema 4 for native ones. |
| `host_protocol`, `symbol_protocol` | Inclusive integer `min` and `max` (both 1). Symbol protocol 1 for languages, JSON null for Computer. |
| `component` | One object with the same `id`, exact `capability`, `capability_version` string (1.0.0), `carrier` and integer `abi`. Language uses `language.<id suffix>`, `wasm` and 2. Computer uses `computer`, `helper` and 1. The component's `bytes` and `sha256` describe its uncompressed executable. |
| `secondary_support` | Boolean, true only for the Intel Mac preview. Read the platform record before relying on it. |

A client should suppress results on oversize or invalid data, a duplicate
key or field, an unknown schema or unexpected repository. Never offer
an unknown or incompatible entry. Check ID, target, requested channel,
protocols, carrier, ABI, version, lengths and digests. Never substitute a
preview or a different architecture. Two package versions may have the
same executable digest. Compare the complete TBND for installation.
Follow the [host decision](https://github.com/wjhuang88/talos/blob/a2033645cf417ab26c6a656a9039caa325619e59/docs/decisions/153-direct-releases.md)
for approved installation inputs.

## Maintain the index

The [generator](../../scripts/release_index.py) reads only reviewed files
pinned by SHA-256. It needs no network, credentials or build artifacts.
The stable inputs pair each [0.1.0 manifest](languages-0.1.0.json) and
[0.3.2 manifest](languages-0.3.2.json) with its
[0.1.0](languages-0.1.0-verification.json) or
[0.3.2](languages-0.3.2-verification.json) public verification.
The [first preview snapshot](previews-2026-12-29.json) retains the seven
original supported previews. The [Windows receipt](previews-2026-12-30-windows.json)
adds one verified version to that history. Only the higher Windows
version appears in the current index.

For a new release, first check the immutable public tag and assets,
download each file anonymously, verify the GitHub proofs and inspect
the TBND with the pinned Kit. Archive a new versioned manifest and
receipt without changing previous ones. Give independent batches distinct
filenames even if they share a version. Register the file hashes in
the generator and update the [expected coverage](../../scripts/test_release_index.py)
in the same review. Recheck compatibility for any change of protocol,
carrier, support or packaging. If a release is withdrawn, review a
change to the eligible inputs and notify the host owner separately.
An index change cannot revoke an installation.

From the repository root, regenerate in a temporary file and run the
same offline check as CI.

```sh
set -eu
tmp=$(mktemp)
python3 -B scripts/release_index.py --render > "$tmp"
cp "$tmp" docs/releases/index.json
python3 -B scripts/release_index.py
python3 -B scripts/test_release_index.py
git diff -- docs/releases/index.json
```
