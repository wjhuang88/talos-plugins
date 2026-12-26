# Local Browser executor

This standalone Rust workspace runs a fixed, disposable Chromium fixture.
[Browser #9](../docs/tasks/browser-extraction.md) tracks delivery.
[Decision 025](../docs/decisions/025-browser-pipe.md) records the transport
choice. The fixture has no entry point for arbitrary URLs, JavaScript,
existing browser sessions or profiles. Talos retains admission and grants.

## Browser-free checks

Use Linux x86_64, Rust 1.99.0 and Python 3.11 or newer. From this directory
populate the locked cache once, then run the same offline checks as CI.

```sh
rustup target add x86_64-unknown-linux-musl
cargo fetch --locked
cargo fmt --all -- --check
python3 -B notices.py
cargo test --locked --offline
cargo clippy --locked --offline --all-targets --target x86_64-unknown-linux-musl -- -D warnings
cargo test --locked --offline --target x86_64-unknown-linux-musl
```

The [notices](THIRD-PARTY-NOTICES.txt) cover all locked crates, including
build dependencies. Review license files and source changes before using
`python3 -B notices.py --write` after a dependency update. This project uses
the [Apache License 2.0](../LICENSE). System tools are supplied separately.

## Disposable browser checks

Use a dedicated, unprivileged Linux x86_64 test environment with user,
mount, network and PID namespaces, procfs, close_range with CLOEXEC, system
fonts, and bubblewrap at `/usr/bin/bwrap`. Choose the system ELF binary
explicitly. The tested path is `/opt/google/chrome/chrome`. The adapter also
recognizes `/usr/lib/chromium/chromium`. A path through a symlink, an
untrusted writable path, a wrapper or a missing sandbox is unsuitable.
The system browser still needs its own runtime libraries on the test machine.

```sh
export TALOS_TEST_CHROMIUM=/opt/google/chrome/chrome
cargo test --locked --offline --target x86_64-unknown-linux-musl --lib -- --ignored --nocapture
```

The teardown tests require a working browser. They check two normal exits,
forced disposal and the death of the controlling process. Each checks
separate namespaces, a private profile on a separate filesystem, no listening
TCP port in the browser namespace and disappearance of the observed process
tree and its profile mount. A skipped or missing test gives no device evidence.
Do not disable browser sandboxing to work around a launch failure.

Run the public Rust test target as a separate check in this checkout.

```sh
cargo test --locked --offline --target x86_64-unknown-linux-musl --test local_browser -- --ignored
```

The driver accepts only the normalized v2 operations `tab-list`,
`frame-tree`, `snapshot`, `read` and `click`. The [session agreement](../docs/decisions/026-browser-session.md)
specifies the two fixture origins. One top document contains two identically
named frames. Each has its own counter and an independent snapshot. Read
returns only the confirmed count of the selected frame. A snapshot
projects one visible accessibility button named `Increment`.
It excludes the password, guard and descendant content. The driver
keeps the original Chromium object. Each click consumes its snapshot,
checks the object in its document and runs one DOM click. No system input
is sent. The tests read the page counters independently and inject
replacement, detachment and a lost reply. Losing confirmation of an
action ends the session with unknown execution and no retry.

The redirection test starts a receiver at port 18082 only in the test
binary's private network namespace. It verifies a control byte and checks
that Chromium sends no HTTP bytes to the blocked destination. The ordinary
executor never opens that listener. Other tests exercise frame
replacement, origin changes, switching away and back, cancellation,
disconnection, suppressed late results and rejection of references from prior sessions.

Chrome reserves a large virtual address space. Under `RLIMIT_AS` of 2 GiB
and 64 GiB the local launch check failed on Chrome 159. The same check
passed at 128 GiB on this machine. This is a build-specific observation,
not a resident-memory requirement. The helper inherits the operator's
resource limits unchanged.

Run these tests only on a test machine. No installed-host result, operator
approval, live browsing, or release is implied by the local exercise.
