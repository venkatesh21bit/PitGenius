@echo off
REM Toyota GR Cup Racing Dashboard - Complete Startup Script
REM This script starts both the backend API and frontend dashboard

echo ========================================
echo  TOYOTA GR CUP RACING DASHBOARD
echo  AI-Powered Pit Strategy Optimizer
echo ========================================
echo.

REM Check if virtual environment exists
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found!
    echo Please run: python -m venv .venv
    echo Then activate and install dependencies
    pause
    exit /b 1
)

REM Check if frontend dependencies installed
if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not installed!
    echo Please run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

echo [1/3] Starting Backend API...
echo.
start "Toyota GR Cup API" cmd /k ".venv\Scripts\python.exe run_api.py"

REM Wait for backend to start
echo Waiting for API to start (5 seconds)...
timeout /t 5 /nobreak >nul

echo.
echo [2/3] Starting Frontend Dashboard...
echo.
start "Toyota GR Cup Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo [3/3] Opening Browser...
echo.
timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo ========================================
echo  DASHBOARD READY!
echo ========================================
echo.
echo  Backend API:  http://localhost:8000
echo  Frontend:     http://localhost:5173
echo  API Docs:     http://localhost:8000/docs
echo.
echo  Press Ctrl+C in each terminal to stop
echo ========================================
echo.
pause
