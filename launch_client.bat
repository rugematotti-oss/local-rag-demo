@echo off
setlocal
cd /d "%~dp0"
title Ask Your Documents

if not exist ".venv\Scripts\activate.bat" (
  echo [ERROR] .venv not found. Create it with: python -m venv .venv
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"

curl -s -o NUL http://localhost:11434/api/tags
if errorlevel 1 (
  echo Ollama is not running. Starting it...
  start "" /min ollama serve
  timeout /t 3 /nobreak >NUL
)

echo.
echo Starting Ask Your Documents at http://localhost:8501
echo Close this window to stop the app.
echo.
streamlit run client_app.py --server.port 8501
pause
