# 007 Package the Computer fixture for static inspection

Status: Effective only on the reviewed merge of [#77](https://github.com/wjhuang88/talos-plugins/pull/77) under [#10](../tasks/computer-extraction.md#fixture-packaging).

## Scope

The [default helper](../../computer/src/main.rs) uses a simulated desktop. Its v1 request and result let a maintainer test which exact bytes a platform build put in a package. Give the fixture its own identity. Never present it as an official desktop backend or include device permissions, probes, signing material, services or external commands.

Pin the [native manifest](https://github.com/wjhuang88/talos/blob/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/docs/decisions/136-native-tbnd-inspection.md) and [TBND framing](https://github.com/wjhuang88/talos/blob/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/docs/decisions/118-tbnd.md). Keep one TBND v1 file with a schema 4 manifest and a single Zstandard frame. Reuse the Rust encoder and limits in [decision 003](003-tbnd.md). Keep language packages at schema 3. Use only the published contract text and local fixtures to build. Do not depend on a Talos checkout or fetch a tool during packaging.

## Identity and contents

Use `talos-computer-fixture` for the Bundle and sole component, version `0.1.0`, host protocol range 1 to 1, capability `test.computer` version `1.0.0`, carrier `helper` and ABI 1 for the [v1 fixture](../../computer/v1/request.json). Use the same exact target in the Bundle and component. The file name for CI is `talos-computer-fixture-0.1.0-TARGET.tbnd`.

| Build target | Entry |
|---|---|
| `x86_64-unknown-linux-gnu` | `plugins/talos-computer-fixture/helper` |
| `aarch64-apple-darwin` | `plugins/talos-computer-fixture/helper` |
| `x86_64-pc-windows-msvc` | `plugins/talos-computer-fixture/helper.exe` |

Confirm each runner's actual compiler target. A requested target alone cannot prove the helper's origin. Only package the exact executable from that runner's tested release build in CI. Compare its bytes after independent decoding. Never launch a downloaded helper. Reject a mismatched target at qualification and withhold the candidate.

Include `assets/license` from the [project license](../../LICENSE) and `assets/third-party-notices.txt` for the locked no-default-features helper. Review the normal dependency set on all three targets under [decision 001](001-project-license.md). Recheck the notices when the graph changes. The portable language notices cover different code. Optional platform features require separate license and device review before distribution.

## Handoff

Until a Kit is published, compare the same CI files using the [reviewed candidate](https://github.com/wjhuang88/talos/actions/runs/49974894120) and [Talos inspection command](https://github.com/wjhuang88/talos/blob/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/docs/reference/LOCAL-BUNDLES.md#inspect-a-native-file). Verify the candidate's source and digest independently. Keep the [release pin](../../.github/testkit-release.json) empty pending a real release. Requalify with released tools before any cutover. Keep verification scripts in CI. Talos needs no interpreter, system archive utility or added runtime service. Signing, selection, installation, supervision and production delivery require separate decisions.
