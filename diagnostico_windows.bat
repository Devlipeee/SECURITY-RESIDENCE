@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" maintenance.py check
 echo Relatorio em instance\relatorio-diagnostico.txt
pause
exit /b
:missing
echo Execute setup_windows.bat primeiro.
pause
