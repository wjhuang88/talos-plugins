# Computer 视觉操作真机接手指南

[插件 #210](https://github.com/wjhuang88/talos-plugins/issues/210) · [I006 / C8](iterations/I006-computer-actions.md#platform-handoff) · [主仓 #1650](https://github.com/wjhuang88/talos/issues/1650) · 维护者 wjhuang88

**一次验收只选一行。先检查环境，获得本轮同意后再运行一次。**
已完成的 0.1.0、无图语义、Windows 预览和 [I445](https://github.com/wjhuang88/talos/issues/1629#issuecomment-8242400505) 验收继续有效，不用重做。
Mac 的本轮命令已包含 [#239](https://github.com/wjhuang88/talos-plugins/pull/239) 的 18 个按钮用例，不要先跑旧手册。
本轮验证同一组 [12 项视觉操作](../computer/actions/compatibility.md)，四条路径均禁止退回部分能力。
版本号同为 0.2.0，务必按源码和实际摘要区分[五个未发布候选](tasks/computer-actions.md#five-visual-candidates-for-talos)与旧预览。

| 现场 | 选择值 | 本轮目标 | 已有证据和限制 |
| --- | --- | --- | --- |
| Apple Silicon，macOS 15+ | `macos` | 先过按钮与遮挡检查，再做扩展动作，合计 18 + 14 项 | 优先。此前托管机在首次正向取图前因遮挡停止 |
| Windows x64，单屏 | `windows` | 优先 200% 实际 192 DPI，13 + 26 项 | 托管机已过 96 DPI 的 13 + 26 项，旧宿主的 150% 保留原范围 |
| Windows x64，真实双屏 | `windows-second` | 13 + 27 项，含一次跨屏后拒绝旧引用 | 若同时具备 200% 和双屏，选此行一次即可 |
| Linux x86_64 或 ARM64，原生 X11 | `x11` | 专用登录中 24 项，记录实际 1× 或 2× | 两种 CPU 已有隔离测试，x86_64 另有虚拟登录 |
| Linux 两种 CPU，专用 Sway | `wayland` | 1× 单屏原生窗口 24 项，和 X11 分开登录 | 普通 Wayland 不适用。无需为了本轮改装日常桌面 |

[隔离应用实测记录](tasks/computer-actions.md#isolated-application-results-on-2027-01-01-utc)已覆盖 Windows x64 和两种 Linux CPU 的 X11、专用 Sway。三条路径均按原序执行了 `sample`，另验三项语义操作。Linux 使用模拟登录服务。Mac 新样例仅通过构建和无桌面检查，实际效果待验证。

Intel Mac 依[决策 022](decisions/022-computer-intel-mac.md)维持次级支持。有原生设备才另记 `macos`，不要求寻找真机或用 Rosetta 代替。Linux 每种 CPU 各一包，同一包支持两个明确选择的显示后端。

## 本轮逐项核对

四条路径使用同一份 [visual.json](../computer/actions/visual.json)。样例有 12 对请求和结果，实际调用 9 种操作，另有 3 种语义操作须在同一份助手的完整能力模式下验证。各端用例数因平台特有的拒绝场景而异。

| 操作 | 通过依据 |
| --- | --- |
| `capabilities` | 打开前逐项匹配原样例的有序 12 项。缺项、多项、重复、错序均停止。先前 16 种尾部按位编号，只有 15 通过。九项旧样例仅用于拒绝测试 |
| `open_session`、`list_windows` | 仅绑定本轮新建进程，取得新的会话标识和唯一合格窗口，后续观察须与两者一致 |
| `observe` | `sample` 在第 4、6、8、10 个请求分别取得一份新鲜的单窗图像。检查像素尺寸、缩放、方向、遮罩、目标标志和引用唯一性 |
| `scroll`、`click` | 第 5 项纵向滚动 −1，Windows 收到一次 −120，GTK 和 AppKit 的数值从 5 变到 6。第 7 项点击一次。核对 Windows 详情变化或 Unix 目标按钮计数，邻窗和保护控件均无事件 |
| `press_key`、`type_text` | 第 9 项按下并松开一次向右方向键。第 11 项插入 `中文✓`。应用独立核对原 `LR` 变为 `L中文✓R`，光标偏移为 4，且没有选区 |
| `close_session` | 第 12 项关闭，随后核对停止回执、助手正常退出、无额外数据和测试程序最终计数 |
| `observe_semantic`、`invoke_element`、`set_value` | 同一构建的独立用例，Windows 看语义组 `success`，GTK 与 AppKit 看扩展组 `all`。区分两个具名按钮和一个不泄露内容的空名编辑控件。目标按钮经语义调用一次，重新观察后使用新引用，把整值替换为 `目标✓` 一次。Unix 另有一次像素点击，独立计数合计两次 |

`sample` 使用应用实际像素点、窗口和短期引用。每次动作后向测试应用独立核对累计状态，确认当前效果且没有提前发生的下一步。测试应用在需要时自行把焦点移到自己的编辑控件，随后再观察。严禁全局注入、跨应用切换、重放或自动改走七项模式。

区分“通过”“待验证”“受阻”和“效果未知”。解析、完整声明、预期拒绝和系统拒绝都不能证明相应正向效果。已完成的原用例保留原证据，不能据此补记新增的 `sample`。当次正例受阻即停止，无需为了凑数重跑。旧 `--session` 六项、旧 Unix 动作七项、旧 Windows 动作七项或十二项保持各自范围。

这里检查本地合成应用。已安装宿主仍须单独验证指定应用、唯一窗口、本地取图、对本轮模型披露、逐动作确认和观察仅用一次。拒绝任一必要条件即停。下列命令不使用模型，不能代替这些授权或宿主验收。

## 复制给测试机上的 Codex

```text
请先读 https://github.com/wjhuang88/talos-plugins/blob/main/docs/computer-visual-handoff.md
接手 #210 的一次本机验收。只选当前测试机具备条件的一行，先核对固定源码、工具、隔离登录和已有权限。
等我分别确认本轮仅在内存取测试窗口图像、只对本轮自建应用做规定动作，再按文档执行一次。
先确认操作者可独立中止本轮驱动。只看工具版本、固定提示和过滤后的计数与摘要，勿打印本机路径。
不要访问日常桌面，不代授权限、不改系统、不上传任何图像。
若选 X11，先看“X11 拒绝场景”。保留原始登录环境，禁止读取或转交凭据、改服务器访问控制、切换后端或人为制造故障。
失败或中断立即停止，不重试。按文档末尾模板在本会话交回脱敏结果。不要发帖、推代码或发布。
```

## 开始前

1. 操作者在场，使用专用测试机和全新普通账户的本地解锁登录。在不参与云同步的本机私有目录中工作，只放合成数据，不接入个人资料、日常应用或其他用户的会话。使用可信的本机工具链和原生 CPU，禁止 Wine、转译、远程桌面、虚拟机和 CI 代替物理记录。
2. **两项同意分别记录**。一项只允许在内存采集和处理脚本创建的测试窗口图像，另一项只允许测试应用内的语义激活、整值替换、点击、滚动、测试文本插入、定向按键及拒绝和丢回执用例。Mac 包含两个测试应用与元数据预检，双屏另确认移动测试窗。系统已有权限、此前同意和命令参数都不能代替本轮同意。
3. 缺工具、权限或隔离条件时只交回缺项。不要自动授权、重置权限、修改登录器或显示配置。不要提供外部 PID、下载的助手、旧包或真实应用。**禁止将像素发给模型**。不要录屏、截图、保存完整终端、开启 shell 跟踪或把管道内容写盘。
4. **先确认可以独立中止本轮驱动**。操作者需能通过启动命令的独立控制通道取消本次作业并核对其子进程，无此条件就停止。不要向测试窗口发送 Ctrl+C。按 [Bash 信号规则](https://www.gnu.org/software/bash/manual/html_node/Signals.html)和 [Windows 控制台规则](https://learn.microsoft.com/en-us/windows/console/ctrl-c-and-ctrl-break-signals)，只中断外层 shell 或关闭终端不能保证子进程退出。
5. 开始后不要点击、打字、移动窗口、切换应用或改变缩放。若有授权弹窗、意外目标、测试程序之外的遮挡、撤销或人接管，立即中止驱动，确认本轮子进程已退出。可能已派发的动作记为“效果未知”，仅用独立计数核对，不重试或补发。若无法确认已退出，停止使用该测试登录，交由操作者处理。

### 各平台前置条件

**macOS** 使用隔离的非镜像单屏控制台，倍率 1× 或 2×。核对启动链已有辅助功能、屏幕录制和事件发送权限。需要 Apple 的 Swift、Clang、SDK 和 vtool。仅采用脚本内置的 Swift 双按钮窗口和 [AppKit 扩展应用](../computer/qualification/macos/README.md#complete-local-actions)。按键要求已登记的响应者。若仍显示 `containing-layer`，保留这次拒绝，不隐藏图层、不关闭其他应用、不放宽判断。

**Windows** 使用同一非管理员身份、同一完整性级别和解锁的交互桌面，支持 UIA 与 Windows Graphics Capture。需要原生 x64 MSVC、Windows SDK 和 .NET Framework 4.x 的 `csc.exe`。C# 只编译两个本地 WinForms 测试程序，发布助手由 Rust 构建。提前选好显示配置并记录实际 DPI。双屏要求两个真实扩展显示器。

**Linux** 仅使用预先准备好的临时普通账号 `talos-qa`，避免把工作登录当测试台。需 systemd-logind、seat0、唯一活动图形登录、关闭 linger，以及标准的用户私有运行目录和会话总线。请操作者确认无个人数据。设备驱动会检查 [`loginctl show-session self`](https://www.freedesktop.org/software/systemd/man/latest/loginctl.html) 的实际登录和 [会话标识](https://www.freedesktop.org/software/systemd/man/latest/pam_systemd.html)。只允许同一用户另有服务管理器。每次登录只接受一次，失败也保留标记，不删除标记绕过限制。需要 GTK 4 开发文件、AT-SPI、C17 编译器、pkg-config 和已安装的同 CPU musl Rust 目标。

- [登录检查](../computer/qualification/linux/actions/desktop.py)要求原有 `XDG_SESSION_ID` 与当前会话一致，`XDG_SESSION_TYPE` 对应所选后端，`XDG_RUNTIME_DIR=/run/user/<uid>`，`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/<uid>/bus`。存在 SSH、CI、`XAUTHORITY`、`AT_SPI_BUS_ADDRESS`、`DBUS_SYSTEM_BUS_ADDRESS` 或 `WAYLAND_SOCKET` 等覆盖变量即停止。只在本机核对，勿增删变量绕过检查。
- X11 要求本地同 UID、同 PID 命名空间的受信 Xorg、单屏、`DISPLAY=:N`、XComposite，无 `WAYLAND_DISPLAY` 或 `SWAYSOCK`。[Xorg 实际文件](../computer/src/x11/buttons/server.rs)须为 `/usr/lib/Xorg`、`/usr/lib/xorg/Xorg` 或 `/usr/bin/Xorg`，归 root 所有且组与其他用户不可写。服务器须已允许[本地测试用户](https://www.x.org/releases/current/doc/man/man7/Xsecurity.7.xhtml#heading5)无凭据直接连接。应用的无边框窗口直接位于根窗口下，需自然获得焦点和 400 × 224 的逻辑尺寸。
- 原生 Wayland 仅限预置 [Sway 1.12 和 talos_scene_v2](../computer/integrations/sway/README.md) 的专用系统。`/usr/bin/sway` 必须归 root 所有且组与其他用户不可写。预置环境须已关闭 Xwayland、无 `DISPLAY`，使用单一可见浮窗、无边框、无覆盖层。`WAYLAND_DISPLAY=wayland-N` 和 `SWAYSOCK=/run/user/<uid>/sway-ipc.<uid>.<pid>.sock` 对应的套接字须直属同一 0700 运行目录，属于同一用户及同一合成器。普通 Sway、niri、GNOME、KDE 均不以全屏裁剪替代。测试程序独立核对同一原生 GTK 顶层和 Wayland 表面，核对接收控件及事件。隔离合成器的额外取图计数只在专用实验环境可得，现场不采集桌面日志。
- 两条路径都只操作新 GTK 窗口。按键由应用登记的同一控制器同步处理按下和松开，不产生物理键盘事件。无接收器时拒绝按键。若没有上述测试环境，保留缺项。不要把 [verify.sh](../computer/qualification/linux/actions/README.md#complete-local-actions) 的模拟登录或[无盘虚拟登录](../computer/qualification/linux/actions/seat.md)记成真机结果。

### X11 拒绝场景

**不读、不复制、不转交 Xauthority 或任何 X11 凭据。** 不运行 `xauth`、`xhost`，不放宽访问控制、不禁用认证。不得清掉冲突变量再试、另开显示服务、切换 Wayland 或退回无图操作。若服务器需要凭据或无法证明归属，停止视觉验收。

[离线用例](../computer/actions/vectors/README.md#x11-refusals)由插件仓在含这些用例的版本上运行。下方固定的真机源码覆盖原有 23 项和新增的完整序列。表中列出集中核对时各方应观察的边界。**现场只记录自然遇到的首个阻塞，不主动改变量、锁屏、切换登录或制造遮挡。**

| 编号和观察方 | 应拒绝的情形 | 核对停止位置 |
| --- | --- | --- |
| X1 · 宿主 | 未显式选择并批准 X11 视觉路径，或包、平台、摘要不符 | 不启动 X11 视觉助手。旧会话和独立无图路径只传经审核的本地会话总线，不带显示环境 |
| X2 · 宿主、驱动 | 原始环境的会话类型缺失或非 `x11`，存在 `WAYLAND_DISPLAY`、`WAYLAND_SOCKET`、`SWAYSOCK` 任一项（含空值），或显示名非规范本地 `:N` | 在清理子进程环境前检查父环境。宿主启动前复核，显示变化也停止。仅允许十进制 0 至 65535，无前导零、主机名或屏号 |
| X3 · 驱动、助手 | 驱动发现 `XAUTHORITY` 变量（含空值），或服务器拒绝空认证、要求补充认证 | 驱动仅查变量是否存在，在构建前停止。宿主不查凭据值，只能在总线外增传 `DISPLAY` 和 `XDG_SESSION_TYPE=x11`。助手连接被拒即停，不补认证 |
| X4 · 助手 | 非本地套接字、不同用户、root 对端、PID 命名空间不符、Xwayland、未知或已替换的服务器 | 无法确认对端即拒绝。仅隔离测试可用同用户受信 Xvfb，真机记录只认 Xorg |
| X5 · 驱动、助手 | 登录、用户、活动席位、类型或显示不匹配，远程、锁定、撤权、状态未知或收到失效信号 | 驱动在 GTK 就绪后再次检查。助手取图、交图、派发前由 login1 和实时状态复核。禁止新的读取、交图或动作 |
| X6 · 助手 | XRes 无法唯一确认选中进程、同进程竞争窗口、焦点或几何变化、遮挡、旧观察 | 检出失效后不读取新像素、不开始交图、不激活目标或邻窗。疑似已送达时只独立核对，禁止重放 |

若撤销发生在[私有管道写入](../computer/src/transport.rs)开始后，宿主须中止并丢弃本次图像，禁止使用或转交。已经写出的字节无法收回，无法确认的部分交付记“未知”。

各项独立记录证据来源。握手成功或报齐 12 项不能证明能取图。收到零份图像不能推断底层读取为零。缺少独立计数填“未知”，不要自行推断拒绝原因。预期拒绝只计对应负例，不抵扣 24 项和 34 份图像。没有执行的宿主或真机检查填“未验”。

## 只读预检和独立检出

以下使用 Bash。Windows 用已加载 x64 开发工具的 Git Bash，使用原生 Windows Python。
先保留本页，文档提交晚于被测源码。测试机不需要共享工作目录或已安装的 Talos。
操作者先在本机准备一个空的私有临时目录。三个命令块都从该目录分别执行，无需打印或传递绝对路径。
每段都在子 shell 中运行，结束后回到原处。任何一步退出非零或缺少成功标记就停止，不要去掉错误输出过滤。

```bash
(
  set -euo pipefail
  umask 077
  rev=38e75def613b761a19a6395be946b5798fce7c8c
  mkdir talos-visual-210
  git clone -q --no-tags --no-checkout -c core.autocrlf=false https://github.com/wjhuang88/talos-plugins.git talos-visual-210/src
  cd ./talos-visual-210/src
  git checkout -q --detach "$rev"
  test "$(git rev-parse --verify HEAD)" = "$rev"
  state=$(git status --porcelain)
  test -z "$state"
  printf 'Source checked %s\n' "$rev"
) 2>/dev/null
```

看到 `Source checked` 和对应源码后再预检。需要已安装的原生 Python 3.14（含 zstd）、Rust 1.99.0 和锁定依赖的构建条件。此阶段不启动测试窗或助手。

```bash
(
  set -euo pipefail
  test ! -L talos-visual-210 && test ! -L talos-visual-210/src || exit 2
  cd ./talos-visual-210/src
  export RUSTUP_TOOLCHAIN=1.99.0
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64|Darwin-x86_64)
      py=python3.14
      test "$(id -u)" -ne 0
      test "$(id -u)" = "$(stat -f %u /dev/console)"
      test "$(sw_vers -productVersion | cut -d. -f1)" -ge 15
      sw_vers
      xcrun swiftc --version | sed -n '1p'
      xcrun clang --version | sed -n '1p'
      xcrun --sdk macosx --show-sdk-version
      xcrun --find vtool >/dev/null ;;
    Linux-x86_64|Linux-aarch64)
      py=python3.14
      test "$(id -un)" = talos-qa
      test "$(id -u)" -ne 0
      rustup target list --installed | grep -Fx "$(uname -m)-unknown-linux-musl"
      cc --version | sed -n '1p'
      pkg-config --modversion gtk4 ;;
    MINGW*-x86_64|MSYS*-x86_64)
      py=python
      winroot=$(cygpath -u "$WINDIR")
      test -f "$winroot/Microsoft.NET/Framework64/v4.0.30319/csc.exe"
      command -v cl.exe >/dev/null
      sdk=${WindowsSDKVersion%\\}
      sdk=${sdk%/}
      [[ $VCToolsVersion =~ ^[0-9.]+$ && $sdk =~ ^[0-9.]+$ ]] || exit 2
      printf 'MSVC %s SDK %s\n' "$VCToolsVersion" "$sdk" ;;
    *) exit 2 ;;
  esac
  "$py" -I -B -c 'import os, platform, sys; from compression import zstd
if sys.version_info[:2] != (3, 14) or any(k in os.environ for k in ("CI", "GITHUB_ACTIONS", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")): sys.exit(2)
print(platform.python_version(), platform.system(), platform.machine())'
  rustc -vV | tr -d '\r' | grep -E '^host: [a-zA-Z0-9_-]+$'
  rustc -vV | tr -d '\r' | grep -Fx 'release: 1.99.0'
  cargo --version
  printf 'Preflight checked\n'
) 2>/dev/null
```

看到 `Preflight checked` 后核对 `rustc -vV` 的 host 与 Python、物理 CPU 一致。Linux 使用 GNU 工具链构建同架构 musl，Windows 使用 `x86_64-pc-windows-msvc`。Apple Silicon 的 Python 要显示 arm64，Rust 为 `aarch64-apple-darwin`。

## 获得同意后运行一次

仍在第一段开始前的私有临时目录。把 `CHOOSE_ONE` 换成上表的一个选择值，再执行这一整段。其他参数保持不变。
驱动会在本机独立构建并比较两次，先做被动握手，随后运行对应交互套件。
[输出检查器](../computer/qualification/visual_receipt.py)只读取管道和本地文件，按固定格式给出检查结果。[管道状态](https://www.gnu.org/software/bash/manual/html_node/Pipelines.html)在结束时才汇总，过滤器无法中止驱动。构建时可能数分钟没有输出。不要另开窗口或强制重跑。

```bash
(
  set -euo pipefail
  umask 077
  route=CHOOSE_ONE
  test ! -L talos-visual-210 && test ! -L talos-visual-210/src || exit 2
  cd ./talos-visual-210/src
  export SOURCE=38e75def613b761a19a6395be946b5798fce7c8c
  export RUSTUP_TOOLCHAIN=1.99.0 CARGO_TERM_COLOR=never
  test "$(git rev-parse --verify HEAD)" = "$SOURCE"
  state=$(git status --porcelain)
  test -z "$state"
  for dir in target computer/target; do test ! -e "$dir" && test ! -L "$dir" || exit 2; done
  test -f computer/qualification/visual_receipt.py
  case "$(uname -s)-$(uname -m)-$route" in
    Darwin-arm64-macos|Darwin-x86_64-macos)
      py=python3.14
      args=(-E -s -B -u scripts/qualify_computer_ax_actions.py --isolated-macos-desktop
            --approve-local-buttons --approve-local-actions --output target/tested-mac-full) ;;
    MINGW*-x86_64-windows|MINGW*-x86_64-windows-second|MSYS*-x86_64-windows|MSYS*-x86_64-windows-second)
      py=python
      args=(-E -s -X utf8 -B -u scripts/qualify_computer_actions.py --isolated-windows-desktop
            --visual --output target/tested-win-full)
      if [[ "$route" == windows-second ]]; then args+=(--second-monitor); fi ;;
    Linux-x86_64-x11|Linux-x86_64-wayland|Linux-aarch64-x11|Linux-aarch64-wayland)
      py=python3.14
      args=(-I -B -u computer/qualification/linux/actions/desktop.py --isolated-linux-desktop
            "$route" --approve-local-images --approve-local-actions) ;;
    *) exit 2 ;;
  esac
  (
    rc=0
    "$py" "${args[@]}" 2>&1 || rc=$?
    printf 'Qualification exit=%d\n' "$rc"
    exit "$rc"
  ) | "$py" -I -B -u computer/qualification/visual_receipt.py "$route"
  test "$(git rev-parse --verify HEAD)" = "$SOURCE"
  state=$(git status --porcelain)
  test -z "$state"
  printf 'Checkout clean\n'
) 2>/dev/null
```

## 判读与交回

**通过**要求整个命令退出 0，结尾依次出现 `Complete` 和 `Checkout clean`。核对 `Complete` 中的源码、架构、选择值、实测倍率或 DPI、规定项数和 `guard=0`。一条 `Checked` 只表示该项已核对。不要根据已生成 TBND、程序关闭、部分计数或某行提示宣称整轮通过。

- **Mac** 先收齐 18 个按钮结果，要求在第 3 项之后、首次正向取图之前单独出现 `Checked AppKit metadata`。随后收齐 14 项扩展结果。前组共 16 份图像结果、两次按钮效果。扩展组检查语义与像素各激活一次、滚动从 5 到 7、八个完整键对、替换和插入。若仍在探针处中止，记 3/18、0/14 和已见的阻塞分类，不能归因于特定窗口。
- **Windows** 先 13 个语义结果，后 26 或 27 个视觉结果。`success` 检查 4 份图像结果，激活、滚轮、鼠标按下与松开、方向键按下与松开、插入各一次。丢弃滚动回执后只计一次滚动。语义程序可显示虚拟化的 96 DPI，视觉程序使用 [GetDpiForWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdpiforwindow)。按最后的实际值记录 150% 为 144、200% 为 192。双屏需额外通过 `other-monitor`。
- **Linux** 每个后端只按当次登录计 24 项，核对 34 份遮罩图像结果，含八组按键、滚动、完整替换与插入。另验未登记、失焦、不可见或受保护文字、错误投递与丢回执。图像结果数不能推断底层读取次数。此处没有锁屏、切换终端或登出操作。

检查器还会核对本机助手、包内助手、许可证、声明和构建记录。以下输出目录均相对私有临时目录中的 `talos-visual-210/src/`。

| 选择值 | 配对资料目录 |
| --- | --- |
| `macos` | `target/tested-mac-full` |
| `windows`、`windows-second` | `target/tested-win-full` |
| `x11` | `target/tested-linux-x11` |
| `wayland` | `target/tested-linux-wayland` |

目录中的 TBND 和以目标三元组命名的 JSON 是配对资料。JSON 中 `device=false` 和 `installed_host=false` 记录交互前的构建，保留原样。将配对资料保存在本机非同步私有位置，交接确认后只清理本轮临时目录。[固定 Test Kit](../.github/testkit-release.json) 验包归插件仓。不要在其他平台硬跑 Linux Kit。

只回传下列文字。若中断，保留已完成序号和最后一个固定分类。无分类填“未知”，不要为取日志重新跑。不要提供图片、原始输出、堆栈、路径、账户、会话号、窗口与进程标识。未经额外授权不传文件、不发帖。

```text
#210 / C8   日期和时区 =
结论 = 通过 / 前置阻塞 / 未通过 / 已中断，效果未知
源码 SHA =                              干净检出 =
系统版本、架构、选择值、实际倍率或 DPI、显示器数量 =
Python、Rust、平台 SDK 或 GTK 与编译器版本 =
隔离登录、已有权限、取图同意、动作同意、跨屏同意（适用时） =
各测试程序 SHA-256 =
sha256（整包） =                        helper_sha256 =
lock_sha256 =                           notices_sha256 =
通过项数与最后一项 =                    Mac 元数据预检 =
sample 完整顺序、四份图像、滚动、点击、右方向键、插入、关闭及各自结论 =
语义观察、激活、整值替换及各自结论 =
Wayland 如适用，原生单窗归属、定向交付及证据范围 =
邻窗效果、丢回执独立计数、有无重放 =
首个未完成项、固定分类、未知效果 =
X11 如遇拒绝，编号或未知、观察方、停止阶段、独立可证的读取/交图/目标/邻窗计数、是否重试或切换 =
驱动退出、测试进程清理、配对文件保留 =
未测范围 =
```

[源码验收规则](decisions/024-computer-source-acceptance.md)允许保留同源码的行为证据。仅因摘要、文档或 CI 批次变化不重复操作。实际摘要不同要另记工具链和差异，不能把本轮结果写到别的二进制名下。真实锁屏与登出、权限变化、用户接管以及 [Talos 已安装 TUI 和 SDK](https://github.com/wjhuang88/talos/pull/1652) 各有独立范围。本轮不接外部模型，不公开发布。
