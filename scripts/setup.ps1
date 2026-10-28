param(
    [switch]$SkipWeb
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not (Test-Path ".venv")) {
    Write-Host "Creating .venv..."
    python -m venv .venv
}

$python = Join-Path $root ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

if (-not $SkipWeb) {
    Write-Host "Installing web dependencies..."
    Push-Location (Join-Path $root "web")
    npm install
    Pop-Location
}

Write-Host ""
Write-Host "Done."
Write-Host "Activate: .\.venv\Scripts\Activate.ps1"
Write-Host "API:      uvicorn api.main:app --reload"
Write-Host "Web:      cd web; npm run dev"
