param(
    [Parameter(Mandatory = $true)]
    [string]$SourceExe
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $SourceExe -PathType Leaf)) {
    throw "Built EXE was not found: $SourceExe"
}

$installDir = Join-Path $env:LOCALAPPDATA 'Programs\Matte Desktop Clock'
$installedExe = Join-Path $installDir 'MatteClock.exe'
New-Item -ItemType Directory -Path $installDir -Force | Out-Null
Copy-Item -LiteralPath $SourceExe -Destination $installedExe -Force

$desktopPath = [Environment]::GetFolderPath('Desktop')
$startMenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Matte Desktop Clock'
New-Item -ItemType Directory -Path $startMenuDir -Force | Out-Null

$wsh = New-Object -ComObject WScript.Shell
$shortcutTargets = @(
    (Join-Path $desktopPath 'Matte Desktop Clock.lnk'),
    (Join-Path $startMenuDir 'Matte Desktop Clock.lnk')
)

foreach ($shortcutPath in $shortcutTargets) {
    $shortcut = $wsh.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $installedExe
    $shortcut.WorkingDirectory = $installDir
    $shortcut.Description = 'Matte Desktop Clock and Calendar'
    $shortcut.IconLocation = "$installedExe,0"
    $shortcut.Save()
}

Write-Host "Installed to: $installedExe"
Write-Host 'Desktop and Start Menu shortcuts created.'
Start-Process -FilePath $installedExe
