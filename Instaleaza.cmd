@echo off
setlocal
cd /d "%~dp0"
set "GAME=%ProgramFiles(x86)%\Steam\steamapps\common\MountBlade Warband"
if not "%~1"=="" set "GAME=%~1"
if not exist "%GAME%\Modules\Native\module.ini" set /p "GAME=Calea Warband fara ghilimele: "
if not exist "%GAME%\Modules\Native\module.ini" goto fail
set "CACHE=%LOCALAPPDATA%\WarbandCoopLab\Downloads"
if not exist "%CACHE%" mkdir "%CACHE%"
call :fetch py https://www.nuget.org/api/v2/package/python2/2.7.18 C8DF5BD4C103F37A946E94F942A5625CDD84665EE160BBCC57AF93857C892E22 || goto fail
call :fetch src https://codeload.github.com/Ruslan-700/Native-Coop/zip/54c3601f28d1272bc1442e6154dcc2b4986a1e1c 20B6F60A6AB24A4620E351191E2AD23BE9EB902EF617180B624E4461A87DCD62 || goto fail
call :fetch wse https://github.com/Ruslan-700/WSE2-Releases/releases/download/v1.1.5.8/WSE2.zip 3AA3290F92D128B267DB3385679AE004FE66C2264E355925F98A384585DB2E1D || goto fail
set "BUILD=%CACHE%\build-%RANDOM%-%RANDOM%"
mkdir "%BUILD%" || goto fail
tar -xf "%CACHE%\py.zip" -C "%BUILD%" || goto fail
"%BUILD%\tools\python.exe" -E -s build.py "%GAME%" "%BUILD%" || goto fail
echo Instalare terminata. Porneste Steam si MapLab.cmd.
pause
exit /b 0
:fetch
if not exist "%CACHE%\%1.zip" (
  curl.exe -fL --retry 2 "%2" -o "%CACHE%\%1.tmp" || exit /b 1
  move /y "%CACHE%\%1.tmp" "%CACHE%\%1.zip" >nul || exit /b 1
)
certutil -hashfile "%CACHE%\%1.zip" SHA256 | findstr /i "%3" >nul
exit /b %errorlevel%
:fail
echo Instalare nereusita. Verifica mesajele de mai sus si arhivele din Downloads.
pause
exit /b 1
