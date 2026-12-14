$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "=== KHOI DONG WATER ACTION 360 ===" -ForegroundColor Cyan

Start-Process -FilePath "$Root\.venv\Scripts\python.exe" -ArgumentList "-m uvicorn app.main:app --host 0.0.0.0 --port 8036" -WorkingDirectory "$Root\backend"
Start-Sleep -Seconds 2
Start-Process -FilePath "npm.cmd" -ArgumentList "run dev" -WorkingDirectory "$Root\frontend"
Start-Sleep -Seconds 2
Write-Host "Website: http://localhost:5186 | API Docs: http://localhost:8036/docs" -ForegroundColor Green
