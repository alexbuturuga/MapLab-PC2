@echo off
cd /d "%LOCALAPPDATA%\WarbandCoopLab\Client" || exit /b 1
start "" mb_warband_wse2_x64.exe --module MapLabSim --no-intro
