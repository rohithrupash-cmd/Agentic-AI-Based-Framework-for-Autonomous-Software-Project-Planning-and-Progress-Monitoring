@echo off
cd /d "%~dp0"
set "PY_EXE=C:\Users\rohit\AppData\Local\Python\pythoncore-3.12-64\python.exe"
if not exist "%PY_EXE%" (
    set "PY_EXE=python"
)
echo Starting Agentic AI Project Planning and Progress Monitoring Web App...
echo Open http://127.0.0.1:8060 in your browser.
"%PY_EXE%" -u -m backend.server
pause
