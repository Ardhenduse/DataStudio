<#
.SYNOPSIS
    Starts Ollama (if not running) and launches the Google ADK Web Dev UI in a new PowerShell window on port 8001,
    connected to the shared DataStudio ADK session database so all app events and traces are visible.
#>

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AdkAgentsDir = Join-Path $RootDir "backend\adk_agents"
$AdkExe = Join-Path $RootDir "backend\.venv\Scripts\adk.exe"
$SessionDbDir = Join-Path $AdkAgentsDir ".adk"
if (-not (Test-Path $SessionDbDir)) {
    New-Item -ItemType Directory -Force -Path $SessionDbDir | Out-Null
}
$SessionDbPath = (Join-Path $SessionDbDir "session.db") -replace "\\", "/"
$SessionUri = "sqlite+aiosqlite:///$SessionDbPath"

if (-not (Test-Path $AdkExe)) {
    Write-Error "ADK CLI not found at $AdkExe. Ensure backend\.venv is installed."
    exit 1
}

# Start Ollama if port 11434 is not already listening
$ollamaListening = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $ollamaListening) {
    Write-Host "Starting Ollama server..." -ForegroundColor Cyan
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 2
}

Write-Host "Launching Google ADK Web UI in a new window (http://127.0.0.1:8001)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "`$Host.UI.RawUI.WindowTitle = 'DataStudio ADK Web (8001)'; Set-Location '$AdkAgentsDir'; & '$AdkExe' web --port 8001 --session_service_uri '$SessionUri'"
)

Write-Host "ADK Web UI: http://127.0.0.1:8001 (select 'datastudio_agent')" -ForegroundColor Green
