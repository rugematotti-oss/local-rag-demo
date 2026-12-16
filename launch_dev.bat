@echo off
setlocal
cd /d "%~dp0"
title Ask Your Documents (dev - sources visible)

if not exist ".venv\Scripts\activate.bat" (
  echo [ERROR] .venv not found.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"

curl -s -o NUL http://localhost:11434/api/tags
if errorlevel 1 (
  echo Starting Ollama...
  start "" /min ollama serve
  timeout /t 3 /nobreak >NUL
)

streamlit run app.py --server.port 8502
pause
