@echo off
setlocal EnableExtensions
title CausaVeri Reviewer Demo - Stopping
set "ROOT=G:\CausaVeri-Agent"
set "STOPPER=%ROOT%\patches\MissionCockpit048\Stop-CausaVeri-MissionCockpit048.ps1"
if not exist "%STOPPER%" (
    echo [REVIEWER/ERROR] Existing Cockpit 048 stop script was not found.
    pause
    exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%STOPPER%" -ProjectDir "%ROOT%"
if errorlevel 1 (
    echo [REVIEWER/ERROR] Stop failed. See messages above.
    pause
    exit /b 1
)
echo.
echo Stop requested. You may close this window.
timeout /t 2 /nobreak >nul
exit /b 0
