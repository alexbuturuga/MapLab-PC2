@echo off
setlocal
cd /d "%~dp0"
if not exist ".git" (
  echo Pentru actualizare automata foloseste git clone conform README.
  pause
  exit /b 1
)
git pull --ff-only origin main || (pause & exit /b 1)
call Instaleaza.cmd
