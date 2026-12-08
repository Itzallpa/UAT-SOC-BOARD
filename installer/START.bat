@echo off
setlocal EnableExtensions
title SOC Dashboard Server - keep this window open
if not defined PORT set "PORT=5000"
cd /d "%~dp0app"

rem already running (or the port is taken): do not start a second server
powershell -NoProfile -Command "if (Get-NetTCPConnection -State Listen -LocalPort $env:PORT -ErrorAction SilentlyContinue) { exit 9 } else { exit 0 }"
if errorlevel 9 (
  echo Port %PORT% is already in use - the dashboard is probably running already.
  if not "%SOC_SILENT%"=="1" start "" "http://localhost:%PORT%"
  if not "%SOC_SILENT%"=="1" pause
  exit /b 9
)

echo ====================================================
echo   SOC Dashboard - keep this window OPEN
echo.
echo   This computer  : http://localhost:%PORT%
powershell -NoProfile -Command "Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { $_.IPv4Address.IPAddress } | ForEach-Object { '  Other computers: http://' + $_ + ':' + $env:PORT }"
echo ====================================================
echo.
if not "%SOC_SILENT%"=="1" start "" /min powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 60; $i++) { try { $c=New-Object Net.Sockets.TcpClient('127.0.0.1',$env:PORT); $c.Close(); Start-Process ('http://localhost:'+$env:PORT); break } catch { Start-Sleep 1 } }"

:run
"%~dp0python\python.exe" app.py
echo.
echo [%date% %time%] The server stopped. Restarting in 5 seconds (close this window to quit)...
ping -n 6 127.0.0.1 >nul
goto :run
