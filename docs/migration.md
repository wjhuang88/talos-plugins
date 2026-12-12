# Migration register

The cross-repository delivery owner is [PLUGIN-002](https://github.com/wjhuang88/talos/issues/1189). Component transfers are pending reviewed claims and source revisions.

| Candidate | Host owner | Plugin deliverable | Acceptance before cutover |
|---|---|---|---|
| Rust and Python | [Language composition](https://github.com/wjhuang88/talos/issues/616) | [Language extraction #4](https://github.com/wjhuang88/talos-plugins/issues/4), portable guests, examples, packaging | Clean independent build, pinned Test Kit pass, same-session requests from installed host |
| Browser | [WEB-007](https://github.com/wjhuang88/talos/issues/452) | Interactive executor and backend tests | Authorized real browser operation through production carrier |
| Computer | [COMPUTER-001](https://github.com/wjhuang88/talos/issues/1192) | Native backends, probes and device receipts | Linux, macOS and Windows evidence, reconnect recovery and [Windows cleanup](https://github.com/wjhuang88/talos/issues/1267) |

The [license decision](decisions/001-project-license.md) applies to original work. Preserve applicable upstream notices at import. At transfer, link the plugin-side owner and host evidence, then update both registers.

The [language CI handoff](language-ci.md) maps producer, consumer and host-release steps for the first candidate.
