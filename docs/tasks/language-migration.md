# Deliver the remaining language guests

Status: Direct releases verified, claim released

## Direct release handoff

On 2026-12-28 the [approved job](https://github.com/wjhuang88/talos-plugins/actions/runs/52220047183) published
all [21 language packages](../releases/languages-0.1.0.md#packages) as
regular, immutable GitHub Releases. Each has one versioned portable
TBND. The [source](https://github.com/wjhuang88/talos-plugins/commit/e58c22266f9bf43112a4d1ac2663632e52fcfb46)
reproduces every [accepted package](#local-producer-receipt).
The [release manifest](https://github.com/wjhuang88/talos-plugins/blob/7535cd755d30e9a9dadf748322750de5853f81f0/docs/releases/languages-0.1.0.json)
has SHA-256 `0aa7ddb097a1d8e47998eda5474ab5e0ba2119f9afcf1e61731de926a9b4b523`.
The [verification results](../releases/languages-0.1.0-verification.json)
bind the downloaded files and attested statements to the release and
asset IDs. Use the [download check](../releases/languages-0.1.0.md#download-and-verify-one-package)
to verify one. See the [trust and recovery limits](../releases/languages-0.1.0.md#trust-and-recovery).

[PR #203](https://github.com/wjhuang88/talos-plugins/pull/203) merged at
[7535cd75](https://github.com/wjhuang88/talos-plugins/commit/7535cd755d30e9a9dadf748322750de5853f81f0).
Independent security and API reviewers checked the manifest, publisher,
workflow and all draft downloads. The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/52216083782)
passed 22 selected jobs. The reusable workflow skipped duplicate
governance. The [claim](https://github.com/wjhuang88/talos-plugins/actions/runs/52213952129)
and [publisher](https://github.com/wjhuang88/talos-plugins/actions/runs/52217732188)
main builds passed all nine jobs. CI reproduced the original Clang
21.1.8 module and package digests and kept the additional guests outside
the Rust and Python upload list. The public files match the Clang 23.1.7
[host acceptance](#final-local-handoff), including its recorded limitations.

[I004](../iterations/I004-language-releases.md#delivery) ends the
assignment under [#202](https://github.com/wjhuang88/talos-plugins/pull/202) with both
[#197](https://github.com/wjhuang88/talos-plugins/issues/197) and
[Talos #616](https://github.com/wjhuang88/talos/issues/616) open.
The [host owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8138584311)
verified the public archives with
[Talos dd20fff6](https://github.com/wjhuang88/talos/commit/dd20fff63b7a3cb8043ca0aa1257fc0c4bd4973f)
on Linux x86_64 GNU. The release CLI SHA-256 was
`42eff0c48c2a7a2c8b297f5b1b3efd9041cce93dafd6de2b60cc472249a9cfe2`.
See the [explicit selection checks](../releases/languages-0.1.0.md#host-check-of-the-public-files)
for the scope and limits. The temporary publisher is retired.
Talos owns direct installation, defaults and any later retirement.
The release leaves built-in providers and the Rust and Python 0.3.0
previews intact.

The separate [Rust and Python handoff](regular-languages.md#public-handoff)
added two regular 0.3.2 downloads. The [host owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499)
verified both upgrades and independent rollback on Linux x86_64 GNU and musl
at [863887a2](https://github.com/wjhuang88/talos/commit/863887a25fa764ccb2e5eb11595481c5385616fd).
The [version index](../releases/index.md) covers all 23 regular language
packages. Host installation still depends on the individual pins in
each CLI build. Keep #197 and Talos #616 open.

## Direct release assignment

[Claim #202](https://github.com/wjhuang88/talos-plugins/pull/202)
assigned wjhuang88 / Codex the direct release work at
[7c38d698](https://github.com/wjhuang88/talos-plugins/commit/7c38d69897aed5e854e5890e16d957ec1bed056d).

The [new request](https://github.com/wjhuang88/talos-plugins/issues/197#issuecomment-8136549395)
selects [I004](../iterations/I004-language-releases.md) for 21 regular
GitHub Releases. [Decision 027](../decisions/027-direct-language-releases.md)
records the limits and delegated environment review. Each file must match
the [approved digest table](#local-producer-receipt) and the [host receipt](#final-local-handoff).
Keep [#197](https://github.com/wjhuang88/talos-plugins/issues/197) and
[Talos #616](https://github.com/wjhuang88/talos/issues/616) open. Host
integration and built-in retirement remain with Talos.

Independent security and API review of the I004 release inputs confirmed
structural checks and byte equality for all 21 archives and 63 development
files. The separate [publisher review](#direct-release-handoff) covered the exact drafts.
The [first Windows check](https://github.com/wjhuang88/talos-plugins/actions/runs/52209349009/job/161452009024)
on `af3c84e9` completed the Computer rollback, then encountered Windows
sharing error 32 while deleting the temporary CLI. The lock owner is
unknown. The next revision clarifies the scope of the I003 notes and
retains the same tests and cleanup requirements.

The [revised claim checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52211994192)
passed all 22 selected jobs. See the [release record](../releases/languages-0.1.0.md)
and [manifest](../releases/languages-0.1.0.json) for the clean rebuild,
source CI, original host evidence, draft transfers and recovery.
Each public download matches the approved bytes for that language.

## Earlier assignments

[Claim #199](https://github.com/wjhuang88/talos-plugins/pull/199) assigned
the 21 local guests to wjhuang88 / Codex at
[aecd5e81](https://github.com/wjhuang88/talos-plugins/commit/aecd5e8164627e31b908b12dd7625151501feb4b).
[PR #200](https://github.com/wjhuang88/talos-plugins/pull/200) delivered
[I003](../iterations/I003-language-guests.md) on the plugin main branch
at [70617f02](https://github.com/wjhuang88/talos-plugins/commit/70617f02483a9c5c81c725b5ff7ccb1d3eccae84).
The assignment ended after [producer verification](#mainline-verification)
and the [installed handoff](#final-local-handoff). Both trackers stay open
for further decisions. I003 covered local packages only.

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
`rust` and `python` already had guests, leaving 21 for I003.
Talos recognizes `yaml` and its file extensions but has no built-in YAML
grammar. Adding one would require a separate capability decision.

These batches group related checks. Record a decision for each ID separately.
Talos decides independently which built-in grammars to keep.

| Batch | Canonical IDs | What to compare |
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
[guest workspace](../../languages/guest/Cargo.toml). At intake only Rust and
Python had guest features. The [session probe](../../scripts/check_language_sessions.py)
already used Go alongside both guests.

Preserve the [existing unselected Go control](../language-ci.md#check-four-cli-entry-points).
In a separate case, explicitly select Go alongside Rust and Python.
Verify the chosen provider through dispatch evidence as well as the result.
Keep an unrelated built-in usable. Check that revoking the Go choice restores
the agreed route on a new selection without changing the other providers.
Do not switch providers during a failed request.

## Planning baseline

The [Talos owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8115304575)
confirmed the same 21 IDs. Keep the original guest queries and the host
permission boundary. Record each package independently before handoff.

Use [decision 004](../decisions/004-language-packages.md)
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
releases and changes to defaults were outside the I003 assignment.

## Local producer receipt

[I003](../iterations/I003-language-guests.md) built the 21 guests from
[85f3048cf9228c47764d2659785b2b747a23832c](https://github.com/wjhuang88/talos-plugins/commit/85f3048cf9228c47764d2659785b2b747a23832c).
Each ID selects one `talos-language-<id>` 0.1.0 bundle and component,
`language.<id>` 1.0.0, ABI 2, symbol protocol 1 and host protocol 1.
Use `<id>/` for trusted local development or the separate
`talos-language-<id>-0.1.0-portable.tbnd` for ordinary installation.
I003 added no defaults, signed targets or public downloads.

Two clean Linux x86_64 checkouts ran the
[producer commands](../language-ci.md#reproduce-the-local-set), one
with a fresh Kit download and one with cached inputs offline. Both used
Rust and Cargo 1.99.0, Clang and LLVM ar 23.1.7, Python 3.14.10,
Node.js 26.15.1 and separate locked release builds for
`wasm32-unknown-unknown`. The single-language Go example reproduced
the same files. The 21 modules total 64,427,571 bytes. The 21 ordinary
TBND files total 9,977,615 bytes. Each can be installed independently.

| Input or output | SHA-256 |
|---|---|
| [Cargo.lock](../../Cargo.lock) | `e01be2d04496df12c56701d5d9087738fd4f064df8c6d8b5dc8cc39cd845703a` |
| [Linux x86_64 musl Kit](../../.github/testkit-release.json) 0.12.0-preview.2 | `005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f` |
| `providers.json` | `7a53880b92e459540797f1adb6f3523559a10d724c826ecc5239e75e95d054ea` |
| `SHA256SUMS` | `1bc53f04e72603726ae4c79f9483c5c736bb5e9093c1ecfe0afdbd2490eef43e` |

The two output trees matched byte for byte. Each checksum list covers
21 TBNDs, 63 development files, `source.txt` and `providers.json`.
The following digests identify these local outputs. A run at another
commit records its own source and checksums.

| ID | WASM bytes | WASM SHA-256 | TBND bytes | TBND SHA-256 |
|---|---:|---|---:|---|
| `go` | 1396676 | `55cbead158c7034fbcbb0cfec853ca59668119f901b6146c6d7ebd9f1c96ac6d` | 390781 | `da56be8159a8bdb2d9bc273544754336ab37d5d48685703b75f3e3f08c78b4f2` |
| `javascript` | 1592541 | `47e96cb15b372c329e1d793f189585eae634824349ac35d19f3e154bdebc1327` | 403965 | `f684d365b01172b9e417b49a1562cab90d6cecace92cb8b3c4a2638834006a1a` |
| `typescript` | 2627960 | `07da01d16b0c6e8579d0ecb46c0615bba53adbe1c53bee9d314cc4fb9f5a9a72` | 478895 | `bdb10c87cac705ec4865fd362f99fc30ee7bc08ac59625e87c19d207495b55b6` |
| `c` | 1819589 | `7d4630d7152b43bad8dbad581c6c548891baac1f2c32eb2a99dfb4f9bd91dafe` | 413979 | `e1e1c59f4dd7bd5a0ef0f7b25e9d55dc803a4c31e2302f9d8736981831110402` |
| `cpp` | 6630067 | `4691d04c4140c59e22c53f4fa996f216567807c73d677a896bc1fd1e22360ddb` | 649564 | `6c8040547a78d56f4e96df93d54014e1ac1fe689c75d2506e00ee9e07dacbcc0` |
| `java` | 1597336 | `658ba156d01d5f7bfb3b11b82f8160b5a764a9bb700f974af4d19f150b5fd87b` | 401554 | `e2329705fbd6ed7d80be900c969a9bca67d3524fbb2b515fea68f4777afbbb3f` |
| `kotlin` | 6676451 | `5d7546acc96bcb088a014818fc08b1a7bb3a56288a721b0684efa09b6500d9d8` | 611286 | `f1b481ee40e3b9f10a786ca49f3b8ce75a05ea28d4aef32fd6b596400f49d8fe` |
| `c-sharp` | 6297814 | `9a5211731bca48827c4fb8bc5c931b2934247a3503efdca20e27c09539915b08` | 571686 | `147b9683d0977e32561c0ecb5a02b37e91042e86ecc79894999e3f5eb68ea27d` |
| `dart` | 2163188 | `dec39e463d75bb739d4e21dc889f4555e9e291015a623e39f79f779a556dbef9` | 446531 | `043cb407e23f9515052dcf56c3d4e028904b7feb0bddb6dce2e3b9d248a4bce8` |
| `swift` | 4579330 | `ce7903b1cd80c096a1e650d4b562acf4c7c37f75dd7a0b92620be215a73a9827` | 588516 | `dd600923e4b4bc25dc7b9a7f85ce04a95340d119ed042d376552c7e44c328f2e` |
| `bash` | 2597006 | `e46ead7b447c982cf0252c1cd7f15e44f92115263f2399d455b4be5886ac5c36` | 516212 | `f4288c1ae901879dfd0a0784a7aac785b04b18f6131f516ec6428c90d286b9c5` |
| `powershell` | 2264010 | `6cdf975c64b66cf85a4672b84b7ed51a5c46d302049f13083460bc281365af81` | 436449 | `3ac6aa5a1411b1b249411151a4b46b9a2642cc166fcb26c2f0ff654c73796280` |
| `lua` | 1233344 | `5f8590c6fbc308cc132eee277545dddf5056e033b3524f68dc23be29e3e38318` | 371720 | `9ce4587d2035f1b33ecb6d716bddea2107a9561e0577b6dadccd4dc72cb9adcf` |
| `php` | 2234640 | `bb2c8e531f61aa479a2edda7e967fbd107fc17b05c08bc3a338eaa15dfa3c755` | 445063 | `8add88615860010c874fedfc2fd8628daf4ecad892c6342a2b5a8bec7234a06a` |
| `ruby` | 3312816 | `639b4b980acc6e367a2f9e7302c3094a45a45a8672383a5b5827d3d224846c1b` | 486627 | `93787f43313b981fdf551769d337ab4fee47a46a489d06727a74e2c0c361e3dd` |
| `json` | 1187294 | `c66538435999138e6d72c8dcf502a98e489bb62bbf1d68ce07c6e7b4022d9322` | 361877 | `818a7fcd2abe1a189e746becc2ee5311c1978addde69bcf0f969041927202f3f` |
| `toml` | 1206723 | `d0c7be152e2b9218d3d360b9f7a02cd37a9ea3ec2791dc09e00541f5bdd3214e` | 366731 | `bb54744442052262f9b937414f0a6feaebdbfa9c5fbbd86356148976daedc85c` |
| `sql` | 10886188 | `c0f4b78f2d6e26cebf98278bce4ada5e731b06693821af2a6e2cad7e61639b6a` | 882688 | `61cff60df2147387d7280cb43798d3ef25b205b53b28f7815bc1f4d16076d80b` |
| `html` | 1201608 | `3881cec62b41630d09148db1a19b33d63cbb35fd8e368c71ff41c917b164c6f6` | 366437 | `75fdb7044bcddc9dd9d9d126ffc6c3837f67c2c8c1f642be9282375e3555efc7` |
| `css` | 1327961 | `9d08a927287443e53f9053babf81d296babaf5504883c1470751b03799915066` | 377761 | `3d206bb3b9ab890da83915f04eda833f86aa66e327e1125c60dfaf2dafccd79a` |
| `markdown` | 1595029 | `059c5ce5c555a98445d40731308a5f8647970805f793750727316089745962c9` | 409293 | `ba4ed688ffa125df0f3d0218fea181fab9a443344064d12fdc6aa256e39df7a6` |

### Producer checks

The [runner](../../scripts/test_local_languages.py) compared the Cargo
module, both directory manifests and the independently decoded TBND v1
with a schema 3 manifest, one component and two assets.
The [download check](../../scripts/verify_published_kit.py) matched
the Kit record and tag to
[bd9248f7](https://github.com/wjhuang88/talos/commit/bd9248f79a5dab4fd004543553781aefd23b33de).
Both runs produced these results.

| Check | Per language | All guests |
|---|---:|---:|
| Kit `verify` accepted the directory and TBND | 2 | 42 |
| Kit `verify` rejected a stale directory digest, truncated file, wrong provider, changed license and changed notices | 5 | 105 |
| Producer rejected changed assets even with recomputed digests | 2 | 42 |
| Producer refused local IDs in its release signing command | 1 | 21 |
| WASM refused 24 other IDs for highlights and symbol listing | 48 | 1,008 |

The wrong-provider package had a valid envelope and updated digest.
Kit `validate` accepted all 21 before `verify` rejected each language
mismatch. The [Kit probe](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/crates/talos-plugin-testkit/src/main.rs)
uses `42`. The [compiled guest checks](../../scripts/check_language_wasm.mjs)
also require no imports, a single request per instance, the protocol
version, source size limits and exact responses on 26 fixtures. These
cover 360 token ranges including UTF-8 boundaries and 104 symbol queries.
The [symbol](../../languages/guest/src/symbol.rs) and
[query](../../languages/guest/src/symbol_queries.rs) files are unchanged
from the claim baseline.

### Results by language

These are the observed counts on the first
[fixture](../../scripts/language_fixtures.json) for each ID. Definition
gives the line for `sample` or `null`. References count the separate
`find_references` result. Retain empty results, duplicates and existing
query omissions. No new semantic coverage is implied.

| ID | Spans | Symbols | Definition | References | Imports |
|---|---:|---:|---:|---:|---:|
| `go` | 9 | 1 | 4 | 2 | 2 |
| `javascript` | 17 | 1 | 2 | 2 | 4 |
| `typescript` | 25 | 1 | 2 | 2 | 4 |
| `c` | 12 | 0 | null | 2 | 0 |
| `cpp` | 10 | 0 | null | 2 | 0 |
| `java` | 14 | 3 | 2 | 2 | 1 |
| `kotlin` | 28 | 0 | null | 0 | 2 |
| `c-sharp` | 23 | 3 | 2 | 2 | 0 |
| `dart` | 20 | 0 | null | 2 | 3 |
| `swift` | 13 | 1 | null | 0 | 1 |
| `bash` | 5 | 0 | null | 0 | 0 |
| `powershell` | 5 | 0 | null | 0 | 0 |
| `lua` | 14 | 1 | 2 | 2 | 0 |
| `php` | 9 | 1 | 3 | 2 | 1 |
| `ruby` | 12 | 0 | null | 2 | 0 |
| `json` | 4 | 0 | null | 0 | 0 |
| `toml` | 6 | 0 | null | 0 | 0 |
| `sql` | 11 | 1 | null | 2 | 0 |
| `html` | 17 | 0 | null | 0 | 0 |
| `css` | 9 | 0 | null | 1 | 0 |
| `markdown` | 2 | 0 | null | 0 | 0 |

The other five cases exercise JSX, TSX, mixed Swift, HTML with style and
script blocks, and a Markdown Go fence. The isolated guests returned
19, 24, 36, 11 and 5 spans respectively. Independent comparison with
the full host grammar set matched 24 of the 26 cases. In the last two
cases the full set produced 20 and 11 spans. A single selected grammar
does not provide the same secondary highlighting inside embedded content.

### Swift highlighting

Compiling the entire Swift highlight query exhausted the default host
fuel even for `42`. The first [21-guest build](https://github.com/wjhuang88/talos-plugins/commit/e27912c6c9d1425d520817e4f9d8709f6b5ffbb1)
passed the Kit probe after omitting impossible root types. Five mixed
examples of 93, 150, 181, 191 and 319 bytes still exhausted the budget.
Its Swift file with SHA-256
`0c9b1593db24a42174755977d3488226f41040cc73abee4e1ba1452c4d60524b`
is superseded. The remaining 20 packages are identical.

The [correction](../../languages/guest/src/swift.rs) evaluates five
named identifier paths during a bounded tree walk. It preserves the
capture names and pattern indices, leaves the other 64 patterns with
Tree-sitter and uses the original injection, local and normalization rules.
The [native tests](../../languages/guest/src/swift/tests.rs) compare raw
captures and flat tokens on 14 cases, cover all five paths and check
excessive depth separately.

A local probe used `WasmLanguageProvider` from
[Talos 58ac3a64](https://github.com/wjhuang88/talos/blob/58ac3a645e80180d1f5e333df35384108615247c/crates/talos-text/src/wasm_provider.rs)
with the original 2 billion fuel and 500 ms deadline. The compiled modules
matched all 26 highlight fixtures. In 398 Swift calls on 397 distinct
inputs, the revised module under these limits matched the full query
executed in a separate WASM instance without the host budget. The
comparison included the five failures, incomplete syntax, Unicode and
[combined declarations](../../languages/guest/src/swift/mixed.swift).
Independent API review also matched 239 Swift cases against native
Arborium. These are sample results. An exhausted budget still makes
that operation unavailable.

### License and review record

Independent license review compared the [parser inventory](../../package/language-notices/inventory.tsv)
with 23 locked Arborium 2.18.2 archives and upstream MIT texts.
Each isolated target tree includes 19 common dependencies. The
[notice selection](../../package/src/local_language.rs) includes C for
C++, JSDoc for JavaScript, JavaScript and JSDoc for TypeScript, and
CSS, JavaScript and JSDoc for HTML. Markdown also needs HTML, TOML
and YAML along with the HTML dependencies. These credits do not register
additional providers. The 21 final license and notice payloads match
the reviewed build byte for byte.

Keep the [Microsoft scanner credit](../../package/language-notices/powershell.txt)
and [Apache license](../../package/language-notices/nvim-treesitter.txt)
for the adapted Kotlin and Markdown queries. Arborium records no Ruby
source commit. Its grammar, scanner and highlight query matched
[ab6dca77](https://github.com/tree-sitter/tree-sitter-ruby/tree/ab6dca77a8184abc94af6e3e82538741b5078d63)
byte for byte. The [Ruby notice](../../package/language-notices/ruby.txt)
identifies this as a reference revision.

Review also identified two compatibility issues. The
[author regression](../../package/tests/author_archive.rs) preserves
existing author IDs and renewals under [decision 005](../decisions/005-independent-author-archives.md).
All [shared version files](../../scripts/test_plugin_ci.py) now select
the three package workflows. The default Rust and Python 0.3.2 modules
and archives match the pre-implementation build at `b000f59d`. The
workspace passed 73 tests, 11 isolated Rust and Python guest tests,
formatting, Clippy with warnings denied and the existing archive and
signing checks. The first full run at `0caf5f2e` stopped after
verification because the Kit record shadowed the inventory writer.
The [workflow](../../.github/workflows/language.yml)
now checks the source, 86 entries and all listed digests. Independent
API review reproduced the complete inventory after the correction.

Independent security review rebuilt `85f3048c` offline in a third clean
checkout. All files matched. In 49 Swift cases the native and WASM
results matched across 1,215 tokens. A separate probe used the
Talos runtime library at `58ac3a64` because the pinned Kit has no
cancellation option. Both forms of all 21 guests returned
`WasmRequestError::Cancelled` for an already cancelled token. Two
delayed Swift cancellations also returned this error. All 42 requests
with fresh tokens then succeeded. This covers the runtime library only.

## Installed host checks

The Talos owner used [58ac3a645e80180d1f5e333df35384108615247c](https://github.com/wjhuang88/talos/commit/58ac3a645e80180d1f5e333df35384108615247c)
on Linux x86_64 GNU with Rust 1.99.0. `cargo build --locked -p talos-cli --bin talos`
produced a CLI with SHA-256
`182a71195a788faf28f8b5b87cce0261111eae642c75e2a95ab0fd1e57ced1b5`.

- The [first Go package](https://github.com/wjhuang88/talos-plugins/commit/40cb0a5a32457648b02befccb26ecb427bfef624)
  matches the Go row above. The host verified `PortableArchive::release_guest`
  and `install_bundle`. Across 16 print, pipe, inline and RPC sessions,
  24 Go dispatches matched the built-in controls for all four queries
  with the existing RPC path prefix. Four additional sessions covered
  selection order and removal alongside the public Rust and Python 0.3.0
  modules, with TypeScript still built in. TUI rendering preserved the
  Chinese text and returned 16 spans on the host sample. Denial caused
  zero calls. Limits and disabling the guest caused no fallback. A new
  selection restored Go. The existing omission of method `Other` remains.
- On [e27912c6](https://github.com/wjhuang88/talos-plugins/commit/e27912c6c9d1425d520817e4f9d8709f6b5ffbb1)
  the host checked all 86 entries against `providers.json` with SHA-256
  `0806aa0ac1e030c7cb6b99f2d96b377827cc7874e11396ca7fb8b61c4094f00e`.
  It confirmed the installed bytes of all 21 packages, valid highlighting,
  84 queries matching the built-ins, no fallback on stop, continued access
  to unrelated built-ins and restoration after rebuilding. Nine Swift
  samples matched native rendering. See the [final handoff](#final-local-handoff)
  for the check of the revised Swift file.

## Mainline verification

[PR #200](https://github.com/wjhuang88/talos-plugins/pull/200) merged at
[70617f02](https://github.com/wjhuang88/talos-plugins/commit/70617f02483a9c5c81c725b5ff7ccb1d3eccae84).
The merge tree matched the reviewed head `0c5aab7c`. Only documentation
changed after [the recorded producer](#local-producer-receipt).

A clean offline build of the PR head used a different checkout, Cargo
home, build target and output path, all containing spaces. It checked
the 103 cached crate archives against the lockfile. The 21 TBNDs and
63 development files matched the recorded files byte for byte. Only the
source revision and the inventories binding it changed. Another probe
read the 21 ordinary files through `PortableArchive::release_guest` at
`58ac3a64` and executed their bytes through `WasmLanguageProvider` with
the unchanged limits. All 26 highlight results, 104 source query results
and 63 refusals for other languages or symbol protocol versions matched.

The [PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52136335634)
passed all 22 selected jobs. The reusable language workflow skipped
its duplicate governance job as designed. On the merged commit
[Language](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264823)
passed all nine jobs. Its Linux producer checked the 21 new guests.
The five installed CLI targets exercised the existing Rust and Python
packages. [Browser](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264674)
also passed with the shared packager.

The [PR build](https://github.com/wjhuang88/talos-plugins/actions/runs/52136335634/job/161214851314)
and [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264823/job/161221041487)
used Ubuntu 26.04, Clang 21.1.8 (6ubuntu1) and Rust 1.99.0.
All 21 module and 21 TBND digests matched across those runs. They
differ from the local Clang 23.1.7 build. A clean offline build of
`70617f02` with Ubuntu Clang and LLVM ar 21.1.8 reproduced all 42
CI digests and both main inventories. Its responses matched the local
build across all 26 fixtures, 63 refusals and 398 Swift calls. An
additional native Swift comparison of 1,760 snippets including partial
edits matched the original query on all 37,542 tokens.

| CI source | `providers.json` SHA-256 | `SHA256SUMS` SHA-256 |
|---|---|---|
| PR `0c5aab7c` | `b2149848b1b548522945419897c763414df575043608c871466e0422b0a41b28` | `cc04682fc2e64ccef2104730640c74abee2d93f59e98c3734e058b015b108373` |
| Main `70617f02` | `0253db1bd15051f66a72e4dccabbf90c6d306de5f5c7e11ea379ad1580078325` | `73f6c0ef0770c6aeb0847c49f614f143be34dd0d822577acc26084c50f5ab79a` |

The local handoff remains `85f3048c`. Inspection of the language ZIP
files from the [claim baseline](https://github.com/wjhuang88/talos-plugins/actions/runs/52123616865),
PR and main confirmed that only Rust and Python entered the uploads.
All eight development files had identical hashes across the three
runs. Each signing rehearsal contained its own four metadata files and
only its 0.3.2 and synthetic 0.3.3 targets.

The [first Windows Computer check](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264734/job/161224165858)
passed inactive installation, upgrade and rollback, then failed removing
the temporary `talos.exe` with Windows sharing error 32. The
[build record](../../scripts/check_computer_host.py) binds each package
to the run attempt. All Computer jobs were rerun together on the same
commit without changing scripts or inputs. The [second Windows job](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264734/job/161228093466)
and all ten other [Computer jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52138264734/attempts/2)
passed. The process that held the file open in the first run is unknown.

## Final local handoff

On 2026-12-28 the [Talos owner](https://github.com/wjhuang88/talos/issues/616#issuecomment-8135212672)
accepted all 21 local guests for explicit selection on Linux x86_64 GNU.
[Talos 3ad536ed](https://github.com/wjhuang88/talos/commit/3ad536ed359788ced87e53e640bd365f91bf42f5)
used Rust 1.99.0 and
`CARGO_PROFILE_DEV_DEBUG=0 cargo build --offline --locked -p talos-cli --bin talos`.
The CLI SHA-256 was
`9c6065ca935023ab2e120ccab94018b8346d700c9070d40e0e238af485f0cb18`.
The host verified the [Clang 23.1.7 handoff](#local-producer-receipt)
at `85f3048c`, including the revised Swift module and TBND, and
checked all 86 entries both in place and in a private copy.

| Host check | Result |
|---|---|
| Archive and install | Each TBND module matched the corresponding installed development module. All 63 replacements with a missing file, stale digest or cancelled verification preserved the earlier installation. |
| Access | All 21 approvals dispatched once each. All 21 denials dispatched zero times. |
| CLI and terminal | 84 CLI queries matched built-in controls. Routing covered 31 extensions and six uppercase counterexamples. Nine terminal sessions exercised both symbol and highlight dispatch for every guest. Go and Swift also passed 40 print, pipe, inline and RPC sessions. |
| Coexistence | With 21 explicitly selected guests, both selection orders gave the same routing and results across 23 languages. Eight further sessions exercised explicit combinations with the Rust and Python 0.3.0 packages and built-in TypeScript. |
| Failure and recovery | Stopped handles became unavailable without switching provider. Stopping Swift left Go, HTML and built-in Rust usable. Rebuilding with the other 20 guests restored built-in Swift. |
| Swift | All 25 host highlight cases matched native normalization, including the 351-byte [mixed fixture](../../languages/guest/src/swift/mixed.swift). Three cancellations allowed subsequent requests to succeed. A 262,145-byte input exceeded the guest limit. The same session still handled Go and smaller Swift inputs. |

The installed route checks also matched the built-in results on all
104 queries in each order for the 26 producer fixtures. All 26 preserved
the source text. The host confirmed both
[embedded highlighting differences](#results-by-language) even when
the other languages were selected. Its Go control still omitted the
method `Other`. Its Swift control listed `Foundation` without finding
`Probe`.

In the unoptimized host build under load, selecting all 21 guests and querying
23 languages took 196.73 and 193.92 seconds in the two orders. These
measurements include loading and do not establish release performance.

Passing `--plugin` skips automatic loading of saved choices for that
session. Starting a new session without it restored the saved Rust and
Python selections. The [host CI](https://github.com/wjhuang88/talos/actions/runs/52137195179)
skipped language checks by scope. The owner ran the consumer checks and
full preflight locally, reporting 6,455 passing workspace tests, the
six SDK configurations and SQLite. See the [host receipt](https://github.com/wjhuang88/talos/issues/616#issuecomment-8135212672)
for the retained warnings and detailed controls.

This completes I003 for local use. Keep #197 and Talos #616 open.
[I004](#direct-release-handoff) separately delivered direct downloads.
Semantics, offline delivery policy, static size comparison and grammar
retirement each require a separate decision.
