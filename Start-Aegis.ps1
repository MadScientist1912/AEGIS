param([switch]$Build)
$ErrorActionPreference = 'Stop'
$aegisRoot = $PSScriptRoot
$projectRoot = Split-Path -Parent $aegisRoot
$python = Join-Path $aegisRoot '.venv\Scripts\python.exe'
$node = Join-Path $projectRoot '.local\node-tools\node.exe'
if (!(Test-Path -LiteralPath $node)) { $node = (Get-Command node -ErrorAction Stop).Source }
$next = Join-Path $aegisRoot 'apps\web\node_modules\next\dist\bin\next'
$statePath = Join-Path $aegisRoot 'var\runtime.json'
New-Item -ItemType Directory -Force -Path (Join-Path $aegisRoot 'var') | Out-Null
if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $next)) {
    throw 'Install the dependencies described in README.md first.'
}
if ($Build -or !(Test-Path -LiteralPath (Join-Path $aegisRoot 'apps\web\.next\BUILD_ID'))) {
    Push-Location (Join-Path $aegisRoot 'apps\web')
    try {
        & $node $next build
        if ($LASTEXITCODE -ne 0) { throw 'Web build failed.' }
    } finally { Pop-Location }
}
foreach ($port in @(8765,3140)) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use. Stop the existing AEGIS instance before starting another."
    }
}
$api = Start-Process -FilePath $python -ArgumentList @('-m','aegis.cli','serve','--port','8765') `
    -WorkingDirectory $aegisRoot -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $aegisRoot 'var\api.log') -RedirectStandardError (Join-Path $aegisRoot 'var\api-error.log')
$web = Start-Process -FilePath $node -ArgumentList @(('"'+$next+'"'),'start','--hostname','127.0.0.1','--port','3140') `
    -WorkingDirectory (Join-Path $aegisRoot 'apps\web') -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $aegisRoot 'var\web.log') -RedirectStandardError (Join-Path $aegisRoot 'var\web-error.log')
@{ api_pid=$api.Id; web_pid=$web.Id; root=$aegisRoot; started_at=[DateTimeOffset]::UtcNow.ToString('o') } |
    ConvertTo-Json | Set-Content -LiteralPath $statePath
$ready=$false
for ($attempt=0; $attempt -lt 30; $attempt++) {
    try {
        $health=Invoke-RestMethod -Uri 'http://127.0.0.1:8765/v1/health' -TimeoutSec 2
        $webStatus=(Invoke-WebRequest -Uri 'http://127.0.0.1:3140' -TimeoutSec 2).StatusCode
        if ($health.status -eq 'ok' -and $webStatus -eq 200) { $ready=$true; break }
    } catch { Start-Sleep -Milliseconds 500 }
}
if (!$ready) { throw 'Services did not become ready. Inspect var/api-error.log and var/web-error.log.' }
Write-Output 'AEGIS is ready: http://127.0.0.1:3140'
Write-Output 'API: http://127.0.0.1:8765/docs'
Write-Output 'Stop with .\Stop-Aegis.ps1'
