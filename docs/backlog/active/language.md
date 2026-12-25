# L1 · Check positions in the packaged Rust and Python guests

**P2 · Proposed.** The [producer transfer](../../tasks/language-extraction.md#current-language-handoff)
closed #4. If selected, open a new plugin task for this regression suite
and obtain its own claim. [Talos #616](https://github.com/wjhuang88/talos/issues/616)
retains host routing and grammar parity decisions.

The [guest tests](../../../languages/guest/tests/requests.rs) check exact
source locations natively. The [installed session check](../../../scripts/check_language_sessions.py)
exercises `list_symbols`. The [host WASM example](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-plugin/examples/verify_language_guests.rs)
also checks highlighting and successful symbol queries. Add an independent
comparison of the actual positions and import names returned by each packaged
guest. This is proposed coverage. No incorrect public result has been established.

## Acceptance

1. In separate locked Rust-only and Python-only builds, use the
   [single-language procedure](../../../README.md#build-and-check-one-language)
   and [pinned Kit](../../../.github/testkit-release.json). Keep
   [one portable file per language](../../decisions/004-language-packages.md).
   Match the tested WASM bytes to the module in that TBND.
2. Given a comment containing a decoy declaration, an import, a Unicode
   function name and a call after multibyte text, run LF and CRLF variants.
   Compare function spans, definitions, references and imports with literal
   expected values for each operation. Check UTF-8 boundaries and the
   operation's own line and column conventions. Reject a one-byte shift
   and a wrong language in negative controls.
3. Record the build commands, executable test entry point, Kit version, module
   and package digests and per-case results in the new task. Run the tests
   from a clean plugin checkout without the sibling repository. Keep the
   [callback regression](../../lessons/README.md#language-callbacks) and
   update the [CI guide](../../language-ci.md). Verify the chosen runner can
   execute the exact requests before treating it as evidence. Static checks
   alone cannot establish these results.

Keep version changes, new grammars, host modifications and publishing out of
this task. Any confirmed behavior difference needs a reproducer and a separate
fix decision. Preserve the public 0.3.0 files and the
[ordinary 0.3.2 comparison builds](../../tasks/language-extraction.md#portable-032-build-inputs).
