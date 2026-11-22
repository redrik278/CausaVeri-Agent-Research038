@echo off
setlocal EnableExtensions
title CausaVeri Reviewer Demo - Repair Windows UTF-8 Startup
echo.
echo CAUSAVERI REVIEWER DEMO - ONE-TIME WINDOWS UTF-8 REPAIR
echo ------------------------------------------------------
echo Fixing cp1252 decoding in Python tests without changing research files.
echo This will also launch your existing Cockpit and Qwen after the fix.
echo.
set "PATCHER=%~dp0Apply-CausaVeri-Reviewer-UTF8.ps1"
if not exist "%PATCHER%" (
    echo [REVIEWER/ERROR] Please extract the whole ZIP before double-clicking.
    pause
    exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%PATCHER%" -ProjectDir "G:\CausaVeri-Agent"
if errorlevel 1 (
    echo.
    echo [REVIEWER/ERROR] Repair or startup failed. Read the message above.
    pause
    exit /b 1
)
echo.
echo [REVIEWER/SUCCESS] Your existing START desktop icon is now repaired.
echo You can close this window and use that icon normally from now on.
pause
exit /b 0
