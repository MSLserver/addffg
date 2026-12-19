$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv = Join-Path $Root '.venv'
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw '未检测到 Python 3。请先安装 Python 3.11+ 并勾选 Add Python to PATH。' }
if (-not (Test-Path (Join-Path $Venv 'Scripts/python.exe'))) { py -3 -m venv $Venv }
& (Join-Path $Venv 'Scripts/python.exe') -m pip install --upgrade pip
& (Join-Path $Venv 'Scripts/python.exe') -m pip install -r (Join-Path $Root 'requirements.txt')
$Wsh = New-Object -ComObject WScript.Shell
$Shortcut = $Wsh.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'MultiCoin Web Miner.lnk'))
$Shortcut.TargetPath = Join-Path $Root 'start.bat'
$Shortcut.WorkingDirectory = $Root
$Shortcut.Save()
Write-Host '安装完成。桌面已创建 MultiCoin Web Miner 快捷方式。'
