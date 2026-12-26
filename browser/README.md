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
python3 -B qualification/test_installed.py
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

## Build a local native package

Use Python 3.14 for its Zstandard decoder and start from a clean checkout
of the repository root. The [B5 record](../docs/tasks/browser-extraction.md#b5-package-acceptance-on-2026-12-26)
pins the source and digests. The following commands populate both Cargo
caches, then build and check the normal helper without a browser.

```sh
rustup target add x86_64-unknown-linux-musl
cargo fetch --locked
cargo fetch --locked --manifest-path browser/Cargo.toml
python3 -B scripts/build_browser.py bundles/browser-local
```

Use a new output directory on every run. The producer uses two empty Cargo
target directories, the locked standalone helper and the shared packager.
It tests the helper's private pipes, compares both builds byte for byte,
then checks the manifest and every decompressed file. The resulting
`talos-browser-0.1.0-x86_64-unknown-linux-musl.tbnd` contains only a static
helper, the project license and the [dependency notices](THIRD-PARTY-NOTICES.txt).
Read the SHA-256 of the entire TBND from `x86_64-unknown-linux-musl.json`.
Provenance and operator approval remain separate from this checksum.

### Repeat the pinned and live checks

In a private directory specified by `INSPECTORS`, provide the Linux x86_64
musl executables `talos` and `talos-plugin-testkit-x86_64-unknown-linux-musl`
from [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2).
Use the CLI binary inside `talos-x86_64-linux.tar.gz`. The producer verifies
their lengths and SHA-256 against the [existing CLI pins](../.github/computer-hosts.json)
and [Kit pin](../.github/testkit-release.json) before calling
`inspect-native`. The pinned tools inspect local files only. Installed
session tests need a [different host revision](../docs/tasks/browser-extraction.md).

On the disposable machine described above, run the following from the
repository root. The live path only executes helpers built in this checkout.

```sh
python3 -B scripts/build_browser.py bundles/browser-qualification \
  --inspect "$INSPECTORS" --chromium /opt/google/chrome/chrome --with-qualification
```

With `--chromium`, the [lifecycle check](qualification/lifecycle.py)
also exercises the normal helper on private pipes. It needs Linux pidfds,
inotify and access to procfs for its own children. It checks namespace
isolation, the exit of the observed processes and the unmount event for
the private profile filesystem. Run it only on a disposable machine.

The driver checks normal stop, browser disconnect and helper death.
It then pauses its own browser and waits for the helper to read a click.
Cancellation, a second outstanding request and loss of either pipe must
end a 30-second request in under five seconds. A separate 500 ms request
must expire with no reply. The driver checks for the helper's exit
notification between 500 and 1,000 ms after sending the request. Process
and mount checks run separately.
These checks run independently of the installed Talos CLI.

The normal package stays at the top level. Three labelled test packages
live under `qualification/replace`, `qualification/origin` and
`qualification/lost`. Each has its own JSON record and digest. The first
two replace the selected child or change its origin after the snapshot,
and wait for its new loader before returning the test snapshot. The third
suppresses the CDP click reply after a real effect. The test code checks
guard and counter values independently. Never select these packages as
normal candidates. They have separate build features and a separate
packaging command. No invocation flag or environment setting enables a fault.

The helper implements [decision 026](../docs/decisions/026-browser-session.md).
Talos starts it as an unprivileged process group leader on private stdin
and stdout pipes, with only HOME and TMPDIR set to the same owned 0700
directory. A normal stop returns stopped and exits successfully. A
terminal failure ends the process after an error frame when feasible.
Do not wait for a second acknowledgement or replay the request.

## Verify an installed host

This developer check runs the real Linux x86_64 CLI and Chrome on the
[disposable machine](#disposable-browser-checks). It requires a controlling
PTY, procfs for child processes, pidfds and inotify on private pipes and the
profile filesystem. Use a reviewed Talos build with the
[I420 entry point](https://github.com/wjhuang88/talos/pull/1526).
The [first run](../docs/tasks/browser-extraction.md#b6-first-installed-run-on-2026-12-26)
records the candidate, build commands and limitations. A matching version
string alone does not identify that code.

Build the four packages with the [pinned and live checks](#repeat-the-pinned-and-live-checks).
Keep the checkout and installed binaries in trusted private directories.
Set `TALOS_SOURCE` to the matching Talos checkout, `CLI` to the absolute
installed executable and `CLI_SHA256` to its independently verified
whole-file digest. From this repository's root run the two drivers.

```sh
PACKAGES="$PWD/bundles/browser-qualification"
CHROME=/opt/google/chrome/chrome
python3 -B browser/qualification/installed.py "$PACKAGES" \
  --talos "$CLI" --talos-sha256 "$CLI_SHA256" --chromium "$CHROME"
python3 -B "$TALOS_SOURCE/scripts/accept_browser_host.py" \
  "$CLI" "$PACKAGES" "$CHROME" --check-timeouts
```

Both tests answer prompts automatically for the four fixed test packages.
Never use them for an arbitrary helper or a real account. The plugin
[driver](qualification/installed.py) verifies the four package digests,
launches the opened CLI image and checks the helper, approval prompts,
results, pipe activity, counters and cleanup. It temporarily removes
and restores its own copy of the normal file. The host driver also
checks the 32-call limit and waits for the 120-second limits. Stop on
any unconfirmed cleanup. Check only this run's private resources before
repeating the test. Never repeat a click whose result is unknown.
