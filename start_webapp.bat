@echo off
title AI Codebase Doctor - Web Application
echo ========================================================
echo   Starting AI Codebase Doctor Production Web App...
echo   URL: http://127.0.0.1:8000
echo ========================================================
echo.
cd /d "%~dp0"
python webapp.py
pause
