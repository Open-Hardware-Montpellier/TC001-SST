@echo off
cd /d "%~dp0"
chcp 65001 >nul
".venv\Scripts\python.exe" sous_titres.py %*
if errorlevel 1 pause
