# Computer action compatibility

[Decision 029](../../docs/decisions/029-computer-actions.md) keeps a session
inside one operator-selected application. Each native provider implements
the same request parser, receipt types, lifetime checks and single-use
actions. The host decides which package to launch, what the operator has
allowed and what it can disclose. An available native method gives no
permission to use it.

## Fixtures for consumers

[profiles.json](profiles.json) is test data. Never send this document on the
wire. Keep protocol 1.0, executor v1, schema 4, `talos-computer` 0.2.0,
`computer` 1.0.0 ABI 1 and the [existing envelope](README.md#private-interface-for-host-review).
Compare whole ordered arrays. Never enable a feature from the array length.

| Entry point | Required result of `capabilities` |
| --- | --- |
| `--session PID` | Exactly `session`. No labels, invocation or images. |
| `--actions PID` without images | Exactly `actions`. See [semantic.json](semantic.json). |
| Attachment-aware `--actions PID` | `actions` alone or `actions` followed by one complete row of `visual_suffixes`, subject to the stricter selected package policy. |

In the shared provider tests each row starts with `observe`. Its index is
the sum of 1 for `click`, 2 for `scroll`, 4 for `type_text` and 8 for
`press_key`. The index is test notation only. Row zero permits observation
alone. Rows 1 and 15 match [buttons.json](buttons.json) and
[visual.json](visual.json). Exercise `invalid_suffixes` after an intact
prefix. Also refuse a missing, reordered or repeated base item, unknown
fields, duplicate keys, and new capabilities after negotiation. A provider
may lose authority during a session. It can never increase the set.

### Current clients and candidates

The [pinned Talos client](https://github.com/wjhuang88/talos/blob/1e7aa00662f6527100ad77dafa01bd1da7d97f43/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114)
accepts only the exact semantic list on Unix, and that list or the full
visual list on Windows. [ADR-176](https://github.com/wjhuang88/talos/blob/1e7aa00662f6527100ad77dafa01bd1da7d97f43/docs/decisions/176-unix-computer-actions.md)
also restricts Unix authorization. Use the existing seven-operation builds
with this Unix client. A new visual selector needs separate host review.
The tables describe producer ceilings. They imply neither a grant nor a
successful device check.

| Producer | Passive ceiling | Scope |
| --- | --- | --- |
| Linux musl x86_64 and arm64, `linux-actions` | 7 | AT-SPI, reviewed session bus only |
| Native local X11, `x11-visual` | 9 | XComposite single window, masked buttons and AT-SPI activation |
| Wayland, mixed displays or unverified X11 environment | 7 | No visual fallback through XWayland |
| macOS arm64 and x86_64, `macos-actions` | 7 | AX, no image authority |
| macOS `macos-visual` with pre-existing permission | 9 | ScreenCaptureKit single window, masked buttons and AX activation. Positive device evidence pending. |
| Windows x64, `windows-actions` | 12 with WGC support, otherwise 7 | UIA, WGC client region, directed messages |

Gate presentation and execution on the intersection of the selected
package policy, negotiated operations, scope, capture and disclosure
decisions, and the current eligible observation. Refuse an unavailable
request. Never silently switch providers, modes, windows or permissions.
Keep exact application identity in the host. The other core operations
`list_applications` and `focus_window` are outside this profile.

| Intent | Common contract |
| --- | --- |
| Inspect or activate a control | `observe_semantic` returns eligible opaque elements. Use `invoke_element` for an enabled, unambiguous button. |
| Replace or insert | `set_value` replaces the entire eligible edit. `type_text` inserts only at the observed caret. Neither substitutes for the other. |
| Inspect pixels | `observe` returns metadata plus one bounded RGB PNG. Capture and external disclosure need distinct approval. |
| Point or scroll | Use the last image's original top-left pixel coordinates, without rescaling. One activation or one signed axis of one to three wheel steps. |
| Press a key | One token in `keys`. No key-down state across requests, modifiers or chord. |
| Verify | A provider receipt does not prove the desired application change. Check an independent effect and a protected neighbor. Lost or uncertain delivery ends the session without replay. |

## Comparison and provenance

These are design comparisons. All implementation and test code here is
original. No upstream source, fixture, SDK or executable is shipped.

* Cua's [shared schema checks](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/cua-driver-core/src/tool_schema.rs),
  [delivery evidence](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/docs/action-result-contract.md)
  and [platform matrix](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/docs/action-support.md)
  distinguish action shape, target selection, delivery and application
  effect. Compare the same fixtures on every target, including refusals.
  Keep v1 responses closed. Track evidence outside those responses.
* The [OpenAI action union](https://github.com/openai/openai-python/blob/3b72e6a13e23e746405fd3fe0b30746cda2c5532/src/openai/types/responses/computer_action.py)
  and [Anthropic computer inputs](https://github.com/anthropics/anthropic-sdk-python/blob/d95e7cfb36b3e0096bb969283ec6e069e849c8b1/src/anthropic/types/computer_member_input.py)
  share capture, pointing, scroll, text, keys and wait. These SDK types
  describe client vocabulary, not native delivery guarantees. Keep wait
  under host deadlines. Global pointer movement, alternate clicks, drag,
  held keys and unrestricted shortcuts need different authority and
  cannot be synthesized by repeating v1 actions. Keep semantic targeting
  when pixels are unnecessary.
* [Codex configuration](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/config/src/computer_use.rs)
  separates application identity policy from actions. It is no evidence
  of a particular native input engine.

The Cua Rust files carry MIT notices from Cua AI, Inc. The two SDKs and
Codex use Apache-2.0. Review each file and preserve its notices, source
revision, license and changes before any future code reuse.
