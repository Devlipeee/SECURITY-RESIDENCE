@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto dependencies
py -3.12 -m venv .venv
if errorlevel 1 goto python_error
if not exist ".venv\Scripts\python.exe" goto python_error
:dependencies
".venv\Scripts\python.exe" -m ensurepip --upgrade
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
".venv\Scripts\python.exe" maintenance.py check
if errorlevel 1 goto error
 echo.
 echo Instalacao e diagnostico concluidos.
 echo JA USAVA A V1? Execute importar_dados_windows.bat ANTES de abrir a v2.
 echo INSTALACAO NOVA? Execute create_admin.bat uma vez.
 echo Depois execute run_windows.bat e abra http://127.0.0.1:5000
 pause
 exit /b 0
:python_error
 echo Instale Python 3.12 de 64 bits. Se seu launcher permitir: py install 3.12
 pause
 exit /b 1
:error
 echo Nao foi possivel concluir. Preserve a mensagem e consulte LEIA_PRIMEIRO.html.
 pause
 exit /b 1
