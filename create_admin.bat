@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Execute setup_windows.bat primeiro.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m flask --app app:create_app create-admin
pause
