@echo off
setlocal
echo Configurare locala pentru serverul de lupta. Datele raman in WSE\MapLab3D.
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $ip=[ipaddress](Read-Host 'IPv4 PC gazda'); if($ip.AddressFamily -ne 'InterNetwork'){throw 'IPv4 required'}; $pin=Read-Host 'Parola comuna pentru campanie si lupta' -AsSecureString; $value=[Net.NetworkCredential]::new('', $pin).Password; if($value -notmatch '^[A-Za-z0-9]{4,24}$'){throw 'Use 4-24 letters or digits'}; $dir=Join-Path $env:LOCALAPPDATA 'WarbandCoopLab\Client\WSE\MapLab3D'; New-Item -ItemType Directory -Force $dir | Out-Null; Set-Content -LiteralPath (Join-Path $dir 'ml3local.ini') -Encoding ASCII -Value @(('address='+$ip.IPAddressToString+':7241'), ('campaign='+$ip.IPAddressToString+':7242'), ('password='+$value))"
if errorlevel 1 exit /b 1
exit /b 0
