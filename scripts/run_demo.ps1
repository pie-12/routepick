# Start (or stop) the RoutePick demo: FastAPI on 8000 + Vite on 5173.
#
#   .\scripts\run_demo.ps1              # start both, wait for health, open browser
#   .\scripts\run_demo.ps1 -Stop        # stop whatever is listening on both ports
#   .\scripts\run_demo.ps1 -NoBrowser   # start without opening a window
#
# Data, models and the map GeoJSON are already generated in this repository, so
# nothing else needs to run before a demo.

param(
    [switch]$Stop,
    [switch]$NoBrowser,
    [int]$ApiPort = 8000,
    [int]$WebPort = 5173
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Get-PortOwner([int]$port) {
    (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty OwningProcess)
}

function Stop-Port([int]$port, [string]$name) {
    $procId = Get-PortOwner $port
    if (-not $procId) {
        Write-Host "  $name ($port): not running"
        return
    }
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$procId" -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty ProcessId
    foreach ($pidToStop in @($children) + @($procId)) {
        if ($pidToStop) { Stop-Process -Id $pidToStop -Force -ErrorAction SilentlyContinue }
    }
    Write-Host "  $name ($port): stopped (pid $procId)"
}

if ($Stop) {
    Write-Host "Stopping RoutePick demo..."
    Stop-Port $ApiPort "api"
    Stop-Port $WebPort "web"
    exit 0
}

Write-Host "RoutePick demo"
Write-Host "  repo: $root"

if (-not (Get-PortOwner $ApiPort)) {
    Write-Host "  starting API on $ApiPort ..."
    Start-Process -FilePath "python" `
        -ArgumentList "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "$ApiPort", "--log-level", "warning" `
        -WorkingDirectory $root -WindowStyle Hidden
} else {
    Write-Host "  API already listening on $ApiPort"
}

if (-not (Get-PortOwner $WebPort)) {
    Write-Host "  starting web on $WebPort ..."
    Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "npm run dev -- --host 127.0.0.1 --port $WebPort" `
        -WorkingDirectory (Join-Path $root "web") -WindowStyle Hidden
} else {
    Write-Host "  web already listening on $WebPort"
}

Write-Host "  waiting for services ..."
$deadline = (Get-Date).AddSeconds(45)
$apiOk = $false
$webOk = $false
while ((Get-Date) -lt $deadline -and (-not ($apiOk -and $webOk))) {
    if (-not $apiOk) {
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:$ApiPort/health" -UseBasicParsing -TimeoutSec 3
            $apiOk = $r.StatusCode -eq 200
        } catch { }
    }
    if (-not $webOk) {
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:$WebPort/" -UseBasicParsing -TimeoutSec 3
            $webOk = $r.StatusCode -eq 200
        } catch { }
    }
    if (-not ($apiOk -and $webOk)) { Start-Sleep -Milliseconds 800 }
}

if (-not $apiOk) { Write-Warning "API did not answer on port $ApiPort" }
if (-not $webOk) { Write-Warning "web did not answer on port $WebPort" }

if ($apiOk -and $webOk) {
    Write-Host ""
    Write-Host "  ready: http://localhost:$WebPort"
    Write-Host "  demo query: http://localhost:$WebPort/?demo=1&q=643&city=da_nang"
    Write-Host "  stop with: .\scripts\run_demo.ps1 -Stop"
    if (-not $NoBrowser) { Start-Process "http://localhost:$WebPort" }
} else {
    exit 1
}
