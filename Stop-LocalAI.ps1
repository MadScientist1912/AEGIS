$ErrorActionPreference = 'Stop'
$state = Join-Path $PSScriptRoot 'var\ollama-runtime.json'
if (!(Test-Path -LiteralPath $state)) { Write-Output 'No project-owned Ollama process recorded.'; return }
$saved = Get-Content -LiteralPath $state -Raw | ConvertFrom-Json
$process = Get-Process -Id $saved.pid -ErrorAction SilentlyContinue
if ($process) {
    if ($process.Path -ine $saved.executable -or $process.StartTime.ToUniversalTime().ToString('o') -ne $saved.started_at) {
        throw 'Recorded PID no longer matches the project-owned Ollama process.'
    }
    Stop-Process -Id $process.Id
}
Write-Output 'Project-owned Ollama stopped.'
