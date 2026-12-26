# 025 Local Chromium over private pipes

Accepted on 2026-12-26 for [B1 under #184](../tasks/browser-extraction.md#local-browser-assignment).
The [v2 boundary](../backlog/active/browser.md#required-reads) remains with Talos.

## Selection

Use a small synchronous Rust adapter over the browser's inherited CDP pipe.
A Unix socket pair carries NUL-delimited JSON between parent and child.
The child gets descriptors 3 and 4. No TCP debugging port or browser
discovery. Bound frames, events, request IDs and elapsed time.
One caller owns one browser. A transport failure ends the session.

[chromiumoxide 0.9.1](https://docs.rs/crate/chromiumoxide/0.9.1/source/src/browser/config.rs)
offers typed events, request routing and Chromium management under MIT or
Apache-2.0. Its launch path selects a remote debugging port and its
[connection](https://docs.rs/crate/chromiumoxide/0.9.1/source/src/conn.rs)
uses WebSockets. Adapting it to private inherited pipes would replace that
transport and retain a separate async dispatcher. Prefer the smaller surface
for this fixed set of operations. The cost is maintaining explicit CDP
response and lifecycle checks. Review compatibility on browser upgrades.

## Containment

For Linux x86_64 musl, accept an explicit system Chrome or Chromium
executable from a trusted installation. Start it in a new bubblewrap PID,
network, user, IPC and mount namespace. Keep Chromium sandboxing enabled.
Give it read-only system files and fonts, private temporary storage and a
fresh environment. No session files, extension loading, external endpoints
or inherited desktop services. Require parent-death teardown. Drop the
namespace on exit, including protocol error or cancellation. Check success
and forced exit separately.

Only embedded fixture documents are eligible. Intercept requests before
navigation, fulfill exact fixture URLs locally and refuse all others.
Expose only opaque references. Bind an element to its actual document
and object, validate it in that document at mutation, then recheck document
identity before disclosing results. Never target by screen position, global
focus or a selector recovered from an old reference. If identity or prior
execution is in doubt stop without replay.

## Limits and reversal

A local driver supplies test requests. It cannot grant a Talos permission.
Leave unverified operations disabled. Keep the profile ephemeral and
supply the installed browser and bubblewrap separately. No dependency on
a sibling repository, redistribution of Chromium or public release. If the
sandbox, version or cleanup checks fail, disable the affected path and
preserve the failure case. Do not fall back to an existing browser.

## Review and disposition

Independent Codex technical, safety and API reviewers supported this choice
for B1. They required exact frame, loader, effective origin and URL checks,
separate session checks for asynchronous Fetch replies and browser shutdown,
deadline checks on result delivery and process-tree cleanup tests. Adopt
these checks before B2. The technical review also exercised normal exit,
forced disposal and parent death on Linux with Chrome 159.0.8154.112.
Retain the queued page event during shutdown as a regression test.

Use [the locked dependency inventory](../../browser/THIRD-PARTY-NOTICES.txt).
Select MIT for the 13 external crates and retain the additional Unicode-3.0
license for unicode-ident. The package excludes the system browser,
bubblewrap and fonts. This decision covers the private fixture only.
A live host exchange needs its own reviewed agreement with WEB-007.
