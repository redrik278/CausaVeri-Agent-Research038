@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Run-CausaVeri-MissionCockpit046.ps1" -ProjectDir "G:\CausaVeri-Agent"
if errorlevel 1 pause
