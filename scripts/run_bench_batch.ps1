# Batch benchmark runner with exclusive locking, power control, canary drift check, and manifest logging.
#
# Why: RoutePick timing runs measure 0.1-10 ms queries. Running jobs sequentially inside a
# locked, plugged-in, high-performance power window bracketed by canary checks ensures
# reproducible measurements and flags any window invalidated by >10% timing drift.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_bench_batch.ps1 `
#       -Jobs <file.json> -Name <S..> [-Exe benchmark\build\routepick_bench.exe] `
#       [-NoCanary] [-AllowBattery] [-SetBaseline]

param(
    [Parameter(Mandatory = $true)]
    [string]$Jobs,
    [Parameter(Mandatory = $true)]
    [string]$Name,
    [string]$Exe = "benchmark/build/routepick_bench.exe",
    [switch]$NoCanary,
    [switch]$AllowBattery,
    [switch]$SetBaseline,
    [double]$IdleCpuPct = 25,
    [int]$IdleSeconds = 15
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot

$lockScript = Join-Path $PSScriptRoot "lock.ps1"
$benchDir = "data/benchmarks"
$logsDir = "data/benchmarks/_logs"
$manifestPath = "data/benchmarks/_manifest.jsonl"

New-Item -ItemType Directory -Force -Path $benchDir | Out-Null
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null

function Get-RelativeRepoPath([string]$p) {
    $norm = $p -replace '\\', '/'
    if ([System.IO.Path]::IsPathRooted($p)) {
        $fullRoot = [System.IO.Path]::GetFullPath($repoRoot).TrimEnd('\', '/')
        $fullPath = [System.IO.Path]::GetFullPath($p)
        if ($fullPath.StartsWith($fullRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            return ($fullPath.Substring($fullRoot.Length).TrimStart('\', '/')) -replace '\\', '/'
        }
    }
    return $norm
}

function Test-OnBattery {
    try {
        $batteries = @(Get-CimInstance -ClassName Win32_Battery -ErrorAction Stop)
        if ($batteries.Count -eq 0) {
            return $false
        }
        foreach ($b in $batteries) {
            # BatteryStatus 1 = Discharging (running on battery)
            if ($b.BatteryStatus -eq 1) {
                return $true
            }
        }
        return $false
    } catch {
        try {
            Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
            $status = [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus
            return ($status -eq [System.Windows.Forms.PowerLineStatus]::Offline)
        } catch {
            Write-Warning "[bench] Could not query battery status; assuming AC power."
            return $false
        }
    }
}

function Get-ActivePowerSchemeGuid {
    $out = (& powercfg /getactivescheme 2>&1) -join "`n"
    if ($out -match '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})') {
        return $Matches[1]
    }
    return $null
}

function Get-ActivePowerSchemeLine {
    return ((& powercfg /getactivescheme 2>&1) -join " ").Trim()
}

function Get-CpuName {
    try {
        $cpu = (Get-ItemProperty -Path "HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0" -ErrorAction Stop).ProcessorNameString
        if ($cpu) { return $cpu.Trim() }
    } catch {}
    try {
        $cpu = (Get-CimInstance -ClassName Win32_Processor -ErrorAction Stop | Select-Object -First 1).Name
        if ($cpu) { return $cpu.Trim() }
    } catch {}
    return $env:PROCESSOR_IDENTIFIER
}

function Get-GitCommit {
    try {
        $c = (& git rev-parse --short HEAD 2>$null)
        if ($LASTEXITCODE -eq 0 -and $c) { return $c.Trim() }
    } catch {}
    return "unknown"
}

if (-not (Test-Path -LiteralPath $Jobs)) {
    Pop-Location
    throw "[bench] Jobs file not found: $Jobs"
}

$exeRel = Get-RelativeRepoPath $Exe
if (-not (Test-Path -LiteralPath $exeRel)) {
    Pop-Location
    throw "[bench] Benchmark executable not found: $exeRel"
}

$parsedJobs = Get-Content -Raw -LiteralPath $Jobs -Encoding UTF8 | ConvertFrom-Json
if ($parsedJobs -is [System.Array]) { $jobList = $parsedJobs } else { $jobList = @($parsedJobs) }
if ($jobList.Count -eq 0) {
    Pop-Location
    throw "[bench] Jobs file is empty: $Jobs"
}

$exeSha256 = (Get-FileHash -LiteralPath $exeRel -Algorithm SHA256).Hash.ToLowerInvariant()
$commitHash = Get-GitCommit
$hostname = $env:COMPUTERNAME
$cpuName = Get-CpuName
$windowStamp = Get-Date -Format "yyyyMMdd_HHmmss"
$windowId = "${Name}_${windowStamp}"

$lockAcquired = $false
$origPowerGuid = $null
$powerPlanBefore = ""
$powerPlanActive = ""
$startCanaryJson = "data/benchmarks/_canary_start_${windowId}.json"
$endCanaryJson = "data/benchmarks/_canary_end_${windowId}.json"
$exitCode = 0

try {
    # 1. Acquire exclusive benchmark lock
    & $lockScript bench-start $Name -IdleCpuPct $IdleCpuPct -IdleSeconds $IdleSeconds
    if ($LASTEXITCODE -ne 0) { throw "[bench] Failed to acquire bench lock." }
    $lockAcquired = $true

    # 2. Check AC power
    if (-not $AllowBattery) {
        if (Test-OnBattery) {
            throw "[bench] Machine is running on battery. Plug in AC power or pass -AllowBattery."
        }
    }

    # 3. Record and set High Performance power plan (SCHEME_MIN)
    $powerPlanBefore = Get-ActivePowerSchemeLine
    $origPowerGuid = Get-ActivePowerSchemeGuid
    & powercfg /setactive SCHEME_MIN 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "[bench] powercfg /setactive SCHEME_MIN failed (exit $LASTEXITCODE); continuing with current plan."
    }
    $powerPlanActive = Get-ActivePowerSchemeLine
    Write-Host "[bench] power plan: $powerPlanActive"

    # 4. Canary start
    if (-not $NoCanary) {
        $canaryArgs = @(
            "scripts/bench_canary.py",
            "--exe", $exeRel,
            "--tag", "start",
            "--window", $windowId,
            "--json-out", $startCanaryJson
        )
        if ($SetBaseline) {
            $canaryArgs += "--set-baseline"
        }
        & python @canaryArgs
        if ($LASTEXITCODE -ne 0) {
            throw "[bench] Canary start failed (exit $LASTEXITCODE)."
        }
    }

    # 5. Run jobs sequentially
    $jobRecords = @()
    $idx = 0
    foreach ($job in $jobList) {
        $idx++
        $city = [string]$job.city
        $queriesRel = Get-RelativeRepoPath ([string]$job.queries)
        $outRel = Get-RelativeRepoPath ([string]$job.out)
        $propNames = @($job.PSObject.Properties | ForEach-Object { $_.Name })
        $algos = if (($propNames -contains "algos") -and $job.algos) { [string]$job.algos } else { "dijkstra,astar,bidir" }
        $repeat = if (($propNames -contains "repeat") -and $job.repeat) { [int]$job.repeat } else { 11 }
        $extra = @()
        if (($propNames -contains "extra") -and $job.extra) {
            $extra = @($job.extra | ForEach-Object { [string]$_ })
        }

        $outParent = Split-Path -Parent $outRel
        if ($outParent -and -not (Test-Path -LiteralPath $outParent)) {
            New-Item -ItemType Directory -Force -Path $outParent | Out-Null
        }

        $jobStamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $logRel = "data/benchmarks/_logs/${Name}_${jobStamp}.log"
        if (Test-Path -LiteralPath $logRel) {
            $logRel = "data/benchmarks/_logs/${Name}_${jobStamp}_j${idx}.log"
        }

        $cmdArgs = @(
            "bench",
            "--graph", "data/processed",
            "--city", $city,
            "--queries", $queriesRel,
            "--out", $outRel,
            "--repeat", [string]$repeat,
            "--algos", $algos
        ) + $extra

        Write-Host "[bench] [$idx/$($jobList.Count)] $city -> $outRel (repeat=$repeat, algos=$algos)"
        $t0 = Get-Date
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & $exeRel @cmdArgs *> $logRel
        $jobExit = $LASTEXITCODE
        $ErrorActionPreference = $prevEap
        $t1 = Get-Date
        $dur = [math]::Round(($t1 - $t0).TotalSeconds, 3)

        $jobRecords += [PSCustomObject]@{
            timestamp = $t1.ToString("o")
            window = $windowId
            name = $Name
            job_index = $idx
            city = $city
            queries = $queriesRel
            out = $outRel
            algos = $algos
            repeat = $repeat
            extra = $extra
            duration_s = $dur
            exit_code = $jobExit
            log_file = $logRel
        }

        if ($jobExit -ne 0) {
            Write-Host "[bench] ERROR: job $idx ($city) exited with code $jobExit. See $logRel" -ForegroundColor Red
            throw "[bench] Job $idx ($city) failed with exit code $jobExit."
        }
        Write-Host "[bench] [$idx/$($jobList.Count)] done in ${dur}s (log: $logRel)"
    }

    # 6. Canary end
    $valid = $true
    $canaryDriftStart = $null
    $canaryDriftBaseline = $null
    if (-not $NoCanary) {
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & python "scripts/bench_canary.py" --exe $exeRel --tag end --window $windowId --json-out $endCanaryJson
        $canaryExit = $LASTEXITCODE
        $ErrorActionPreference = $prevEap

        if (Test-Path -LiteralPath $endCanaryJson) {
            $endSummary = Get-Content -Raw -LiteralPath $endCanaryJson -Encoding UTF8 | ConvertFrom-Json
            $canaryDriftStart = $endSummary.drift_vs_start
            $canaryDriftBaseline = $endSummary.drift_vs_baseline
        }

        if ($canaryExit -eq 3) {
            $valid = $false
            $exitCode = 3
            Write-Host "[bench] WARNING: Canary end drift >10%! Marking window $windowId as INVALID (valid=false). Re-run this window!" -ForegroundColor Red
        } elseif ($canaryExit -ne 0) {
            throw "[bench] Canary end failed with unexpected exit code $canaryExit."
        }
    }

    # 7. Append manifest entries (one JSON line per job)
    foreach ($rec in $jobRecords) {
        $entry = [ordered]@{
            timestamp = $rec.timestamp
            window = $rec.window
            name = $rec.name
            job_index = $rec.job_index
            city = $rec.city
            queries = $rec.queries
            out = $rec.out
            algos = $rec.algos
            repeat = $rec.repeat
            extra = $rec.extra
            duration_s = $rec.duration_s
            exit_code = $rec.exit_code
            log_file = $rec.log_file
            commit = $commitHash
            exe = $exeRel
            exe_sha256 = $exeSha256
            hostname = $hostname
            cpu = $cpuName
            power_plan_before = $powerPlanBefore
            power_plan_active = $powerPlanActive
            canary_drift_vs_start = $canaryDriftStart
            canary_drift_vs_baseline = $canaryDriftBaseline
            valid = $valid
        }
        $line = $entry | ConvertTo-Json -Compress -Depth 6
        Add-Content -LiteralPath $manifestPath -Value $line -Encoding UTF8
    }
    Write-Host "[bench] recorded $($jobRecords.Count) job(s) to $manifestPath (valid=$valid)"
}
finally {
    if ($origPowerGuid) {
        try {
            & powercfg /setactive $origPowerGuid 2>&1 | Out-Null
            Write-Host "[bench] restored power plan: $origPowerGuid"
        } catch {
            Write-Warning "[bench] Failed to restore power plan $origPowerGuid"
        }
    }
    foreach ($tmp in @($startCanaryJson, $endCanaryJson)) {
        if (Test-Path -LiteralPath $tmp) {
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        }
    }
    if ($lockAcquired) {
        try {
            & $lockScript bench-end $Name
        } catch {
            Write-Warning "[bench] Failed to release bench lock for $Name"
        }
    }
    Pop-Location
}

exit $exitCode
