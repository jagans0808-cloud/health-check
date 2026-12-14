Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting Smart Lung Mapping System (Windows 11)..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

# 1. Launch Backend in new window
Write-Host "[1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\backend'; .\venv\Scripts\Activate.ps1; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

# 2. Launch Frontend in new window
Write-Host "[2/2] Starting React Vite Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\frontend'; npm run dev"

Write-Host ""
Write-Host "Both servers are launching in their own terminal windows." -ForegroundColor Yellow
Write-Host "Open your browser to: http://localhost:5173" -ForegroundColor Yellow
Write-Host ""

