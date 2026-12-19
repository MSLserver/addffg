$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$user"
}
function Find-CommandPath([string]$Name) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    return $null
}

Write-Host '=== MultiCoin Web Miner 自动安装程序 ===' -ForegroundColor Cyan
$RepoRoot = $PSScriptRoot
if (-not $RepoRoot -or -not (Test-Path (Join-Path $RepoRoot 'requirements.txt'))) {
    $InstallRoot = Join-Path $env:LOCALAPPDATA 'Programs\addffg'
    $TempRoot = Join-Path $env:TEMP ('addffg-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $TempRoot | Out-Null
    Write-Host '[1/5] 正在下载项目源码...'
    Invoke-WebRequest -Uri 'https://github.com/MSLserver/addffg/archive/refs/heads/main.zip' -OutFile (Join-Path $TempRoot 'source.zip')
    Expand-Archive -LiteralPath (Join-Path $TempRoot 'source.zip') -DestinationPath $TempRoot -Force
    $Extracted = Join-Path $TempRoot 'addffg-main'
    if (-not (Test-Path (Join-Path $Extracted 'requirements.txt'))) { throw '下载的源码包结构不正确，请检查 GitHub 仓库。' }
    if (Test-Path $InstallRoot) {
        Get-ChildItem -LiteralPath $InstallRoot -Force | Remove-Item -Recurse -Force
    } else {
        New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
    }
    Copy-Item -Path (Join-Path $Extracted '*') -Destination $InstallRoot -Recurse -Force
    $RepoRoot = $InstallRoot
    Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
} else {
    Write-Host '[1/5] 检测到本地项目目录。'
}

Refresh-Path
$Winget = Find-CommandPath 'winget.exe'
if (-not $Winget) {
    Write-Host '未检测到 winget（Windows App Installer），正在打开 Microsoft Store...' -ForegroundColor Yellow
    Start-Process 'ms-windows-store://pdp/?ProductId=9NBLGGH4NNS1'
    throw '请安装或更新“应用安装程序（App Installer）”，然后重新运行安装命令。'
}

Refresh-Path
if (-not (Find-CommandPath 'git.exe')) {
    Write-Host '[2/5] 正在安装 Git for Windows...'
    & $Winget install --id Git.Git --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw 'Git 安装失败，请检查网络后重试。' }
} else { Write-Host '[2/5] Git 已安装。' }

function Test-Python312([string]$Launcher) {
    if (-not $Launcher) { return $false }
    # Windows PowerShell 5.1 may treat py.exe stderr text as a terminating
    # NativeCommandError when ErrorActionPreference is Stop. Suppress stderr
    # and temporarily relax the preference only for this version probe.
    $PreviousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $null = & $Launcher -3.12 --version 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $PreviousPreference
    }
}

Refresh-Path
$PyLauncher = Find-CommandPath 'py.exe'
$PythonOk = Test-Python312 $PyLauncher
if (-not $PythonOk) {
    Write-Host '[3/5] 未检测到 Python 3.12，正在通过 winget 安装...'
    & $Winget install --id Python.Python.3.12 --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 安装失败。请检查 winget 输出，或重启终端后重试。' }
}
Refresh-Path
$PyLauncher = Find-CommandPath 'py.exe'
if (-not $PyLauncher) {
    $PossibleLaunchers = @(
        (Join-Path $env:WINDIR 'py.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Launcher\py.exe')
    )
    foreach ($Candidate in $PossibleLaunchers) {
        if (Test-Path $Candidate) { $PyLauncher = $Candidate; break }
    }
}
if (-not $PyLauncher) { throw 'Python 启动器不可用。请关闭终端重新打开，再运行安装命令。' }
if (-not (Test-Python312 $PyLauncher)) {
    throw 'Python 3.12 安装后仍不可用。请重启 PowerShell，再重新运行安装命令。'
}
Write-Host '[3/5] Python 3.12 已就绪。'

Write-Host '[4/5] 正在创建虚拟环境并安装依赖...'
$VenvPython = Join-Path $RepoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $VenvPython)) {
    & $PyLauncher -3.12 -m venv (Join-Path $RepoRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw '创建 Python 虚拟环境失败。' }
}
& $VenvPython -m pip install --disable-pip-version-check --upgrade pip
if ($LASTEXITCODE -ne 0) { throw '升级 pip 失败。' }
& $VenvPython -m pip install --disable-pip-version-check -r (Join-Path $RepoRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw '安装项目依赖失败。' }

Write-Host '[5/5] 正在创建桌面快捷方式并启动...'
$StartBat = Join-Path $RepoRoot 'start.bat'
if (-not (Test-Path $StartBat)) { throw '找不到 start.bat，项目文件可能不完整。' }
try {
    $Desktop = [Environment]::GetFolderPath('Desktop')
    $Wsh = New-Object -ComObject WScript.Shell
    $Shortcut = $Wsh.CreateShortcut((Join-Path $Desktop 'MultiCoin Web Miner.lnk'))
    $Shortcut.TargetPath = $StartBat
    $Shortcut.WorkingDirectory = $RepoRoot
    $Shortcut.Save()
} catch { Write-Warning '桌面快捷方式创建失败，但不影响启动。' }
Start-Process -FilePath $StartBat -WorkingDirectory $RepoRoot
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:8080'
Write-Host ''
Write-Host '安装流程已完成。面板地址：http://127.0.0.1:8080' -ForegroundColor Green
Write-Host '注意：项目不包含矿工程序，请自行从官方渠道获取矿工软件。'
