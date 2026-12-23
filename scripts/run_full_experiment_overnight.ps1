$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

$outDir = Join-Path $repo "runs\full_experiment_1305"
New-Item -ItemType Directory -Force $outDir | Out-Null
$logPath = Join-Path $outDir "overnight.log"

if (-not (Test-Path (Join-Path $repo ".env"))) {
    throw "Missing .env; DEEPSEEK_API_KEY is required."
}

$env:PYTHONUNBUFFERED = "1"
$start = Get-Date
Start-Transcript -Path $logPath -Append | Out-Null
try {
    "PDDR full experiment START: $($start.ToString('yyyy-MM-dd HH:mm:ss'))" | Write-Output
    & python scripts\run_full_experiment.py
    $exitCode = $LASTEXITCODE
    "PDDR full experiment END: $((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')) exit=$exitCode" | Write-Output
    if ($exitCode -ne 0) {
        exit $exitCode
    }
}
catch {
    "PDDR full experiment FAILED: $($_.Exception.Message)" | Write-Output
    exit 1
}
finally {
    Stop-Transcript | Out-Null
}
