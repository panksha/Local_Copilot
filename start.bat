@echo off
echo Starting Local Copilot Agent...
echo.
echo Make sure Ollama is running: ollama serve
echo.
cd /d "%~dp0"
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
pause
