@echo off
rem Remove FragForge (asks before deleting your projects).
rem FragForge'ni olib tashlaydi (loyihalaringizni o'chirishdan oldin so'raydi).
cd /d "%TEMP%"
rem "(goto)" ends this batch file first, so cmd does not look for it after it was deleted.
(goto) 2>nul & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1" %*
