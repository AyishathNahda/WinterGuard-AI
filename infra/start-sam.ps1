param([Parameter(Mandatory)][ValidateSet('live','demo')][string]$Mode)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$local = Join-Path (Get-Location) '.aws-sam'
$sam = Join-Path $local 'samenv\Scripts\sam.exe'
if (!(Test-Path $sam)) { $sam = (Get-Command sam.cmd).Source }
# Run this script in a separate PowerShell process. Never inherit an AWS profile.
Get-ChildItem Env:AWS_* | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:AWS_CONFIG_FILE = Join-Path $local 'no-config'
$env:AWS_SHARED_CREDENTIALS_FILE = Join-Path $local 'no-credentials'
$env:AWS_EC2_METADATA_DISABLED = 'true'
$env:AWS_DEFAULT_REGION = 'ap-south-1'
$env:SAM_CLI_TELEMETRY = '0'
$env:SAM_CLI_CHECK_NEWER_VERSION = '0'
& $sam --version
if ($LASTEXITCODE) { throw 'SAM CLI unavailable' }
if ($Mode -eq 'demo') {
    & .\backend\.venv\Scripts\python.exe infra/prepare_demo.py
    if ($LASTEXITCODE) { throw 'Local package preparation failed' }
    $template = 'infra/template.local.yaml'
    $port = 3000
} else {
    $template = 'infra/template.live.yaml'
    $port = 3001
}
Write-Host "SAM Local ($Mode) on 127.0.0.1:$port"
# SAM's development server prints GET query strings, including location searches.
$ErrorActionPreference = 'Continue'
& $sam local start-api --template $template --host 127.0.0.1 --port $port --warm-containers EAGER --skip-pull-image 2>&1 |
    ForEach-Object {
        $line = $_.ToString()
        if ($line -ne 'System.Management.Automation.RemoteException') {
            $line -replace '\?[^\s"]+', '?[redacted]'
        }
    }
if ($LASTEXITCODE) { throw 'SAM Local exited with an error' }
