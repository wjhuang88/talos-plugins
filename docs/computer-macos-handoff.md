# Apple Silicon 真机接手指南

> **历史记录，适用于 [#239](https://github.com/wjhuang88/talos-plugins/pull/239) 的按钮候选。**
> 新的验收请直接按[统一真机接手指南](computer-visual-handoff.md)选择 `macos`。
> 新入口已包含本页 18 个按钮用例，随后运行扩展用例。无需先执行本页命令。

[插件 #210](https://github.com/wjhuang88/talos-plugins/issues/210) ·
[认领 #211](https://github.com/wjhuang88/talos-plugins/pull/211) ·
[I006 / C8](iterations/I006-computer-actions.md#platform-handoff) · 维护者 wjhuang88

在隔离的 Apple Silicon 真机上，验证本地构建的
`talos-computer 0.2.0` 能否安全地观察自建 AppKit 窗口并按下指定按钮。
[此前四次托管测试](tasks/computer-actions.md#appkit-visibility-after-launch)
均通过前 3 项，在首次正向取图前停止。真机要在同一轮中验证完整的 **18 项视觉用例**。

## 复制给测试机上的 Codex

```text
请先读 https://github.com/wjhuang88/talos-plugins/blob/main/docs/computer-macos-handoff.md
接手 #210 的 Apple Silicon 真机按钮验收。按文档固定源码，在新目录本地构建。
先核对隔离桌面、权限和工具。只有操作者分别同意本轮本地取图和用 AXPress 激活测试按钮后，
才执行一次文档中的视觉套件。遇到失败立即停，不重试、不改权限、不操作其他窗口。
按模板在这里给我脱敏回执。不要上传文件、公开发帖、改代码或发版。
```

先保留本页。**文档与被测源码位于不同提交**，固定源码里找不到本页。
无需另一台机器的 `bundles/`、下载的助手或已安装的 Talos。
保留 [0.1.0](tasks/computer-extraction.md)、[七项语义测试](tasks/computer-actions.md#native-semantic-receipts-on-2026-12-31)
和 [Talos I445 回执](https://github.com/wjhuang88/talos/issues/1629#issuecomment-8242400505)，均不用重跑。
本次不要求 [Intel Mac 真机](decisions/022-computer-intel-mac.md)。

## 1. 操作者确认环境

- 在运行 macOS 15 或更新版本的 Apple Silicon 真机上，用临时普通账户本地登录并保持解锁。
  仅用无个人数据的测试桌面，单屏、非镜像、1× 或 2×。不用日常登录、远程桌面、虚拟机、Rosetta 或 CI。
- 在系统设置的“隐私与安全性”中只读核对实际启动链已有的“辅助功能”和“屏幕录制”
  （部分版本称“屏幕与系统音频录制”）授权。换启动应用可能改变权限归属。
  缺失、弹出授权提示或不确定时停下，记录缺项。不要授予、重置或绕过权限。
- **操作者分别同意**本轮只在本机内存处理合成窗口图像，以及只由脚本对该窗口执行
  `AXPress` 测试。正常完成时两个独立用例各产生一次按钮效果。上面的接手指令和系统已有权限
  都不能代替同意。禁止截图留存、录屏、将图像发送给模型、全局输入和指定外部 PID。

以下命令适用于本机 zsh 或 Bash。先核对工具与控制台用户，任何一步失败都停在该步。
需要原生 Python 3.14（含 zstd）、Rust 1.99.0 和匹配的 Apple 开发工具。
若缺少工具或授权，本轮只交回前置阻塞项。

```sh
(
  set -eu
  sw_vers
  test "$(sw_vers -productVersion | cut -d. -f1)" -ge 15
  test "$(uname -m)" = arm64
  test "$(id -u)" -ne 0
  test "$(id -u)" = "$(stat -f %u /dev/console)"
  test -z "${CI:-}${GITHUB_ACTIONS:-}${GITHUB_RUN_ID:-}${GITHUB_RUN_ATTEMPT:-}"
  python3.14 -I -B - <<'PY'
import platform, sys
from compression import zstd
print(platform.python_version(), platform.machine())
sys.exit(sys.version_info[:2] != (3, 14) or platform.machine() != "arm64")
PY
  export RUSTUP_TOOLCHAIN=1.99.0
  rustc -vV
  rustc -vV | grep -qx 'host: aarch64-apple-darwin'
  rustc -vV | grep -qx 'release: 1.99.0'
  cargo --version
  xcrun swiftc --version
  xcrun clang --version
  xcrun --sdk macosx --show-sdk-version
  xcrun --find vtool >/dev/null
  echo '工具和控制台用户检查通过'
)
```

## 2. 单独检出被测源码

使用 [#237 合入的源码](https://github.com/wjhuang88/talos-plugins/tree/31cb3fff4b8f75a4ac538ea59b9dfb94275f449a)。
在本机记下最后打印的目录，后面的命令都以这个 `src` 为工作目录。
Codex 每次执行命令时要重新指定该目录，不依赖上一条命令的变量或当前目录。

```sh
(
  set -eu
  umask 077
  rev=31cb3fff4b8f75a4ac538ea59b9dfb94275f449a
  work=$(mktemp -d "${TMPDIR:-/tmp}/talos-appkit.XXXXXXXX")
  git clone --no-checkout --no-tags https://github.com/wjhuang88/talos-plugins.git "$work/src"
  cd "$work/src"
  git checkout --detach "$rev"
  test "$(git rev-parse HEAD)" = "$rev"
  test -z "$(git status --porcelain)"
  pwd -P
)
```

## 3. 获得两项同意后运行一次

确认操作者在场，窗口能正常显示，构建期间可取得锁定依赖。不要单独启动测试应用或传入助手。
[驱动](../scripts/qualify_computer_ax_actions.py)会构建两次、比较助手和包、检查被动握手，
再编译[双按钮应用](../computer/qualification/macos/visual-app.swift)。每项使用新的测试窗口。
请保留 `--approve-local-buttons`，否则会运行另一套语义测试。不要加 `--hosted-appkit`。

```sh
(
  set -euo pipefail
  umask 077
  export SOURCE=31cb3fff4b8f75a4ac538ea59b9dfb94275f449a
  export RUSTUP_TOOLCHAIN=1.99.0 CARGO_TERM_COLOR=never
  test "$(git rev-parse HEAD)" = "$SOURCE"
  test -z "$(git status --porcelain)"
  test ! -e target/appkit-check
  test ! -L target/appkit-check
  rc=0
  python3.14 -B -u scripts/qualify_computer_ax_actions.py --isolated-macos-desktop \
    --approve-local-buttons --output target/appkit-check 2>&1 |
    LC_ALL=C awk '/^Source [0-9a-f]+ macOS [0-9.]+ aarch64-apple-darwin fixture [0-9a-f]+$/ ||
         /^Checking [a-z-]+$/ ||
         /^PASS AppKit metadata and filter only, clicks=0 guard=0$/ ||
         /^PASS buttons [a-z-]+ scale=[12] images=[0-9]+ clicks=[0-9]+ guard=[0-9]+$/ ||
         /^ValueError: (unexpected capabilities|no unique eligible window|unrecognized AppKit target|missing effect after lost receipt|AX readback mismatch)$/ ||
         /^ValueError: AppKit metadata probe [a-z()0-9A-Z -]+$/ ||
         /^ValueError: fixture request [0-9]+ failed with [a-z_]+$/ {print; fflush()}' || rc=$?
  printf 'exit=%s\n' "$rc"
  exit "$rc"
)
```

过滤器只显示固定格式的摘要。构建期间可能长时间无输出，请等进程结束。
未见 `Source` 行时，记为启动或构建阶段未确认，按第 5 步检查是否已经产出文件。
若没有固定错误分类，填“未知”，不要取消过滤再跑。
测试期间不要点击、键入、切换应用或移动窗口。操作者接管、撤销同意或出现意外窗口时，
立即中止本轮驱动，确认其子进程退出。不要为取回输出而再跑。

## 4. 判读本轮结果

**全部通过**要求 `exit=0`、`Source` 行的提交与架构正确、下列探针成功行出现一次，
且按表顺序逐项收到 18 条 `PASS buttons`，无缺项或重复。`Checking` 只表示开始。
探针在 `Checking click` 之后、首次正向取图之前单独执行，不计入 18 项。

```text
PASS AppKit metadata and filter only, clicks=0 guard=0
```

| [用例](../scripts/qualify_computer_buttons.py)（按执行顺序） | 每项 images | 每项 clicks | 核对内容 |
| --- | ---: | ---: | --- |
| `deny` | 0 | 0 | 不发送观察请求 |
| `secure-before`、`cover-before` | 0 | 0 | 安全字段或遮挡时拒绝观察 |
| `click` | 1 | 1 | 应用计数增加一次，已消费的引用被拒绝 |
| `margin` | 1 | 0 | 拒绝边缘点 |
| `stale` | 2 | 0 | 第二次观察使旧引用失效 |
| `relist`、`unsupported` | 1 | 0 | 重列窗口后拒绝旧引用，拒绝未声明的滚动 |
| `rename`、`duplicate`、`move`、`move-window`、`disable`、`focus`、`resize`、`secure`、`cover` | 1 | 0 | 状态改变后拒绝点击 |
| `lost` | 1 | 1 | 主动丢弃回执，由独立应用确认一次效果，终止助手，无重放 |

每行 `scale` 为实际的 1 或 2。目标是蓝色 Open，激活后变为 Done，绿色 Other 始终 `guard=0`。
合计 16 张经掩码检查的图像、2 次目标按钮激活、0 次相邻按钮激活。
驱动在内存校验按钮区域以外全黑，并检查应用独立计数。
不要手工操作私有管道。交互助手以空环境运行 `--actions PID`，
`macos-visual` 只有在屏幕录制权限预检通过时才在七项语义能力后增加 `observe` 和 `click`。
仅有七项时视觉套件无法继续。旧 `--session` 保持六项。

**未通过时保留已完成项**。例如前三项通过后，若在 `Checking click` 出现
`AppKit metadata probe stopped at containing-layer (dock-level unit-alpha display-sized filtered-contained)`，
记作 3/18，已完成项各计数为零，正向取图未开始，其余 15 项未完成。
该分类不能确定遮挡者。不得关掉其他应用、调整窗口层级、改系统显示或放宽遮挡检查。
按最后一条完整结果记录。**只有收到完整的 `PASS buttons lost` 行，且 `images=1 clicks=1 guard=0`，
才能确认该项发生一次效果**。任何可能已派发但未获独立确认的操作，包括 `lost` 中途退出，
均记为“效果未知”。不得推断为零、补点、重放或自行重跑。

## 5. 只读核对并交回结果

即使交互失败，构建记录可能已生成。若 `target/appkit-check/` 里有
`aarch64-apple-darwin.json` 和 `talos-computer-0.2.0-aarch64-apple-darwin.tbnd`，
在同一源码根目录核对记录、包内助手、许可和第三方声明。缺件或校验失败单独记录，不补造、不改写。

```sh
python3.14 -I -B - <<'PY'
from pathlib import Path
import sys
sys.excepthook = lambda *_: print("Static check failed", file=sys.stderr)
sys.path.insert(0, "scripts")
from check_computer_session import candidate_report, digest, require
from test_computer_fixture import check
target = "aarch64-apple-darwin"
source = "31cb3fff4b8f75a4ac538ea59b9dfb94275f449a"
archive, data, _ = candidate_report(Path("target/appkit-check"), target, source,
                                    None, None, actions=True, visual=True)
helper = Path("computer/target") / target / "release/talos-computer-helper"
require(not helper.is_symlink() and helper.stat().st_size == data["helper_bytes"]
        and digest(helper) == data["helper_sha256"], "helper mismatch")
require(check(archive, target, helper, session=True, actions=True, visual=True)
        == data["sha256"], "archive mismatch")
for key in ("source", "feature", "bytes", "sha256", "helper_bytes", "helper_sha256",
            "lock_sha256", "notices_sha256"):
    print(key, data[key])
PY
```

静态命令应打印 8 项并以 0 退出。JSON 是交互前的构建记录，保留 `device=false`、`installed_host=false`。
AppKit 程序的 SHA-256 取自 `Source` 行末的 `fixture`。按[决策 024](decisions/024-computer-source-acceptance.md)
分别记录源码行为和实际字节。SDK 不同可使摘要与[本地候选](tasks/computer-actions.md#unix-button-handoff-for-talos)
不同，记录差异供复核，不用为追平摘要重做桌面测试。

将下面的回执填好交给发起人。没测的写“未运行”，无法确认的写“未知”。
临时目录可能被系统清除。交接前将配对的 TBND 和 JSON 原样保存在本机不自动同步的私有目录，
供插件维护者经授权接收并用[固定的 Test Kit](../.github/testkit-release.json) 静态验包。
该工具固定为 Linux x86_64 版本，无需在 Mac 上运行。确认交接完成后仅清理本轮临时目录。
不上传截图、日志、异常堆栈、管道数据、路径、账户、PID 或窗口标识。未经单独授权不发帖或附文件。

```text
#210 C8 Apple Silicon 真机按钮验收 | 日期和时区 =
结论 = 通过 / 前置阻塞 / 未通过 / 中断且效果未知
源码完整 SHA =                         检出干净 =
目标 = aarch64-apple-darwin            配置 = macos-visual
macOS 版本和构建号 =                   本地隔离登录、单屏非镜像、倍率 =
已有辅助功能 / 屏幕录制 =              本轮同意本地取图 / AXPress =
Python / Rust / Swift / Clang / SDK =
TBND 字节数和 SHA-256 =                助手字节数和 SHA-256 =
fixture SHA-256 =                      锁文件 / notices SHA-256 =
静态核对 =                             配对文件保留 / Kit 验包 =
元数据探针 =                           退出码 =              已通过 = __/18
按顺序列出已完成的 PASS buttons 行（仅用例、scale、images、clicks、guard）
已完成项合计 images / clicks / guard =  lost 独立计数及有无重放 =
首个未通过阶段和固定错误分类 =          未完成项及不确定效果 =
测试进程退出 =                         后续缺口 =
```

结果归入 [#210 的任务记录](tasks/computer-actions.md#appkit-visibility-after-launch)。
按[决策 029](decisions/029-computer-actions.md)，本轮只覆盖上述源版本和本机环境。
权限变化、锁屏与登出、已安装宿主的图像路径和公开分发仍需分别验收。
