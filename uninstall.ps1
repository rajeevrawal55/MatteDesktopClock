$ErrorActionPreference = 'Stop'

$appDir = Join-Path $env:LOCALAPPDATA 'Programs\Matte Desktop Clock'
$desktopShortcut = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Matte Desktop Clock.lnk'
$startMenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Matte Desktop Clock'

Get-Process -Name 'MatteClock' -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 400
Remove-Item -LiteralPath $desktopShortcut -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $startMenuDir -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $appDir -Recurse -Force -ErrorAction SilentlyContinue

Write-Host 'Matte Desktop Clock has been uninstalled.'
Write-Host 'Your saved settings file was preserved: %USERPROFILE%\.matte_clock_config.json'
