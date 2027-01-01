# Offline Computer conformance vectors

These synthetic tests compare an **unadopted proposal** based on
[Talos 4f9bc9c5](https://github.com/wjhuang88/talos/blob/4f9bc9c51255c1844ac98d798924c9edf1a19657/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114)
with the [accepted ADR-178](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/docs/decisions/178-computer-visual.md)
and [merged selectors](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114).
Neither revision selects `proposal`. Keep all four current visual routes
on the same **twelve** operations. Test data confers no trust, approval
or right to execute a package. Never load it as runtime configuration.

From the plugin root on Linux x86_64 with the musl target installed, run

```sh
python3 -B scripts/test_computer_session.py -k VectorTests -v
cargo test --locked --manifest-path computer/Cargo.toml --target x86_64-unknown-linux-musl --features linux-visual --lib tests::vectors
```

[Python](../../qualification/test_vectors.py) uses in-memory pipes,
the qualification client and synthetic policy inputs.
[Rust](../../src/domain/session/actions/tests/vectors.rs) drives the
request parser, mask and action session with a mock provider. Neither
test starts the helper, contacts a desktop or sends data to a model.

## Read the result matrix

In [offers.json](offers.json) only `request` and each `result` are decoded
v1 payloads. Encode each once as JSON text in the corresponding frame of
the [private protocol](../README.md#private-interface-for-host-review).
Use a fresh stream per case. Negotiate once after application consent,
before open. The array in `matches` names every matching syntax in the
comparison. Keep the operator's selection fixed throughout.

| Selector in this test | Only matching result IDs |
| --- | --- |
| `session` · old `--session PID` | `session` with the original six names |
| `unix_actions` · ADR-176 | `actions` |
| `windows_actions` · ADR-169 | `actions` or `full` |
| `visual` · ADR-178 on Windows, macOS, X11 and dedicated Sway | `full` |
| `proposal` · offline only | `actions` and all 16 offers containing `observe` |

The producer preserves the original six in order. The [legacy reader](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local.rs#L597-L608)
checks membership and size. All `--actions PID` comparisons are ordered.
Keep `talos-computer` 0.2.0, schema 4, `computer` 1.0.0 ABI 1, transport
1.0, 65536-byte frames and 16384-byte payloads. This changes no legacy
package selector.

In the proposal begin with the exact `actions` array in
[profiles.json](../profiles.json). Stop there or append `observe`, then
any order-preserving subset of `click`, `scroll`, `type_text`, `press_key`.
An offer ID like `scroll` includes that prefix and `observe`. Eight names
allow no visual effect. The four nine-name offers have different effects.
Even a `click` offer says nothing about whether a button is eligible.

Pass each `reject_payloads` string verbatim as the result payload. Never
parse and reserialize it first. Also append each `invalid_suffixes` row
from [profiles.json](../profiles.json) to `actions`. Fifteen are partial
offers in this comparison and eleven are invalid everywhere. Reject
malformed replies before filtering, including duplicate keys or names,
reordering, omitted `observe`, extra fields, `list_applications` and
`focus_window`. Never open after a rejected offer.

## Bind the platform before negotiation

[bindings.json](bindings.json) pins sample selections by native target,
route, selector and whole TBND SHA-256. Resolve the digest from the
selected batch before reading any reply. An `actual_*` override represents
a different input. All other fields match and application consent is
present unless specified. Evaluate `no_exchange` before parsing any offer,
`reject_offer` for the wrong syntax, then `over_ceiling` for any name
outside the preselected limit. `matched` permits only the next policy
check. Synthetic smaller offers test that limit even where a real helper
only emits the minimum or maximum.

| Source batch and targets | Maximum declaration on `--actions` |
| --- | --- |
| [preview](../../../docs/releases/computer-0.2.0-windows.md) and [i445](../../../docs/tasks/computer-actions.md#unpublished-native-packages-for-talos) · Windows x64 | `full` if the WGC support checks pass |
| i445 · both Linux musl CPUs and both Macs | `actions` |
| [buttons](../../../docs/tasks/computer-actions.md#unix-button-handoff-for-talos) · both Linux CPUs and both Macs | `click` on X11 and AX, `actions` on Wayland |
| [visual](../../../docs/tasks/computer-actions.md#five-visual-candidates-for-talos) · all five targets | `full` on each explicit visual route |

A passive probe can yield `actions` when the adapter is unavailable.
Stop a selected visual task there. A full declaration does not establish
a usable image source. Linux checks display hints before binding to the
login and window. macOS checks existing Screen Recording access separately
from AX and key posting. Windows targets an eligible canvas for a visual
click. Both Unix providers require one eligible button at the point.

The proposal has **no Wayland images**. For Linux semantic work expose
only the reviewed local session bus. Before X11 exposure review the local
display, login type and authentication source. No approved route reads
Xauthority or inherits user configuration. Keep macOS environment empty.
The [current Linux routes](../compatibility.md#one-visual-interface) use
the bus and approved route metadata. X11 requires local `DISPLAY` and
`XDG_SESSION_TYPE=x11`. Only the separate `sway` route may use the private
Wayland and Sway sockets on dedicated Sway 1.12 with `talos_scene_v2`.
Stock Wayland cannot authorize capture. Never substitute another route.

## Exercise policy and effects

[access.json](access.json) covers the model-facing subset after selection
and a listed window. For each `projection`, intersect the validated offer
with `intent`, `grant`, `model` and the current `eligible` row. For a model
task require local capture, disclosure to this model and image support
together before requesting pixels. Otherwise remove all visual operations.
Retain only independently approved semantics. Use `shown` for both schema
and dispatch checks, recomputing before delivery. No automatic substitute.

Overlay each `now` on the private `reviewed_button` state from
[buttons.json](../buttons.json). A changed point inside the same button
also invalidates review. Consume a matching review once before dispatch.
Check ownership, geometry, focus, eligibility and login again at delivery.
`after_dispatch` requires fresh independent application state and an
unchanged guard. On uncertainty stop and reconcile even if a reply arrives
later. Never replay. These labels live outside the protocol.

[targets.json](targets.json) specifies Unix controls as pairs of label and
logical `[x,y,width,height]`. A null label is an edit. Unknown bounds,
duplicate labels and overlaps invalidate the mask. `hit` is a zero-based
index or null, before the final native recheck. Coordinates are original
image pixels at the stated scale. Test `reject_operations` inside the v1
request in place of `operation`. For each `observations` event independently
bind a fresh synthetic view to each gesture in [visual.json](../visual.json).
`deliveries` counts mock provider calls including the prior action for
`already_consumed`. Only the harness presents a spent reference again.

## Check one private attachment

[images.json](images.json) uses zero-based `pair` in [visual.json](../visual.json),
request 4. Decode the synthetic `png_hex` in memory. Apply `metadata` to
`observed` and the named frame or byte mutation to that exchange only.
The result is immediately followed by raw PNG bytes without a length word.
`no_read` rejects before the body, `discard` withholds an invalid or revoked
body, and `once` allows at most one transfer to the specified next private
request. Terminate on protocol errors. Never log or retain a capture.

`attachment_ms` and `elapsed_ms` measure receipt and proposed disclosure
from request send. `inventory_age_ms` is measured at send. Defaults are
zero. Use the 15 s fixture request deadline, 30 s observation lifetime
and 180 s inventory lifetime. `at_send` overrides the approved recipient
or current state. Use the earlier applicable deadline. The separate
`button_mask` reproduces the synthetic 400 × 224 image in
[buttons.json](../buttons.json) with half-open white interiors on black
and two RGB markers. Every `reject_white_pixel` is an independent leak
in an otherwise valid PNG, including correct checksums.
