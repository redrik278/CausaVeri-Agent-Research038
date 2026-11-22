@echo off
setlocal EnableExtensions
title CausaVeri Reviewer Demo - Starting
set "ROOT=G:\CausaVeri-Agent"
set "RUNNER=%~dp0Start-Reviewer.ps1"
if not exist "%RUNNER%" (
    echo [REVIEWER/ERROR] Start-Reviewer.ps1 is missing beside this shortcut.
    pause
    exit /b 1
)
echo.
echo CAUSAVERI REVIEWER DEMO
echo Starting the cockpit and local Qwen3-VL automatically...
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%RUNNER%" -ProjectDir "%ROOT%"
if errorlevel 1 (
    echo.
    echo [REVIEWER/ERROR] Could not start. The messages above explain the issue.
    echo Check G:\CausaVeri-Agent\applications\MissionCockpit048\logs\ for diagnostics.
    pause
    exit /b 1
)
exit /b 0
