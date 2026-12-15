# Cross-session lock for RoutePick timing runs.
#
# Why: the benchmark times operations of 0.1-10 ms. Any other heavy process
# running at the same time changes which algorithm "wins" a query. Several agent
# sessions share this machine, so they coordinate through lock files in
# data/benchmarks/ (git-ignored).
#
#   .bench_lock             exclusive; held only while a timing run is in progress
#   .heavy_lock.<name>      shared; held by non-timing CPU-heavy jobs (graph build,
#                           training, compiling). Several may exist at once.
#
# Usage (always pair start/end; use try/finally):
#   .\scripts\lock.ps1 heavy-start S02      # blocks while a bench lock exists
#   .\scripts\lock.ps1 heavy-end   S02
#   .\scripts\lock.ps1 bench-start S03      # queues behind other bench locks, waits for
#                                           # heavy jobs to finish and CPU to go idle
#   .\scripts\lock.ps1 bench-end   S03
#   .\scripts\lock.ps1 status
#   .\scripts\lock.ps1 clear-stale          # removes locks older than 14 h

param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("heavy-start", "heavy-end", "bench-start", "bench-end", "status", "clear-stale")]
    [string]$Action,
    [Parameter(Position = 1)][string]$Name = "anon",
    [int]$TimeoutMin = 720,
    [double]$IdleCpuPct = 12,
    [int]$IdleSeconds = 30
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root "data\benchmarks"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$benchLock = Join-Path $dir ".bench_lock"
$staleHours = 14

function Get-HeavyLocks { Get-ChildItem -LiteralPath $dir -Filter ".heavy_lock.*" -Force -ErrorAction SilentlyContinue }

function Remove-IfStale([string]$path) {
    if (Test-Path -LiteralPath $path) {
        $age = (Get-Date) - (Get-Item -LiteralPath $path -Force).LastWriteTime
        if ($age.TotalHours -gt $staleHours) {
            Write-Host "[lock] removing stale lock $path (age $([int]$age.TotalHours) h)"
            Remove-Item -LiteralPath $path -Force
        }
    }
}

function New-LockFile([string]$path, [string]$owner) {
    # CreateNew fails if the file exists: atomic across processes.
    try {
        $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write)
        $w = New-Object System.IO.StreamWriter($fs)
        $w.Write("$owner|$(Get-Date -Format o)")
        $w.Dispose()
        return $true
    } catch [System.IO.IOException] {
        return $false
    }
}

function Get-CpuPct {
    try {
        return (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 3 -MaxSamples 1 -ErrorAction Stop).CounterSamples[0].CookedValue
    } catch {
        if (-not ("RoutePickCpuUtil" -as [type])) {
            Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class RoutePickCpuUtil {
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
    public static double Sample(int ms) {
        long i1, k1, u1, i2, k2, u2;
        GetSystemTimes(out i1, out k1, out u1);
        System.Threading.Thread.Sleep(ms);
        GetSystemTimes(out i2, out k2, out u2);
        long id = i2 - i1;
        long tot = (k2 - k1) + (u2 - u1);
        return tot > 0 ? (1.0 - (double)id / (double)tot) * 100.0 : 0.0;
    }
}
"@
        }
        return [RoutePickCpuUtil]::Sample(3000)
    }
}

$deadline = (Get-Date).AddMinutes($TimeoutMin)

switch ($Action) {
    "heavy-start" {
        while ($true) {
            Remove-IfStale $benchLock
            if (-not (Test-Path -LiteralPath $benchLock)) { break }
            if ((Get-Date) -gt $deadline) { throw "[lock] timeout waiting for bench lock" }
            Write-Host "[lock] bench lock active; $Name waits..."
            Start-Sleep -Seconds 30
        }
        $p = Join-Path $dir ".heavy_lock.$Name"
        Set-Content -LiteralPath $p -Value "$Name|$(Get-Date -Format o)"
        Write-Host "[lock] heavy-start $Name OK"
    }
    "heavy-end" {
        $p = Join-Path $dir ".heavy_lock.$Name"
        if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
        Write-Host "[lock] heavy-end $Name"
    }
    "bench-start" {
        # 1) take the exclusive lock (this also stops new heavy jobs from starting)
        while ($true) {
            Remove-IfStale $benchLock
            if (New-LockFile $benchLock $Name) { break }
            if ((Get-Date) -gt $deadline) { throw "[lock] timeout queuing for bench lock" }
            Write-Host "[lock] another timing run is in progress; $Name queues..."
            Start-Sleep -Seconds 30
        }
        # 2) wait for running heavy jobs to finish & 3) wait until CPU is idle
        try {
            while ($true) {
                Get-HeavyLocks | ForEach-Object { Remove-IfStale $_.FullName }
                if (-not (Get-HeavyLocks)) { break }
                if ((Get-Date) -gt $deadline) {
                    throw "[lock] timeout waiting for heavy jobs"
                }
                Write-Host "[lock] waiting for heavy jobs: $((Get-HeavyLocks | ForEach-Object Name) -join ', ')"
                Start-Sleep -Seconds 15
            }
            $need = [math]::Ceiling($IdleSeconds / 3)
            $ok = 0
            while ($ok -lt $need) {
                $cpu = Get-CpuPct
                if ($cpu -lt $IdleCpuPct) { $ok++ } else { $ok = 0; Write-Host ("[lock] CPU busy ({0:N0}%), waiting..." -f $cpu) }
                if ((Get-Date) -gt $deadline) {
                    throw "[lock] timeout waiting for idle CPU"
                }
            }
        } catch {
            if (Test-Path -LiteralPath $benchLock) { Remove-Item -LiteralPath $benchLock -Force -ErrorAction SilentlyContinue }
            throw
        }
        Write-Host "[lock] bench-start $Name OK (CPU idle)"
    }
    "bench-end" {
        if (Test-Path -LiteralPath $benchLock) { Remove-Item -LiteralPath $benchLock -Force }
        Write-Host "[lock] bench-end $Name"
    }
    "status" {
        if (Test-Path -LiteralPath $benchLock) {
            Write-Host ("BENCH LOCK : " + (Get-Content -LiteralPath $benchLock -Raw))
        } else { Write-Host "BENCH LOCK : none" }
        $h = @(Get-HeavyLocks)
        if ($h.Count) { $h | ForEach-Object { Write-Host ("HEAVY LOCK : " + (Get-Content -LiteralPath $_.FullName -Raw)) } }
        else { Write-Host "HEAVY LOCK : none" }
    }
    "clear-stale" {
        Remove-IfStale $benchLock
        Get-HeavyLocks | ForEach-Object { Remove-IfStale $_.FullName }
        Write-Host "[lock] clear-stale done"
    }
}
