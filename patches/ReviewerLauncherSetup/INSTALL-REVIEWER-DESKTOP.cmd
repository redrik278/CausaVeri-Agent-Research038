@echo off
setlocal EnableExtensions
title Install CausaVeri Reviewer Desktop Shortcuts
echo.
echo CAUSAVERI REVIEWER DEMO - ONE-TIME DESKTOP SETUP
echo ------------------------------------------------
echo This creates START and STOP icons on your Windows Desktop.
echo Existing Cockpit 048, model files and Research 038 are not modified.
echo.
set "SCRIPT=%~dp0Install-Reviewer-Shortcut.ps1"
if not exist "%SCRIPT%" (
    echo [REVIEWER/ERROR] Extract the ENTIRE ZIP before running this file.
    pause
    exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -ProjectDir "G:\CausaVeri-Agent"
if errorlevel 1 (
    echo.
    echo [REVIEWER/ERROR] Desktop setup failed. Check messages above.
    pause
    exit /b 1
)
echo.
echo SUCCESS. Find 'CausaVeri - START Reviewer Demo' on your Desktop.
echo Double-click it to start everything and open the browser.
echo.
pause
exit /b 0
