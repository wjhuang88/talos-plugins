# Computer receiving inventory

[Receiving #10](https://github.com/wjhuang88/talos-plugins/issues/10) is at intake. The [host domain owner](https://github.com/wjhuang88/talos/issues/1192) owns the public contracts and integrated device acceptance. The [delivery owner](https://github.com/wjhuang88/talos/issues/1189) owns the common process carrier and verified installation.

The [source tree](https://github.com/wjhuang88/talos/tree/006684546dcaa94bdb82ec92811c3a6df20177b4/plugins/computer) has Git tree ID `afffbd83b52cabfaf64ed99e0485876c1947545f`. Recheck the tree against the current domain owner before import. The proposed receiving prefix is `computer/` with its own Cargo workspace. Preserve relative paths within that prefix.

| Source under Talos plugins/computer | Receiving disposition and acceptance |
|---|---|
| Cargo.toml, Cargo.lock, rust-toolchain.toml, .gitignore, README.md | Keep the pinned workspace and original qualification history. Adapt the README to distinguish standalone commands from the host SDK example. |
| src/, examples/ | Receive helper sources, platform backends, local tests and the niri and X11 examples. Verify locked builds and tests independently on the advertised platforms. |
| v1/request.json, v1/success.json, v1/error.json | Keep local inputs for the deterministic helper. Compare them with the host-owned SDK contract in the domain review before cutover. Talos retains its public contract and computer_helper_interop example. |
| qualification/linux/ | Carry the X11, niri and AT-SPI probes and replay scripts. Record display environment, target identity, granted permissions and observed results for each supported backend. |
| qualification/macos/ | Carry Swift AX/window probes, paired_pixels.rs and the README. Replace the host CI compilation step with plugin CI and retain device evidence for authorized accessibility and capture operations. |
| qualification/windows/ | Include the nested UIA workspace and lockfile, PowerShell drivers, WGC manifest, source and xcap lockfile. Record native UIA and capture results. Keep [Windows cleanup #1267](https://github.com/wjhuang88/talos/issues/1267) visible at handoff. |
| qualification/semantic/ | Keep the replay harness with backend qualification. Compare outcomes with versioned host fixtures. |

After an effective receiving claim, verify the exported tree in isolation with `cargo test --locked --no-default-features` and `cargo run --locked --quiet < v1/request.json` from the helper root. The prior Linux export passed 13 fixture tests. Native platform receipts, signed artifacts and host recovery remain open. The host must independently read the target after a lost write receipt, observe one dispatch across reconnect, reject stale references and run a delivered-receipt control. Link both source revisions and the verified rollback release before retiring the previous producer.
