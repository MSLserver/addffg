@echo off
setlocal
where ISCC.exe >nul 2>nul
if errorlevel 1 (
  echo 未检测到 Inno Setup 6。请先安装 Inno Setup 6: https://jrsoftware.org/isinfo.php
  pause
  exit /b 1
)
ISCC.exe "%~dp0setup.iss"
if errorlevel 1 exit /b 1
echo 安装程序已生成于 dist\MultiCoin-Web-Miner-Setup.exe
pause
