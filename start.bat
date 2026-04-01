@echo off
echo ============================================
echo      EnergyIQ - IoT Energy Platform
echo ============================================
echo.

:: Start Flask Backend in a new window
echo [1/2] Starting Flask Backend on port 5000...
start "EnergyIQ Backend" cmd /k "cd /d "%~dp0backend" && python app.py"

:: Wait 2 seconds for backend to start
timeout /t 2 /nobreak > nul

:: Start React Frontend in a new window
echo [2/2] Starting React Frontend on port 5173...
start "EnergyIQ Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ============================================
echo Both servers are starting in new windows!
echo.
echo Frontend: http://localhost:5173
echo Backend:  http://127.0.0.1:5000
echo.
echo Login credentials:
echo   Operator: operator / operator123
echo   Manager:  manager / manager123
echo ============================================
echo.
echo Open http://localhost:5173 in your browser.
pause
