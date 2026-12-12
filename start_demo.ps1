# One-click demo start (PowerShell).  Usage, from the project folder:   .\start_demo.ps1
# 1) tries to start the database (Docker); if that fails, the app still works from the JSON files
# 2) runs the self-check  3) starts the app  4) opens the browser
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
Write-Host "== VANTAGE demo start ==" -ForegroundColor Cyan
$useDb = $false
try {
    docker compose up -d 2>&1 | Out-Null
    Start-Sleep -Seconds 6
    python -c "import sys; sys.path.insert(0, 'src'); import psycopg; from vantage.config import db_url; psycopg.connect(db_url(), connect_timeout=3).close()" 2>$null
    if ($LASTEXITCODE -eq 0) { $useDb = $true }
} catch { }
if ($useDb) { $env:VANTAGE_USE_DB = "1"; Write-Host "Database OK: the app will read PostGIS." -ForegroundColor Green }
else { Remove-Item Env:VANTAGE_USE_DB -ErrorAction SilentlyContinue; Write-Host "Database not reachable: the app will read the JSON files (same numbers)." -ForegroundColor Yellow }
python scripts/selfcheck.py --api http://127.0.0.1:8000 | Select-String -Pattern "FAIL|SUMMARY"
Start-Process "http://127.0.0.1:8000"
uvicorn vantage.api.main:app --app-dir src --port 8000
