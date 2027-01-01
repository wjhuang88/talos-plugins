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

The [offline comparison](vectors/README.md) distinguishes the old
selectors, the 17 possible offers in an earlier proposal and the
accepted visual selector. Only the `full` offer matches a visual
route. Use the comparison to test refusals. Keep it out of runtime policy.

### One visual interface

[Talos #1650](https://github.com/wjhuang88/talos/issues/1650) owns explicit
SDK and TUI selection and approval on all five targets. Match the first
[visual.json](visual.json) result in full before opening on any visual
route. Use `profiles.json` only for compatibility and negative tests.
All native providers share [one capability list](../src/domain/session/actions/visual.rs).
The [visual sample](visual.json) and the smaller
[button exercise](buttons.json) advertise the same twelve operations.

| Producer selection | Native implementation |
| --- | --- |
| Linux musl x86_64 and arm64, `linux-visual`, X11 | Local XComposite window, GTK 4 via AT-SPI |
| Same Linux files, Wayland | [Dedicated Sway 1.12](../integrations/sway/README.md) with `talos_scene_v2`, one native toplevel, GTK 4 via AT-SPI |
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
The old Windows action selector accepts exactly seven or twelve names.
None of the declarations grants any operation. A missing facility or
withheld required authorization ends the visual task with a refusal.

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

## Evidence for every operation

Run the [native sample sequence](../../scripts/qualify_computer_actions.py)
and [semantic checks](../../docs/computer-visual-handoff.md#本轮逐项核对)
on the same local build. The twelve requests in the example exercise nine
distinct operations. After the capability, open and single-window checks,
require four different masked observations, one before each of a vertical
−1 scroll, a click, a right key pair and insertion of `中文✓`. Keep
the exact request order. Use the fixture's actual pixel points, extent,
scale and live handles. After each event wait for the independent
application to check all counts, focus and guard state before proceeding.
Finish with close and orderly stop. The separate semantic case must
observe the expected eligible controls, invoke the intended button once
and replace the whole edit with `目标✓` via a fresh observation. Do not
infer a positive effect from parsing, an acknowledgment or a refusal.

## Qualified targets

Select a known, non-private test application on a separate desktop. A
complete offer describes the request vocabulary. It says nothing about
the controls present in this window, active permissions or whether a
specific operation will succeed. A missing prerequisite ends the attempt.
Do not partially negotiate the visual interface or substitute global input.

| Operation | Windows | GTK 4 on X11 or Wayland | AppKit on macOS |
| --- | --- | --- | --- |
| `observe` | WGC client crop, no cursor or secondary windows, edits masked | XComposite or native toplevel capture, only button and scrollbar interiors | Single ScreenCaptureKit window, same interior mask |
| `click` | Directed pair to one eligible canvas child | AT-SPI action on the hit button | AX press on the hit button |
| `scroll` | Directed wheel message to that canvas | Set and check one scrollbar step range | Set and check one AX scrollbar with an explicit increment |
| `type_text` | Collapsed native Edit selection | Collapsed plain text view caret | One collapsed range in a plain AX field |
| `press_key` | Directed pair to the focused canvas | [Registered controller](../integrations/gtk4/README.md) in the focused editor | [Registered first responder](../integrations/appkit/README.md) on a focused button |

Keep the Windows canvas marker private. Require a changed marker on
that leaf and unchanged siblings after a gesture. Check the cursor
advance for insertion using UTF-16 units on Windows and macOS, Unicode
scalar positions on GTK. Check the exact numeric result after each Unix
scroll. Require an application receipt for a GTK or AppKit key pair.
An ignored delivery can leave the application in an uncertain state.
Verify independently and never reissue the request.

Use only a trusted, **plain text** GTK view without embedded images,
anchors, tags or private input. The helper cannot infer all of those
properties from AT-SPI. The [Linux qualification](../qualification/linux/actions/README.md#complete-local-actions)
describes the additional refusal checks. Stock Sway, niri and general
desktop Wayland capture are outside this candidate. macOS requires a
separately qualified unobstructed console. The [device checks](../qualification/macos/README.md#complete-local-actions)
require both the original button exercise and the extended application.

## Comparison and provenance

These are design comparisons. All implementation and test code here is
original. No upstream source, fixture, SDK or executable is shipped.

* Cua's [shared schema checks](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/cua-driver-core/src/tool_schema.rs),
  [delivery evidence](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/docs/action-result-contract.md)
  and [platform matrix](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/docs/action-support.md)
  distinguish action shape, target selection, delivery and application
  effect. Compare the same fixtures on every target, including refusals.
  Keep v1 responses closed. Track evidence outside those responses.
* Compare Cua's [WGC](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-windows/src/wgc.rs),
  [delivery](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-windows/src/input/delivery.rs),
  [AX ownership](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-macos/src/ax/exact_target.rs)
  and [Wayland capture](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-linux/src/wayland/capture.rs).
  Retain single-window sources and public APIs. Avoid desktop crops,
  private event routing, permissive focus changes and virtual seats.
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
