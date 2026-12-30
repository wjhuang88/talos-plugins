# Talos Computer 0.2.0 for Windows x64

## Scope of approval

The maintainer authorized a Windows x64 developer preview and a discovery
index update under [#210 and claim #211](../tasks/computer-actions.md).
[Download the 0.2.0 preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.2.0-windows)
and [verify its three files](#download-and-verify). The
[original 0.1.0 preview](computer-0.1.0-windows.md) remains available.
Other platforms keep their current versions. GitHub's immutable release
proof covers the tag and three files. There is no independent Talos or
Authenticode signature.

This preview can invoke a named button without capturing an image.
With separate approvals it can observe a window, scroll, click,
press a single key or insert text. The action path requires
[Talos I436](https://github.com/wjhuang88/talos/commit/f70cf124e18247aae369eec963c55bba7fe02444)
on Windows x64 MSVC. Talos v0.12.0-preview.5 can inspect this package
but cannot select it for actions. The host defaults to Computer off.
There is no automatic download, upgrade or fallback.

## Source and device evidence

The producer is [#215](https://github.com/wjhuang88/talos-plugins/pull/215)
at [`bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf`](https://github.com/wjhuang88/talos-plugins/commit/bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf).
Its Git tree matches reviewed head `9e4a8adab1d077f1a51ff058c7158f6d2714cc4c`.
[The PR](https://github.com/wjhuang88/talos-plugins/actions/runs/52542102515),
[Computer on main](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405)
and [Language on main](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306760)
passed 22, 11 and nine selected jobs respectively.

| Evidence | Scope |
|---|---|
| [MSVC build](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405/job/162573358648) | Rust 1.99.0, locked, `windows-actions`, `/Brepro`. A rebuild in an empty target directory matched the first helper and TBND. Both passive entry points passed. |
| [Private driver](../tasks/computer-actions.md#windows-x64-isolated-result-at-96-dpi) | The [96 DPI run](https://github.com/wjhuang88/talos-plugins/actions/runs/52545358866/job/162573563307) reproduced the digests below from source. All 13 semantic and 23 visual cases passed. No input reached the guard or unrelated controls. |
| [Installed TUI and SDK](../tasks/computer-actions.md#installed-windows-clients) | [Talos #1583](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8213741587) verified 35 cases including 0.1.0 controls. The visual application ran at 144 DPI and the edit application at 96 DPI. The clients used different local binaries built from the same source. |

The producer and the installed clients used the same locked source,
feature and packaging procedure. Both builds reproduced locally. The
cause of the differing package and executable hashes remains unknown.
[Decision 024](../decisions/024-computer-source-acceptance.md) accepts
the source behavior. The installed clients did not test these exact
distribution bytes. Evidence is limited to synthetic applications and
a loopback test model. The tests did not cover 200% scaling, multiple
displays, physical takeover, session transitions or external models.

## Qualified package

The Windows job's artifact `18156090253` was a 339,038-byte ZIP with
SHA-256 `f65dab761312097ebca80cbdef382a4cc5fe38e42cea52995f9774d89e6f0712`.
It contained the TBND and the build receipt reproduced in
`provenance.json`. The TBND contains one Rust helper, the project
license and [Windows notices](../../package/COMPUTER-WINDOWS-NOTICES.txt).
It excludes the C# test applications and all captures. The component
is part of the TBND. Only the other three files are release assets.

| File | Bytes | SHA-256 |
|---|---:|---|
| talos-computer-0.2.0-x86_64-pc-windows-msvc.tbnd | 337,706 | `804773f544883f2356ebb6a6a0f479887b6177900c1f9265a8e83b07e35eff63` |
| Embedded helper.exe | 833,024 | `1396520cb4a4f5ae6ee667421e089ca0a29f82f0134f52438a885cacead0b384` |
| SHA256SUMS | 115 | `b88a00a63a8c6953dec6cbadcb36cf1b4e0755f932897c485a6aeaebcbb71af9` |
| provenance.json | 9,253 | `2d34654e75bce875fbb0a9645d49b1ec121a519ac417a7a0f360285f838e233a` |

On Linux x86_64 we inspected this TBND and the original Windows 0.1.0
offline with the CLI and Test Kit from [preview.2](../../.github/computer-hosts.json),
[preview.5](../tasks/computer-extraction.md#talos-v0120-preview5-on-2026-12-25)
and a locked I436 build. Each reader accepted both packages and four
explicit selections in order, 0.1.0, 0.2.0, 0.1.0 and 0.2.0. We removed
the file after each check. Each reader refused every missing path, four
other targets and seven malformed variants per package. Together they
recorded 36 successful inspections, 36 missing files and 132 invalid
selections. No downloaded helper ran.

## Public verification

[PR #217](https://github.com/wjhuang88/talos-plugins/pull/217) added a
[single-use publisher](https://github.com/wjhuang88/talos-plugins/blob/537a71fa416f09cd7e65a9ffad84dab01db6abc2/.github/workflows/publish-computer-windows.yml)
after independent technical, security and API review. Its
[22 PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52714116144)
and [nine main checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52717477486)
passed. The [Windows PR job](https://github.com/wjhuang88/talos-plugins/actions/runs/52714116144/job/163143414674)
also reproduced the qualified TBND. The producer stayed at `bda5389b`.

A tag query failed after draft creation and before any upload. We
confirmed the empty draft and unused tag, uploaded each file once
and read all three back by ID. We checked the immutable release setting
and protected main before dispatch. The [publisher](https://github.com/wjhuang88/talos-plugins/actions/runs/52720058295/job/163163306215)
ran once, checked the reviewed draft, both asset inventories, native
archive, receipt and source runs, then published immutable prerelease
`503642017` at 2026-12-30 09:20:48 UTC. The direct tag
`bundle-talos-computer-v0.2.0-windows` resolves to the producer.
The repository's latest regular release did not change. This update
retires the temporary workflow.

Anonymous downloads of the [TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.2.0-windows/talos-computer-0.2.0-x86_64-pc-windows-msvc.tbnd),
[SHA256SUMS](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.2.0-windows/SHA256SUMS) and
[provenance](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.2.0-windows/provenance.json) matched
the staged files byte for byte. Their GitHub asset IDs in that order
are `970475515`, `970476030` and `970476581`. GitHub CLI verified the
release and each file. The [discovery receipt](previews-2026-12-30-windows.json)
records the SHA-256 of the verified release statement payload,
`22f9096169b60408ec91a495b0a82efe84ea36e0f526b99b83145b81f6e0a715`. We repeated
the six-reader checks above on the public files and verified the original
0.1.0 tag, proof and three attachments again.

During readback, a workflow history query failed and a local check
expected the draft's creation time. The public `created_at` matched the
producer commit time. We checked the unchanged release and asset IDs,
used `published_at` for the publication time and confirmed it fell within
the sole successful job. Only read operations were repeated.

## Download and verify

Use a recent GitHub CLI, Talos with native bundle inspection and a new
private directory on a fixed local drive. Run the following in PowerShell.

```powershell
$ErrorActionPreference = 'Stop'
$repo = 'wjhuang88/talos-plugins'
$tag = 'bundle-talos-computer-v0.2.0-windows'
$target = 'x86_64-pc-windows-msvc'
$file = "talos-computer-0.2.0-$target.tbnd"
$sha = '804773f544883f2356ebb6a6a0f479887b6177900c1f9265a8e83b07e35eff63'
gh release download $tag -R $repo -p $file -p SHA256SUMS -p provenance.json
if ($LASTEXITCODE) { throw 'Download failed' }
gh release verify $tag -R $repo
if ($LASTEXITCODE) { throw 'Release verification failed' }
foreach ($asset in @($file,'SHA256SUMS','provenance.json')) {
    gh release verify-asset $tag $asset -R $repo
    if ($LASTEXITCODE) { throw "Unverified file $asset" }
    $bytes = (Get-Item -LiteralPath $asset).Length
    $hash = (Get-FileHash -LiteralPath $asset -Algorithm SHA256).Hash
    Write-Output "$asset $bytes $hash"
}
if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ine $sha) {
    throw 'Package digest mismatch'
}
$download = (Resolve-Path -LiteralPath $file).Path
talos bundle inspect-native --target $target $download
if ($LASTEXITCODE) { throw 'Inspection failed' }
```

Compare each size and SHA-256 with the [file table](#qualified-package).
The inspection must report `static-only publisher=unverified`,
`talos-computer 0.2.0`, the exact Windows target and a single
`computer 1.0.0 ABI 1` helper matching the table. Stop on any discrepancy.
GitHub authenticates the tag and assets. The host requires its own
decision before using any local executable.

## Isolated execution and rollback

Use the distributed file only for static inspection. For the
[TUI](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/reference/COMPUTER.md#window-actions-on-windows)
or [Rust SDK](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/reference/RUNTIME-SDK-CONTRACT.md#window-actions-for-a-task),
I436 requires a [trusted local build](https://github.com/wjhuang88/talos-plugins/blob/bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf/computer/actions/README.md#build-and-check-without-accessing-a-desktop).
Independently verify its source, build and whole-file SHA-256. In
`talos --tui` enter `/computer actions SHA256 PATH` with your own local
build's lowercase digest and unquoted absolute path. Use only a disposable
desktop with synthetic data, an independent approval channel and one
eligible foreground window. Review each effect. Decide separately on
capture and image disclosure. Treat labels and pixels as untrusted.

To withdraw, stop the task and confirm helper exit. Keep uncertain
effects blocked until [independent inspection and recovery](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/reference/COMPUTER.md#recover-after-interruption).
Never replay an uncertain action. Use `/computer disable` before
selecting the [verified 0.1.0 package](computer-0.1.0-windows.md#download-and-verify)
with its own digest through the compatible legacy setup.
