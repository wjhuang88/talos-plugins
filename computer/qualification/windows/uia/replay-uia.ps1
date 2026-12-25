[CmdletBinding(DefaultParameterSetName='Probe')]
param(
    [Parameter(Mandatory=$true, ParameterSetName='Probe')][string]$Probe,
    [Parameter(Mandatory=$true, ParameterSetName='Helper')][string]$Helper,
    [Parameter(Mandatory=$true, ParameterSetName='Helper')][string]$Python
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$helperMode = $PSCmdlet.ParameterSetName -eq 'Helper'
if ($helperMode) {
    $helperPath = (Resolve-Path -LiteralPath $Helper).Path
    $driverPath = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../semantic/replay.py')).Path
    $pythonPath = (Get-Command $Python -CommandType Application -ErrorAction Stop).Source
} else {
    $probePath = (Resolve-Path -LiteralPath $Probe).Path
}
$nonce = [Guid]::NewGuid().ToString('N')
$forms = @()
$boxes = @()
$child = $null
try {
    foreach ($role in @('target', 'cover')) {
        $form = New-Object Windows.Forms.Form
        $form.FormBorderStyle = [Windows.Forms.FormBorderStyle]::None
        $forms += $form
        $form.Text = "Talos-I360-$nonce-$role"
        $box = New-Object Windows.Forms.TextBox
        $boxes += $box
        $box.Text = if ($role -eq 'target') { 'initial' } else { 'cover-sentinel' }
        # Modern WinForms can notify twice for a single value change.
        $box.Tag = @{ Events = 0; Changes = 0; Previous = $box.Text }
        $box.add_TextChanged({
            param($sender, $eventArgs)
            $state = $sender.Tag
            $state.Events++
            if (!$sender.Text.Equals($state.Previous, [StringComparison]::Ordinal)) {
                $state.Changes++
                $state.Previous = $sender.Text
            }
        })
        $form.Controls.Add($box)
        $form.Show()
    }
    $forms[1].Activate()
    [Windows.Forms.Application]::DoEvents()
    $indices = if ($helperMode) { 0 } else { @(1, 0) }
    foreach ($index in $indices) {
        if ($helperMode) {
            $arguments = @(('"{0}"' -f $driverPath), ('"{0}"' -f $helperPath), "$PID", $nonce, $forms[0].Handle.ToInt64())
            $child = Start-Process -FilePath $pythonPath -ArgumentList $arguments -NoNewWindow -PassThru
        } else {
            $child = Start-Process -FilePath $probePath -ArgumentList @("$PID", $nonce,
            $forms[0].Handle.ToInt64(), $boxes[$index].Handle.ToInt64()) -NoNewWindow -PassThru
        }
        # Windows PowerShell 5.1 can lose ExitCode if HasExited first opens a
        # temporary handle. Keep the process handle until Dispose below.
        $null = $child.Handle
        $timer = [Diagnostics.Stopwatch]::StartNew()
        while (!$child.HasExited) {
            [Windows.Forms.Application]::DoEvents()
            if ($timer.Elapsed.TotalSeconds -gt 30) { throw 'UIA fixture timed out' }
            Start-Sleep -Milliseconds 10
        }
        [Windows.Forms.Application]::DoEvents()
        $exitCode = $child.ExitCode
        $child.Dispose()
        $child = $null
        if ($index -eq 1) {
            if ($exitCode -ne 77 -or $boxes[0].Text -cne 'initial' -or $boxes[1].Text -cne 'cover-sentinel' -or
                $boxes[0].Tag.Events -ne 0 -or $boxes[1].Tag.Events -ne 0) { throw 'Wrong-parent refusal failed' }
        }
    }
    $expected = -join ([char[]]@(0x76EE, 0x6807, 0x2713))
    $state = $boxes[0].Tag
    if ($exitCode -ne 0 -or $state.Changes -ne 1 -or !$state.Previous.Equals($expected, [StringComparison]::Ordinal) -or
        !$boxes[0].Text.Equals($expected, [StringComparison]::Ordinal) -or
        $boxes[1].Text -cne 'cover-sentinel' -or $boxes[1].Tag.Events -ne 0) { throw 'UIA readback failed' }
    Write-Output "READBACK changes=$($state.Changes) notifications=$($state.Events) cover=0"
    Write-Output 'Target received Unicode via UIA; cover reported zero text changes.'
} finally {
    if ($null -ne $child) {
        if (!$child.HasExited) {
            if ($helperMode) { & taskkill.exe /PID $child.Id /T /F | Out-Null }
            else { $child.Kill() }
            $child.WaitForExit()
        }
        $child.Dispose()
    }
    foreach ($form in $forms) { $form.Dispose() }
}
