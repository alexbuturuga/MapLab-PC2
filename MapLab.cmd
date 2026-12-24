@echo off
cd /d "%LOCALAPPDATA%\WarbandCoopLab\Client" || exit /b 1
if not exist "WSE\MapLab3D\ml3local.ini" call "%~dp0Configure.cmd" || exit /b 1
start "" mb_warband_wse2_x64.exe --module MapLab3D --no-intro
