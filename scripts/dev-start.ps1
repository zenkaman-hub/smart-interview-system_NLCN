<#
.SYNOPSIS
    Starts all 3 local dev services (FastAPI :8000, Spring Boot :8080, Next.js :3000) in separate PowerShell windows.
.EXAMPLE
    $env:DB_PASSWORD="your_mysql_password"
    .\scripts\dev-start.ps1
#>

param(
    [string]$DbPassword = $env:DB_PASSWORD,
    [string]$DbUsername = $(if ($env:DB_USERNAME) { $env:DB_USERNAME } else { "root" })
)

$Root = Split-Path -Parent $PSScriptRoot

if (-not $DbPassword) {
    Write-Warning "DB_PASSWORD is empty. Set `$env:DB_PASSWORD or pass -DbPassword if your MySQL root user requires a password."
}

Write-Host "Starting Smart Interview System from $Root ..." -ForegroundColor Cyan

# 1. Python AI Service (:8000)
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\ai'; `$Host.UI.RawUI.WindowTitle='Smart Interview - AI (:8000)'; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
)

# 2. Spring Boot Core Backend (:8080)
$BackendEnvCmd = ""
if ($DbPassword) {
    $BackendEnvCmd = "`$env:DB_USERNAME='$DbUsername'; `$env:DB_PASSWORD='$DbPassword'; "
}
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\backend'; `$Host.UI.RawUI.WindowTitle='Smart Interview - Backend (:8080)'; ${BackendEnvCmd}.\mvnw.cmd spring-boot:run"
)

# 3. Next.js Frontend (:3000)
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\frontend'; `$Host.UI.RawUI.WindowTitle='Smart Interview - Frontend (:3000)'; npm run dev"
)

Write-Host "Launched 3 dev terminals:" -ForegroundColor Green
Write-Host "  - AI Service : http://localhost:8000/docs"
Write-Host "  - Backend    : http://localhost:8080/api/v1/health"
Write-Host "  - Frontend   : http://localhost:3000"
