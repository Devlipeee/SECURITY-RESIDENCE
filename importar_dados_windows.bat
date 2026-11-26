@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" maintenance.py import-old
pause
exit /b
:missing
echo Execute setup_windows.bat primeiro.
pause
