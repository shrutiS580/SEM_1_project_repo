@echo off
title MaintainIQ - Industrial Maintenance Management System
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [MaintainIQ] Creating Python virtual environment...
    py -m venv venv
    if errorlevel 1 (
        python -m venv venv
    )
)

echo [MaintainIQ] Installing / verifying dependencies...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt

echo.
echo [MaintainIQ] Starting server at http://127.0.0.1:5000
echo [MaintainIQ] Admin login: admin@maintainiq.local / Admin@123
echo [MaintainIQ] Press Ctrl+C to stop the server.
echo.
start "" "http://127.0.0.1:5000"
venv\Scripts\python.exe app.py
pause
