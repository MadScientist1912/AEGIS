$ErrorActionPreference='Stop'
$statePath=Join-Path $PSScriptRoot 'var\runtime.json'
if (!(Test-Path -LiteralPath $statePath)) { Write-Output 'No saved AEGIS runtime.'; return }
$state=Get-Content -LiteralPath $statePath | ConvertFrom-Json
if ($state.root -ne $PSScriptRoot) { throw 'Runtime state belongs to a different directory.' }
foreach ($processId in @($state.api_pid,$state.web_pid)) {
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if (!$process) { continue }
    $isApi=$process.CommandLine -like '*aegis.cli*serve*'
    $isWeb=$process.CommandLine -like ('*'+$PSScriptRoot+'*next*start*')
    $savedStart=[DateTimeOffset]::Parse($state.started_at)
    if ((!$isApi -and !$isWeb) -or $process.CreationDate.ToUniversalTime() -lt $savedStart.UtcDateTime.AddSeconds(-5)) {
        throw "Refusing to stop an unrelated or reused process identifier: $processId"
    }
    Stop-Process -Id $processId
}
Remove-Item -LiteralPath $statePath
Write-Output 'AEGIS stopped.'
