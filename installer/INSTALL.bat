@echo off
setlocal EnableExtensions
title SOC Dashboard - Install
rem Installs (or updates) SOC Dashboard for the current Windows user. Python is bundled.
rem   SOC_INSTALL_DIR = other target folder      SOC_SILENT = 1 : no questions, no shortcut
set "SRC=%~dp0payload"
if not defined SOC_INSTALL_DIR set "SOC_INSTALL_DIR=%USERPROFILE%\SOC-Dashboard"
set "DEST=%SOC_INSTALL_DIR%"

echo ====================================================
echo   SOC Dashboard - Install / Update
echo   Folder: "%DEST%"
echo ====================================================
echo.

if not exist "%SRC%\python\python.exe" (
  echo [ERROR] Files are missing. Right-click the ZIP, choose "Extract All",
  echo         then run INSTALL.bat from the extracted folder.
  goto :fail
)

rem files of a running server are locked: it has to be closed first
set "SOC_PY=%DEST%\python\python.exe"
powershell -NoProfile -Command "if (Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $env:SOC_PY }) { exit 9 } else { exit 0 }"
if errorlevel 9 (
  echo [ERROR] SOC Dashboard is running. Close its black window, then run INSTALL.bat again.
  goto :fail
)

echo [1/4] Copying Python...
robocopy "%SRC%\python" "%DEST%\python" /MIR /R:2 /W:2 /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail

echo [2/4] Copying the dashboard...
robocopy "%SRC%\app" "%DEST%\app" /E /XD "%SRC%\app\data" /R:2 /W:2 /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
rem data: only files that do not exist yet - an update never overwrites saved data
robocopy "%SRC%\app\data" "%DEST%\app\data" /E /XC /XN /XO /R:2 /W:2 /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfail
copy /y "%SRC%\START.bat" "%DEST%\START.bat" >nul
if errorlevel 1 goto :copyfail

echo [3/4] Checking that it can run...
"%DEST%\python\python.exe" -c "import flask, pandas, requests, openpyxl, websocket, lh_raw_table"
if errorlevel 1 (
  echo [ERROR] The bundled Python could not start. Send a screenshot of this window.
  goto :fail
)

if "%SOC_SILENT%"=="1" goto :done

echo [4/4] Desktop shortcut...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\SOC Dashboard.lnk'); $s.TargetPath=$env:DEST+'\START.bat'; $s.WorkingDirectory=$env:DEST; $s.IconLocation=$env:DEST+'\app\favicon.ico'; $s.Save()"
if errorlevel 1 echo       Shortcut not created. Start it with "%DEST%\START.bat"

if not exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" if not exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" if not exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
  echo   [!] Google Chrome was not found. Install it: "Login SPX" needs Chrome.
)

:done
echo.
echo ====================================================
echo   DONE. Double-click "SOC Dashboard" on the Desktop.
echo   First start: if Windows Firewall asks, click Allow
echo   so that other computers can open the dashboard.
echo ====================================================
if not "%SOC_SILENT%"=="1" pause
exit /b 0

:copyfail
echo [ERROR] Could not copy the files to "%DEST%".
:fail
echo.
if not "%SOC_SILENT%"=="1" pause
exit /b 1
