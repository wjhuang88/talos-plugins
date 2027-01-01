# Offline Computer conformance vectors

These synthetic tests compare an **unadopted proposal** based on
[Talos 4f9bc9c5](https://github.com/wjhuang88/talos/blob/4f9bc9c51255c1844ac98d798924c9edf1a19657/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114)
with the [accepted ADR-178](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/docs/decisions/178-computer-visual.md)
and [merged selectors](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/actions.rs#L99-L114).
Neither revision selects `proposal`. Keep all four current visual routes
on the same **twelve** operations. Test data confers no trust, approval
or right to execute a package. Never load it as runtime configuration.

From the plugin root on Linux x86_64 or aarch64 with the matching musl target installed, run

```sh
python3 -B scripts/test_computer_session.py -k VectorTests -v
cargo test --locked --manifest-path computer/Cargo.toml --target "$(uname -m)-unknown-linux-musl" --features linux-visual --lib tests::vectors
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

The new visual selection supersedes the subset proposal. Number the
tails from 0 to 15 after the fixed prefix plus `observe`. Bits 0–3
stand for `click`, `scroll`, `type_text` and `press_key` in that order.
Only mask **15** matches the first result in [visual.json](../visual.json).
Do not index `invalid_suffixes` with a mask. That list contains no positive
visual example. The four nine-name forms are historical or negative data.

The producer preserves the original six in order. The [legacy reader](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local.rs#L597-L608)
checks membership and size. All `--actions PID` comparisons are ordered.
Keep `talos-computer` 0.2.0, schema 4, `computer` 1.0.0 ABI 1, transport
1.0, 65536-byte frames and 16384-byte payloads for action packages.
The [legacy install selector](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-plugin/src/archive/native.rs#L453-L456)
still requires 0.1.0 even though the new helpers retain `--session`.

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

The [framed checks](../../qualification/test_vectors.py) compare the
entire [visual.json](../visual.json) request sequence with synthetic
replies, including close and stop. The second test uses the semantic
requests with the full capability receipt. Verify native effects
separately using the [centralized checklist](../../../docs/computer-visual-handoff.md#本轮逐项核对).
A mismatched application checkpoint must prevent even the next observation.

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
only the reviewed local `DBUS_SESSION_BUS_ADDRESS`. Check the original
display signals before constructing a child environment. Never read or
pass Xauthority or any X11 credentials. Keep macOS environment empty.
The [current Linux routes](../compatibility.md#one-visual-interface) use
the bus and approved route metadata. X11 requires local `DISPLAY=:N` and
`XDG_SESSION_TYPE=x11`. The fixture label `sway` means the host's
[`wayland` selection](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/docs/reference/COMPUTER.md#full-visual-tasks)
(`WaylandVisual`). Only this route may use `XDG_SESSION_TYPE=wayland`,
`XDG_RUNTIME_DIR`, `WAYLAND_DISPLAY` and `SWAYSOCK` for private sockets
on dedicated Sway 1.12 with `talos_scene_v2`.
Stock Wayland cannot authorize capture. Never substitute another route.

## X11 refusals

Use the checkout containing [x11.json](x11.json) for these offline
tests. Keep the [device checkout and its 24 cases](../../../docs/computer-visual-handoff.md#x11-拒绝场景)
separate. Run on each native Linux CPU (`x86_64-unknown-linux-musl` and
`aarch64-unknown-linux-musl`). Do not set, remove or print live display
variables, change server access controls or connect to a desktop.

```sh
python3 -B scripts/test_computer_session.py -k x11 -k VectorTests -v
target="$(uname -m)-unknown-linux-musl"
cargo test --locked --manifest-path computer/Cargo.toml --target "$target" --features linux-visual --lib x11::
cargo test --locked --manifest-path computer/Cargo.toml --target "$target" --features linux-visual --test x11_refusals --test x11_revocation
```

* **X1–X2.** Use `VectorTests` for package, target, grant and strict
  offer checks. The [integration test](../../tests/x11_refusals.rs)
  gives only each synthetic `display.env` to a locally built helper.
  It sends hello, capabilities and stop. Only the three numeric
  rows offer twelve operations. The other 26 return seven, which the
  visual client must refuse without opening. Never use a reply to
  select a mode. Separately, pass each row to a synthetic variable
  lookup for the host's explicit X11 selection. Only the three numeric
  `number` results pass syntax. A null result vetoes the route, even
  when removing one empty variable would make the address plausible.
  The [host selector](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/desktop.rs)
  reads the original parent at review. For each passing input compare
  it with all 29 inputs again [before spawn](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/peer.rs#L149-L172).
  Require three equal selections and 84 refusals. A child with
  conflicting indicators already removed cannot establish this check.
* **X3.** The [driver test](../../qualification/test_visual.py) adds
  only the synthetic runtime and user bus. It separately tests the
  stricter device preflight with a presence-only `XAUTHORITY` override.
  No credential value is supplied. The integration test exercises the
  [shared transport](../../src/x11/connection.rs) via the public focused
  window API on an unnamed socket pair. Check the same empty fields
  separately at the [visual call site](../../src/x11/buttons.rs#L272-L281).
  Neither check needs a real X server. For both setup failure and a
  request for further authentication, expect a single 12-byte X11
  setup with no authorization name, no data and no later bytes.
* **X4–X6.** Check non-root peer identity, server image substitution,
  unique XRes owner and pending events in the Rust tests. Each
  `after_ready` row changes one simulated login property after the test
  app reports ready. Null removes the property. All twelve changes
  must stop the driver before helper launch. The framed client must
  stop on refused observation without reading an attachment, sending
  an edit or switching to semantics. Keep the [isolated withdrawal
  counts](../../../docs/tasks/computer-actions.md#local-full-profile-verification)
  and physical and installed-client results distinct.

## Exercise policy and effects

[access.json](access.json) models a synthetic policy after window selection.
First resolve each `select` through [bindings.json](bindings.json). Any
failure gives an empty projection. For a match intersect the validated
offer with `intent`, `grant`, `model` and the current `eligible` row.
Require local capture, disclosure to this model and image support together
before requesting pixels. Where vision is optional, denial retains only
independently approved semantics. The [explicit visual host](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/task/review.rs#L203-L214)
stops the visual request on denial. Never automatically switch tools.

`shown` defines the proposal's model-facing operations for both schema and
dispatch. Recompute before delivery. These rows deliberately model
control eligibility. The [merged host](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/actions.rs#L314-L347)
can present all four gestures for a current image in `Act` scope.
The provider still verifies the specific target. These vectors do not
assert that the installed schema equals `shown`.

Overlay each `now` on the private `reviewed_button` state in
[access.json](access.json). This case selects `proposal_x11` and tests
the `click` offer. It borrows only the observation reference and point
from [buttons.json](../buttons.json). The transcript itself still
negotiates `full`. A changed point inside the same button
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
`deliveries` counts inputs recorded by the mock after its final check.
`revoked_at_delivery` enters that check and records zero inputs.
`already_consumed` includes the first input. Only the harness presents
a spent reference again.

## Check one private attachment

[images.json](images.json) uses zero-based `pair` in [visual.json](../visual.json),
request 4. Decode the synthetic `png_hex` in memory. Apply `metadata` to
`observed` and the named frame or byte mutation to that exchange only.
The result is immediately followed by raw PNG bytes without a length word.
`no_read` rejects before the body, `discard` withholds an invalid or revoked
body, and `once` allows one transfer attempt to the specified next private
request. For `delivery: unknown` the first attempt leaves the sender
uncertain. After any attempt, even a refusal, the same body must be
unavailable to a second request. Terminate on protocol errors. Never log
or retain a capture.

`attachment_ms` and `elapsed_ms` measure receipt and proposed disclosure
from request send. `inventory_age_ms` is measured at send. Defaults are
zero. Require receipt before or at disclosure. Use the 15 s fixture
request deadline for receipt, 30 s observation lifetime
and 180 s inventory lifetime. `at_send` overrides the approved recipient
or current state. Use the earlier applicable deadline. The separate
`button_mask` reproduces the synthetic 400 × 224 image in
[buttons.json](../buttons.json) with half-open white interiors on black
and two RGB markers. Every `reject_white_pixel` is an independent leak
in an otherwise valid PNG, including correct checksums.
