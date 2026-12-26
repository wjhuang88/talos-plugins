# 026 A local Browser session with an installed Talos CLI

Accepted on the reviewed merge of [#186](https://github.com/wjhuang88/talos-plugins/pull/186) for [Browser #9](../tasks/browser-extraction.md) and
[Talos WEB-007](https://github.com/wjhuang88/talos/issues/452).
The plugin and Talos host owners coordinated the scope on 2026-12-26.
Apply only after review and activation of [I002](../iterations/I002-browser-session.md).

## Scope and authority

Run one local, operator-selected fixture in a separate helper. Keep the
[private pipe](025-browser-pipe.md) and Chromium sandbox. Talos owns raw
model admission, origin and frame policy, explicit approval of each
invocation, reference translation, cancellation and final disclosure.
Only the host supplies the path and verified digest. An installed package
does not confer a permission. The helper receives a single already-admitted
command. No grants, profile paths, browser selectors, request-controlled
script or URL, CDP identifiers or persistent session material cross this
boundary. No v1 fallback, default model registration or arbitrary sites.

Use the [I295 v2 contract](https://github.com/wjhuang88/talos/blob/ac854a60dfc9387f3123c3750b95e6f2b116d343/docs/decisions/086-frame-aware-browser-invocation-boundary.md).
Select five of the 21 branches. Refuse the other 16 without browser effects.
A fixed counter action proves frame selection on this fixture only.
Keep the other Browser work in the host issue separate.

## Local package

- One schema 4 TBND for `x86_64-unknown-linux-musl`. Bundle and only
  component ID `talos-browser`, version `0.1.0`, host protocol 1 through 1,
  capability `browser` version `2.0.0`, helper ABI 1. Use the
  [existing encoder](003-tbnd.md) with entry `plugins/talos-browser/helper`,
  project license at `assets/license` and workspace notices at
  `assets/third-party-notices.txt`. No executable resources or bundled
  browser. Verify the exact candidate with the pinned CLI and Test Kit.
- After approval of the local file and digest, Talos starts
  `helper --fixture --chromium ABSOLUTE_ELF` directly with private pipes,
  a dedicated process group, a cleared environment and only HOME and TMPDIR
  pointing at the same private temporary directory. The helper accepts the two [system paths](../../browser/README.md)
  and runs bubblewrap with a separate, private filesystem and network. The
  first permitted `tab-list` starts the browser. Handshake alone cannot.
  Each session gets a new profile. Chromium receives no Talos descriptors.

## Exchange

Follow the [ADR 146 fields](https://github.com/wjhuang88/talos/blob/ac854a60dfc9387f3123c3750b95e6f2b116d343/docs/decisions/146-helper-protocol.md).
Its offline checker establishes format compatibility only. Require a four-byte
big-endian length and one UTF-8 JSON object per frame. Refuse duplicate keys,
unknown fields, arrays in place of objects, incorrect types or session,
out-of-order messages, truncation and excess bytes. Use a nonzero 32-digit
lowercase hex session, exact hello and ready version 1.0, capability
`browser` and `max_frame` 16384. Cap the initial bodies at 1024 bytes.
Allow up to 32 requests with sequential IDs from 1 and one outstanding call.
The host allows 3 seconds for handshake and 3 seconds for normal shutdown.
Use one monotonic deadline per phase. Startup, execution and result delivery
share the request's 1–30000 ms budget. Approval time is separate.
Closing Chromium, reaping the supervisor and sending stopped share the
shutdown budget.

The payload string contains the original domain JSON text. Require
`{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list"}}`
or the corresponding closed normalized
[command](https://github.com/wjhuang88/talos/blob/ac854a60dfc9387f3123c3750b95e6f2b116d343/crates/talos-tools/src/browser_executor/command.rs).
The host has already validated raw `protocolVersion: 2` arguments.
Return that domain and one
[output](https://github.com/wjhuang88/talos/blob/ac854a60dfc9387f3123c3750b95e6f2b116d343/crates/talos-tools/src/browser_executor/output.rs)
using `result` for success and `error` for Failure. Both payloads have
exactly the keys `domain` and `output`. Enforce the 16 KiB
limit on both the decoded payload and the full encoded body including
escaping. Read discloses only the fixed counter, well below both this
limit and the host's 32 KiB text budget. No screenshots or truncation.

| Operation | Required fields in addition to operation | Output |
|---|---|---|
| tab-list | none | Tabs with one opaque tab and the top origin |
| frame-tree | tabRef | Frames in root, same-origin child and other-origin child order, all Ready with explicit parents |
| snapshot | tabRef, frameRef | Snapshot with one button named Increment and no states |
| click | tabRef, frameRef, snapshotRef, elementRef | Ack for click with status ok |
| read | tabRef, frameRef | Read with Counter followed by a colon, space and bounded decimal count |

The first operation must list tabs. Require frame discovery before read,
snapshot or click. Stable inventories repeat the same private references.
Each frame starts at zero and increments independently. Read returns
`Counter: 0` or a positive decimal through 32 with no leading zero.

The root at `http://127.0.0.1:18080/` and two identically named children
at `/same` and `http://127.0.0.1:18081/child` are fulfilled internally.
Do not open a server or enable external requests. Observe or mutate only
the selected document. Deny a redirected request before network dispatch.
Report canonical origins without paths. Mint separate opaque nonzero
32-digit lowercase hexadecimal references for each helper session and
object. Talos independently mints and maps public references. After tab-list it
privately registers the root document and top origin for frame-tree
admission. Only a permitted frame-tree discloses the frame references. Neither
names, indices nor origin equality select a target. Replace snapshots
within a frame, consume a click once and revoke the session on lifecycle
loss. An effect that may have run without a confirmed result returns
`IndeterminateExecution` with outcome `unknown` if reporting is possible.

Use stop, stopped and exit. A zero-request live session may stop without
creating a browser. This case is outside ADR 146's offline recording
minimum. Cancellation, a transport violation, timeout or a lost reply
ends the session. The host terminates the group and reaps its helper.
Bubblewrap tears down its private PID namespace on parent death.
Discard late responses. Never retry a command or reattach to a browser.

## Review and reversal

Recheck the live agreement with the Talos owner and obtain independent
technical, safety and API review before packaging. The API review requested
explicit response keys, private root registration, and shared deadlines
for startup and shutdown. Apply these constraints to the live helper. Test the offline and
real paths separately. A wrong target, changed package, untrusted browser
path or unsupported sandbox prevents use. Withdraw the candidate on a
failure. Restoration requires the original verified bytes and fresh
installation and call approval. No signing, download registration, public
release or change to the separately owned HTTP connector.
