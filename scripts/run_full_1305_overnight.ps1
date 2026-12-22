param(
    [string]$OutDir = "runs\vanilla_full_1305_nothink",
    [double]$Sleep = 0.5
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

$resolvedOut = Join-Path $repo $OutDir
New-Item -ItemType Directory -Force $resolvedOut | Out-Null
$logPath = Join-Path $resolvedOut "overnight.log"

if (-not (Test-Path (Join-Path $repo ".env"))) {
    throw "Missing .env; DEEPSEEK_API_KEY is required."
}

$env:PYTHONUNBUFFERED = "1"
$start = Get-Date
Start-Transcript -Path $logPath -Append | Out-Null
try {
    "PDDR full run START: $($start.ToString('yyyy-MM-dd HH:mm:ss'))" | Write-Output
    "Output: $resolvedOut" | Write-Output

    & python scripts\run_full_vanilla_pipeline.py `
        --dataset data\processed\sec_1305.jsonl `
        --out $resolvedOut `
        --stage all `
        --sleep $Sleep
    $exitCode = $LASTEXITCODE

    "PDDR full run END: $((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')) exit=$exitCode" | Write-Output
    if ($exitCode -ne 0) {
        exit $exitCode
    }
}
catch {
    "PDDR full run FAILED: $($_.Exception.Message)" | Write-Output
    exit 1
}
finally {
    Stop-Transcript | Out-Null
}
