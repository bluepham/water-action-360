@echo off
chcp 65001 >nul
title WATER ACTION 360 - Khoi dong He thong STEM, AI & 3D
echo ======================================================================
echo   WATER ACTION 360 - HANH DONG THAT - KET NOI THAT - THAY DOI THAT
echo ======================================================================

cd /d "%~dp0"

echo [1/2] Khoi dong FastAPI Backend + OpenCV Water AI + VieNeu-TTS Bridge (Port 8036)...
start "WATER ACTION 360 - Backend API" cmd /k "cd /d "%~dp0backend" && ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8036"

timeout /t 3 >nul

echo [2/2] Khoi dong React + Three.js + GIS Frontend (Port 5186)...
start "WATER ACTION 360 - Frontend Web" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 3 >nul
echo.
echo He thong da san sang tai: http://localhost:5186
echo Tai khoan Giao vien trinh dien (Demo): admin / 123456
start http://localhost:5186
