# Browser receiving inventory

[Receiving #9](https://github.com/wjhuang88/talos-plugins/issues/9) tracks the official interactive executor. At [Talos 68438323](https://github.com/wjhuang88/talos/tree/684383238176d6879dea38f87c019bf8aba11663/plugins), the plugin tree contains the language guests, package tool and Computer workspace. No incubated Browser workspace was present. The BrowserExecutor implementations found under crates were examples and tests. Backend selection remains with [WEB-007](https://github.com/wjhuang88/talos/issues/452).

| Talos source | Owner and disposition |
|---|---|
| crates/talos-core/src/tool/browser_arguments.rs and crates/talos-tools/src/browser_executor.rs with its submodules | Talos retains the invocation contract, frame and origin admission, authorization, cancellation and output projection. |
| crates/talos-tools/examples/i295_browser_host.rs, crates/talos-runtime/tests/i295_browser_host.rs and tests/fixtures/browser-host-external/ | Keep SDK compatibility and fixture coverage with the host. |
| [Read-only connector #508](https://github.com/wjhuang88/talos/issues/508) | Retain its separate scope in Talos. |
| Selected interactive backend | Record source revision, license and notices, dependencies, backend tests and supported targets before importing into this repository. |

Before implementation, check the effective claim, [frame-aware contract](https://github.com/wjhuang88/talos/blob/684383238176d6879dea38f87c019bf8aba11663/docs/decisions/086-frame-aware-browser-invocation-boundary.md) and approved [shared carrier](https://github.com/wjhuang88/talos/issues/1189) decisions. The receiving owner must record the independent locked build and packaged digest. Integrated acceptance requires an installed official Bundle executing an authorized operation in a real browser, plus frame changes, disconnected targets and stale-reference handling. Record the browser version and link the corresponding host and plugin results.
