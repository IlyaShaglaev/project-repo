param(
    [Parameter(Mandatory = $true)][string]$LlamaExe,
    [Parameter(Mandatory = $true)][string]$Model,
    [string]$Python = 'python',
    [int]$GpuLayers = 0
)

$ErrorActionPreference = 'Stop'
$modelPath = (Resolve-Path -LiteralPath $Model).Path
$exePath = (Resolve-Path -LiteralPath $LlamaExe).Path
$failed = $false
if (Test-Path -LiteralPath $Python -PathType Leaf) {
    $Python = (Resolve-Path -LiteralPath $Python).Path
}

function Invoke-SciAuditPython {
    & $Python @args
    if ($LASTEXITCODE -ne 0) {
        throw "Python exited with $LASTEXITCODE. See logs for failed cases."
    }
}

Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $common = @('--exe', $exePath, '--model', $modelPath, '--gpu-layers', $GpuLayers)
    # Reproductions are stored separately from the recorded experiment.
    $jobs = @(
        @{ Method = 'baseline'; Input = 'data/submission/inputs.jsonl'; Name = 'baseline' },
        @{ Method = 'agent'; Input = 'data/submission/inputs.jsonl'; Name = 'agent' },
        @{ Method = 'agent'; Input = 'data/robustness/inputs.jsonl'; Name = 'robustness' }
    )
    foreach ($job in $jobs) {
        & $Python run.py @common --method $job.Method --input $job.Input `
            --output "outputs/reproduction/$($job.Name).jsonl" --log "outputs/reproduction/$($job.Name).log.jsonl"
        if ($LASTEXITCODE -ne 0) {
            $failed = $true
            Write-Warning "Some cases failed in $($job.Name). See its run log."
        }
    }
    Invoke-SciAuditPython scripts/score.py --gold data/assisted/reference_annotations.jsonl --pred outputs/reproduction/baseline.jsonl
    Invoke-SciAuditPython scripts/score.py --gold data/assisted/reference_annotations.jsonl --pred outputs/reproduction/agent.jsonl
} finally {
    Pop-Location
}
if ($failed) {
    exit 1
}
