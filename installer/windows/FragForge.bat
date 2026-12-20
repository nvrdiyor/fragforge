@echo off
rem FragForge launcher (based on SharkyClips, MIT). Older shortcuts run this; new ones start pythonw directly.
rem Starts FragForge without a console window: a tray icon opens or quits it.
title FragForge
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
if not exist ".venv\Scripts\python.exe" (
  echo FragForge hali ornatilmagan. Avval install.bat faylini ishga tushiring.
  echo FragForge is not installed yet. Run install.bat first.
  pause
  exit /b 1
)
if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" backend\cli.py launch --tray
  exit /b 0
)
".venv\Scripts\python.exe" backend\cli.py launch
if errorlevel 1 pause
