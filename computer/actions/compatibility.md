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

### One visual interface

[Talos #1650](https://github.com/wjhuang88/talos/issues/1650) owns explicit
SDK and TUI selection and approval on all five targets. Require exactly
the `visual` array on every selected visual route. All native providers
share [one capability list](../src/domain/session/actions/visual.rs).
The [visual sample](visual.json) and the smaller
[button exercise](buttons.json) advertise the same twelve operations.

| Producer selection | Native implementation |
| --- | --- |
| Linux musl x86_64 and arm64, `linux-visual`, X11 | Local XComposite window, GTK 4 via AT-SPI |
| Same Linux files, Wayland | Sway 1.12 single native toplevel, GTK 4 via AT-SPI |
| macOS 15+ arm64 and x86_64, `macos-visual` | ScreenCaptureKit single window, AX, process-directed Quartz key pairs |
| Windows x64, `windows-actions` | WGC client region, UIA, directed window messages |

There is no partial visual selection. Exercise every `invalid_suffixes`
row after an intact `actions` prefix. Reject all fifteen partial sets,
including the [old two-button offer](https://github.com/wjhuang88/talos-plugins/blob/4e7ba0bf002ad891b4e0e164079a8e84175920b6/computer/actions/buttons.json).
Also reject missing, reordered or repeated base items, unknown fields,
duplicate keys, and changes after negotiation. An unavailable visual
adapter may report only `actions` during a passive exchange. The host
must refuse that result for a selected visual route.

Keep the legacy `--session PID` six-item `session` array and separately
selected image-free `--actions PID` seven-item `actions` array unchanged.
Use [semantic.json](semantic.json) with the earlier
[Unix client](https://github.com/wjhuang88/talos/blob/1e7aa00662f6527100ad77dafa01bd1da7d97f43/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114).
Neither grants any visual operation.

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
