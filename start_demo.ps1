# BSR-MEETING AI - Khởi chạy nhanh bản Demo chính thức (Backend + Frontend)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== BSR-MEETING AI (BSR05) ===" -ForegroundColor Cyan
Write-Host "Thu muc du an: $Root"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root'; & '$Root\.venv\Scripts\python.exe' -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm.cmd run dev"

Start-Sleep -Seconds 3
Write-Host "Da khoi chay:" -ForegroundColor Green
Write-Host "  - Web Demo : http://localhost:5173" -ForegroundColor Yellow
Write-Host "  - API Docs : http://localhost:8000/docs" -ForegroundColor Yellow
