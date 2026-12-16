<#
.SYNOPSIS
    Starts Ollama (if not running), the DataStudio FastAPI backend, and the Next.js frontend.
#>

# .\start-dev.ps1

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend\data-studio-web"
$UvicornExe = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $UvicornExe)) {
    Write-Error "Backend virtual environment not found at $UvicornExe. Run 'python -m venv backend\.venv' and install requirements.txt first."
    exit 1
}

# 1. Start Ollama if port 11434 is not already listening
$ollamaListening = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $ollamaListening) {
    Write-Host "Starting Ollama server..." -ForegroundColor Cyan
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
else {
    Write-Host "Ollama is already running on port 11434." -ForegroundColor Green
}

# 2. Launch FastAPI Backend
Write-Host "Launching DataStudio Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "`$Host.UI.RawUI.WindowTitle = 'DataStudio Backend (8000)'; Set-Location '$BackendDir'; & '$UvicornExe' app.main:app --reload --host 127.0.0.1 --port 8000"
)

# 3. Launch Next.js Frontend
Write-Host "Launching DataStudio Frontend (http://localhost:3000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "`$Host.UI.RawUI.WindowTitle = 'DataStudio Frontend (3000)'; Set-Location '$FrontendDir'; pnpm dev"
)

Write-Host ""
Write-Host "DataStudio is starting up:" -ForegroundColor Green
Write-Host "  Frontend: http://localhost:3000"
Write-Host "  Backend:  http://127.0.0.1:8000"
Write-Host "  Swagger:  http://127.0.0.1:8000/docs"
