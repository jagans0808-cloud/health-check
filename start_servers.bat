@echo off
echo ===================================================
echo Starting Smart Lung Mapping System...
echo ===================================================

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Smart Lung - Backend (FastAPI)" cmd /k "cd /d ""%~dp0backend"" && call .\venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

echo [2/2] Starting React Frontend on http://localhost:5173 ...
start "Smart Lung - Frontend (Vite)" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"

echo.
echo Both servers have been launched in separate windows!
echo Open your browser to: http://localhost:5173
echo.
pause

