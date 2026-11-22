# Build the RoutePick benchmark CLI with the portable MinGW-w64 toolchain.
#
# The toolchain must live on an ASCII-only path: g++ on Windows cannot spawn
# `ld` when its own bin directory contains non-ASCII characters (e.g. "Đồ án").
#
# Usage:
#   .\scripts\build_bench.ps1
#   .\scripts\build_bench.ps1 -Gxx "C:\msys64\mingw64\bin\g++.exe"

param(
    [string]$Gxx = "",
    [string]$Out = "benchmark/build/routepick_bench.exe",
    [switch]$DebugBuild
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

if (-not $Gxx) {
    $candidates = @(
        "C:\Users\Admin\tools\w64devkit\bin\g++.exe",
        "C:\msys64\mingw64\bin\g++.exe",
        "C:\mingw64\bin\g++.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { $Gxx = $c; break }
    }
    if (-not $Gxx) {
        $onPath = Get-Command g++ -ErrorAction SilentlyContinue
        if ($onPath) { $Gxx = $onPath.Source }
    }
}
if (-not $Gxx -or -not (Test-Path $Gxx)) {
    throw "g++ not found. Pass -Gxx <path to g++.exe> or install w64devkit."
}

$outPath = Join-Path $root $Out
New-Item -ItemType Directory -Force -Path (Split-Path $outPath) | Out-Null

# GNU ld (MinGW) fails on non-ASCII output paths, and this repo lives under
# "Đồ án". Build into an ASCII temp dir, then copy the binary into place.
$tmpDir = Join-Path $env:TEMP "routepick_build"
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$tmpOut = Join-Path $tmpDir "routepick_bench.exe"

$sources = @(
    (Join-Path $root "benchmark/src/main.cpp"),
    (Join-Path $root "benchmark/src/graph.cpp"),
    (Join-Path $root "benchmark/src/algorithms.cpp")
)

$flags = @("-std=c++17", "-Wall", "-Wextra", "-static")
$flags += if ($DebugBuild) { @("-O1", "-g") } else { @("-O2", "-DNDEBUG") }

Write-Host "g++: $Gxx"
& $Gxx @flags @sources -o $tmpOut
if ($LASTEXITCODE -ne 0) { throw "compile failed (exit $LASTEXITCODE)" }

Copy-Item $tmpOut $outPath -Force
Write-Host "OK -> $outPath"
& $outPath 2>&1 | Select-Object -First 2
