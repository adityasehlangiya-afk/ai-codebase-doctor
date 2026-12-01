@echo off
title AI Codebase Doctor Dashboard
cd /d "%~dp0"
rem Set GEMINI_API_KEY in your system environment or .env file if using live Gemini mode
if "%GEMINI_API_KEY%"=="" echo Running in offline_expert mode (set GEMINI_API_KEY env var for live Gemini)
echo =======================================================
echo    Starting AI Codebase Doctor Dashboard...
echo    Access URL: http://127.0.0.1:8501
echo =======================================================
python -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
pause
