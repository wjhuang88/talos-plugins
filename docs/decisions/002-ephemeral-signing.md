# 002 Ephemeral signing for language candidates

Status: Accepted upon independent review and [#29](https://github.com/wjhuang88/talos-plugins/pull/29) merge for [#26](https://github.com/wjhuang88/talos-plugins/issues/26). This decision grants no publication authority.

## Contract and threat model

Pin [Talos ADR-117](https://github.com/wjhuang88/talos/blob/5fedefd9e0c9fbe0bfac22011041eba57aad9bcd/docs/decisions/117-signed-offline-bundle-installation.md) and [ADR-116](https://github.com/wjhuang88/talos/blob/5fedefd9e0c9fbe0bfac22011041eba57aad9bcd/docs/decisions/116-portable-language-archives.md). Only these public formats, the documented host commands and immutable artifacts cross repositories. A valid test signature establishes consistency with a disposable root. It cannot establish an official release or an operator trust decision.

Produce a disposable repository from the exact language ZIP that passed the producer checks. Keep the real archive at its original version and digest. Generate one higher patch version for upgrade and rollback tests from the same provider and notice bytes with only the manifest version changed. This test version is local to the disposable repository. It reserves no official tag, release name or trusted root.

## Signature and storage policy

Use four independent Ed25519 signing keys generated from OS entropy within one process. Discard the keys after the run. Do not load production keys. Do not write, print, cache, retain or upload private material. Use the Ed25519 library's strict verification against the corresponding public keys. Emit canonical JSON for the closed ASCII profile and check the shared key ID vector. Keep this dependency outside both WASM guests. A separate producer implementation exercises interoperability with the host verifier. Keep the production trust engine and platform selection with Talos.

Generate fresh UTC expirations, consistent snapshots and the required length and SHA-256 links. Verify all roles and targets against the generated root and expected input before export. Reject inconsistent IDs, duplicate targets, expired roles, broken signatures and changed files. In a fresh private output directory write only public roles and the two hash-prefixed ZIPs. Write timestamp last. Publish no partial output on failure. Report the public root digest separately for test comparisons. A digest delivered alongside a repository is insufficient for official trust.

Run only with read access to repository contents in pull requests. Retain public artifacts briefly for independent host verification. Do not invoke a Talos checkout, reach into private APIs, access signing services or create a release. On failure discard the candidate and regenerate it with new disposable keys. If qualification regresses, revert the signing change while retaining the existing deterministic unsigned archive workflow. Production custody, official releases, regional mirror upload, native qualification and the final producer switch need separate decisions and evidence.
