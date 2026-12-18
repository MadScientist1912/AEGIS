param([switch]$PullModel)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $project '.local\ollama\v0.40.21\ollama.exe'
if (!(Test-Path -LiteralPath $runtime)) { throw 'Install the verified portable Ollama runtime first; see docs/LOCAL_AI.md.' }
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_MODELS = Join-Path $project '.local\ollama\models'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_CONTEXT_LENGTH = '4096'
$model = if ($env:AEGIS_OLLAMA_MODEL) { $env:AEGIS_OLLAMA_MODEL } else { 'qwen3:4b' }
$ready = $false
try { $null = Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 2; $ready = $true } catch {}
if (!$ready) {
    $process = Start-Process -FilePath $runtime -ArgumentList 'serve' -WindowStyle Hidden -PassThru `
      -RedirectStandardOutput (Join-Path $PSScriptRoot 'var\ollama.stdout.log') `
      -RedirectStandardError (Join-Path $PSScriptRoot 'var\ollama.stderr.log')
    @{ pid=$process.Id; executable=$runtime; started_at=$process.StartTime.ToUniversalTime().ToString('o') } | ConvertTo-Json | Set-Content (Join-Path $PSScriptRoot 'var\ollama-runtime.json')
    for ($attempt=0; $attempt -lt 30; $attempt++) {
        try { $null = Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 2; $ready=$true; break } catch { Start-Sleep -Milliseconds 500 }
    }
}
if (!$ready) { throw 'Local Ollama did not become ready; inspect var/ollama.stderr.log.' }
if ($PullModel) {
    & $runtime pull $model
    if ($LASTEXITCODE -ne 0) { throw 'Model download failed.' }
}
Write-Output "Local AI endpoint: http://127.0.0.1:11434; selected model: $model"
