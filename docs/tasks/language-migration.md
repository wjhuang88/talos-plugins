# Deliver the remaining language guests

Status: In Progress

[Claim #199](https://github.com/wjhuang88/talos-plugins/pull/199) assigns
the 21 local guests to wjhuang88 / Codex on merge. Retain the assignment
through producer verification and Talos handoff.

[Claim #198](https://github.com/wjhuang88/talos-plugins/pull/198) covered
[planning](https://github.com/wjhuang88/talos-plugins/issues/197#issuecomment-8114881188).
The [implementation request](https://github.com/wjhuang88/talos-plugins/issues/197#issuecomment-8122377566)
selects [I003](../iterations/I003-language-guests.md) for local delivery.

[Plugin #197](https://github.com/wjhuang88/talos-plugins/issues/197) is the
receiving issue for [Talos #616 / LANG-004](https://github.com/wjhuang88/talos/issues/616).
Keep the completed [Rust and Python handoff](language-extraction.md#current-language-handoff)
under #4 closed. The proposed [L1 position checks](../backlog/active/language.md)
remain separate.

## Responsibilities

| Owner | Scope |
|---|---|
| Plugin repository | Guest source, grammar integration, queries and fixtures, licenses and notices, independent portable packages, producer CI and verification of each package with the pinned Test Kit. |
| Talos | Public contract, canonical IDs and routing, Test Kit maintenance and release, installation, permissions, compatibility, installed-host acceptance, default distribution and decisions to retain or retire built-in grammars. |

## Inventory on 2026-12-27

At [Talos 6310b9a3](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/crates/talos-text/src/languages.rs),
the registry lists 24 canonical IDs. The [feature list](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/crates/talos-text/Cargo.toml)
and [identity tests](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/crates/talos-text/tests/language_identity.rs)
cover 23 built-in grammars with `code-intelligence` enabled. Of these,
`rust` and `python` already have guests, leaving 21 for evaluation.
Talos recognizes `yaml` and its file extensions but has no built-in YAML
grammar. Adding one would require a separate capability decision.

These batches group related checks. Record a decision for each ID separately.
Talos decides independently which built-in grammars to keep.

| Proposed batch | Canonical IDs | What to compare |
|---|---|---|
| 1 | `go` | Compare the existing built-in control with a separately selected guest. |
| 2 | `javascript`, `typescript` | Keep JSX and TSX with their respective languages. Treat `.mjs` as a file extension only. |
| 3 | `c`, `cpp` | Check the distinct `.h` and `.hpp` routes and shared declaration patterns. |
| 4 | `java`, `kotlin`, `c-sharp`, `dart`, `swift` | Compare type and member declarations and each language's import syntax. |
| 5 | `bash`, `powershell`, `lua`, `php`, `ruby` | Check script extensions and function definitions against language-specific fixtures. |
| 6 | `json`, `toml`, `sql`, `html`, `css`, `markdown` | Separate rendering checks from query expectations, including valid empty results. |

Follow [ADR-123](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/docs/decisions/123-language-capabilities.md).
Distinguish file extensions, aliases, available grammars, operations a build
can attempt, installed packages and active providers. Record actual results
for highlighting, definitions, references, symbols and imports individually.

## Why Go comes first

Go has one file extension and no extra aliases. The
[Talos lockfile](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/Cargo.lock)
pins `arborium-go` 2.18.2, matching the Arborium version in the
[guest workspace](../../languages/guest/Cargo.toml). Only Rust and Python
have guest features today. The [session probe](../../scripts/check_language_sessions.py)
already uses Go alongside both guests.

Preserve the [existing unselected Go control](../language-ci.md#check-four-cli-entry-points).
In a separate future case, explicitly select Go alongside Rust and Python.
Verify the chosen provider through dispatch evidence as well as the result.
Keep an unrelated built-in usable. Check that revoking the Go choice restores
the agreed route without changing the other selections.

## Planning baseline

The [Talos owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8115304575)
confirmed the same 21 IDs. Keep the original guest queries and the host
permission boundary. Record each package independently before handoff.

For a future candidate, use [decision 004](../decisions/004-language-packages.md)
and the [pinned Test Kit](../../.github/testkit-release.json) as the existing
baseline. Build each selected language independently from a clean, locked
workspace. Produce one portable TBND v1 with a schema 3 manifest, ABI 2
WASM module, license and notices per language. The current Kit is
`0.12.0-preview.2`. Confirm its applicability to each new language.
Record the clean source revision, module and package digests, license review,
producer CI, positive and negative Kit checks and the Talos installed result.

The [Talos migration plan](https://github.com/wjhuang88/talos/blob/6310b9a3cea881b2f7138b2c528f0b715b62f917/docs/backlog/active/LANG-004-language-provider-composition-migration-closure.md)
keeps distribution, compatibility, upgrade, downgrade, offline recovery,
static parser removal and size evidence with the host. Grammar retirement,
releases and changes to defaults remain outside this claim.
