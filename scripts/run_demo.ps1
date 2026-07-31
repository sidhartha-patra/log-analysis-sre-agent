$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    $python = 'python'
}

Push-Location $root
& $python -m log_analysis_sre_agent run 'Analyze fixture payment-outage' --json-output
& $python -m log_analysis_sre_agent run 'Analyze fixture auth-spike' --json-output
& $python -m log_analysis_sre_agent run 'Analyze fixture payment-outage and export brief' --auto-approve --json-output
Pop-Location
