# ============================================================
#  PharmaLead AI — dev setup & run script (Windows PowerShell)
#  Usage:  .\start.ps1          → start the backend
#          .\start.ps1 -Reset   → delete .venv and re-create it
#          .\start.ps1 -Docker  → start full stack with Docker
# ============================================================
param(
    [switch]$Reset,
    [switch]$Docker
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root     = $PSScriptRoot
$Backend  = Join-Path $Root "backend"
$VenvDir  = Join-Path $Backend ".venv"
$PyExe    = "C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python313\python.exe"

# ── Fallback: find python via py launcher ──────────────────────
if (-not (Test-Path $PyExe)) {
    try {
        $PyExe = (py -0p 2>$null | Select-String "3\.1[3-9]" | Select-Object -First 1).ToString().Trim().Split(" ")[-1]
    } catch {}
}
if (-not (Test-Path $PyExe)) {
    Write-Error "Python 3.13 not found. Install from https://python.org and try again."
    exit 1
}
Write-Host "Using Python: $PyExe" -ForegroundColor Cyan

# ── Docker mode ───────────────────────────────────────────────
if ($Docker) {
    Write-Host "`nStarting full stack with Docker Compose..." -ForegroundColor Yellow
    Set-Location $Root
    docker compose up --build
    exit
}

# ── Reset: remove old .venv ───────────────────────────────────
if ($Reset -and (Test-Path $VenvDir)) {
    Write-Host "Removing old .venv..." -ForegroundColor Yellow
    # Use cmd /c rd to bypass PowerShell file-lock issues
    cmd /c "rd /s /q `"$VenvDir`"" 2>$null
    if (Test-Path $VenvDir) {
        Write-Warning "Some files could not be deleted (locked by antivirus?). Continuing anyway."
    }
}

# ── Create venv if missing or broken ─────────────────────────
$PythonInVenv = Join-Path $VenvDir "Scripts\python.exe"
$PyVenvCfg    = Join-Path $VenvDir "pyvenv.cfg"
if (-not ((Test-Path $PythonInVenv) -and (Test-Path $PyVenvCfg))) {
    Write-Host "`nCreating virtual environment (--without-pip)..." -ForegroundColor Yellow
    & $PyExe -m venv $VenvDir --without-pip
    if (-not (Test-Path $PythonInVenv)) {
        Write-Error "Failed to create venv. Try running this script as Administrator."
        exit 1
    }
    Write-Host "Bootstrapping pip..." -ForegroundColor Yellow
    & $PythonInVenv -m ensurepip --upgrade
    & $PythonInVenv -m pip install --upgrade pip setuptools wheel --quiet
}

# ── Install / sync dependencies ───────────────────────────────
Write-Host "`nInstalling backend dependencies..." -ForegroundColor Yellow
$ReqDev = Join-Path $Backend "requirements-dev.txt"
& $PythonInVenv -m pip install -r $ReqDev --quiet

# ── Verify critical imports ───────────────────────────────────
Write-Host "`nVerifying imports..." -ForegroundColor Yellow
& $PythonInVenv -c "import fastapi, sqlalchemy, uvicorn; print('  fastapi/sqlalchemy/uvicorn OK')"
& $PythonInVenv -c "import psycopg2; print('  psycopg2 OK')" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  psycopg2 not available — SQLite fallback will be used." -ForegroundColor DarkYellow
}

# ── Ensure ML model artifacts exist ───────────────────────────
$ScoringModel    = Join-Path $Root "ml\models\lead_scoring_model.joblib"
$ConversionModel = Join-Path $Root "ml\models\conversion_model.joblib"
if (-not ((Test-Path $ScoringModel) -and (Test-Path $ConversionModel))) {
    Write-Host "`nGenerating synthetic data and training ML models (first-time setup)..." -ForegroundColor Yellow
    Set-Location $Root
    & $PythonInVenv -m ml.pipelines.synthetic_data_generator
    & $PythonInVenv -m ml.train_scoring
    & $PythonInVenv -m ml.train_conversion
}

# ── Create .env if missing ────────────────────────────────────
$EnvFile = Join-Path $Backend ".env"
if (-not (Test-Path $EnvFile)) {
    Write-Host "`nCreating .env from template..." -ForegroundColor Yellow
    Copy-Item (Join-Path $Root ".env.example") $EnvFile
    # Switch to SQLite by default for local dev
    (Get-Content $EnvFile) -replace "DATABASE_URL=postgresql.*", "DATABASE_URL=sqlite:///./pharmalead_dev.db" | Set-Content $EnvFile
}

# ── Run the server ────────────────────────────────────────────
Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  Starting PharmaLead AI backend..." -ForegroundColor Green
Write-Host "  API Docs → http://localhost:8000/api/docs" -ForegroundColor Green
Write-Host "  Press Ctrl+C to stop" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green

Set-Location $Backend
$env:PYTHONPATH = $Backend
& $PythonInVenv -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
