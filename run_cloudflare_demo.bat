@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
 echo Execute setup_windows.bat primeiro.
 pause
 exit /b 1
)

set "CLOUDFLARED=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
if not exist "%CLOUDFLARED%" set "CLOUDFLARED=%ProgramFiles%\cloudflared\cloudflared.exe"
if not exist "%CLOUDFLARED%" (
 where cloudflared.exe >nul 2>&1
 if not errorlevel 1 set "CLOUDFLARED=cloudflared.exe"
)
if not exist "%CLOUDFLARED%" if not "%CLOUDFLARED%"=="cloudflared.exe" (
 echo cloudflared.exe nao encontrado. Instale o Cloudflare Tunnel ou ajuste o caminho neste arquivo.
 pause
 exit /b 1
)

powershell -NoProfile -Command "try { $r=Invoke-RestMethod -Uri 'http://127.0.0.1:5000/health' -TimeoutSec 2; if ($r.application -eq 'security-residence-v2') { exit 0 } } catch {}; exit 1" >nul 2>&1
if errorlevel 1 (
 echo Iniciando o Security Residence v2...
 start "Security Residence v2" /D "%~dp0" "%~dp0.venv\Scripts\python.exe" app.py
)

set "READY="
for /L %%I in (1,1,20) do (
 powershell -NoProfile -Command "try { $r=Invoke-RestMethod -Uri 'http://127.0.0.1:5000/health' -TimeoutSec 2; if ($r.application -eq 'security-residence-v2') { exit 0 } } catch {}; exit 1" >nul 2>&1
 if not errorlevel 1 set "READY=1"
 if defined READY goto server_ready
 timeout /t 1 /nobreak >nul
)

echo O servidor v2 nao respondeu em http://127.0.0.1:5000/health.
echo Confira a janela do servidor e se a porta 5000 esta livre.
pause
exit /b 1

:server_ready
echo.
echo IMPORTANTE: use somente dados ficticios. Este link publica temporariamente o sistema na internet.
echo O endereco trycloudflare.com sera novo a cada execucao; o endereco antigo pode ter expirado.
echo Pressione Ctrl+C para encerrar o tunel.
echo.
"%CLOUDFLARED%" tunnel --protocol http2 --url http://127.0.0.1:5000
pause
