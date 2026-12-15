$ErrorActionPreference = 'SilentlyContinue'

$ProjectDir = 'C:\Users\rafih\.gemini\antigravity\scratch\hermes-campus-discord'
$VenvPython = 'C:\Users\rafih\.gemini\antigravity\scratch\hermes-agent\.venv\Scripts\python.exe'
$HermesExe  = 'C:\Users\rafih\.gemini\antigravity\scratch\hermes-agent\.venv\Scripts\hermes.exe'
$StateDir   = Join-Path $env:LOCALAPPDATA 'hermes'
$LogDir     = Join-Path $StateDir 'logs'
$PidFile    = Join-Path $StateDir 'bot_pids.json'

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Get-LiveBotPids {
    if (-not (Test-Path $PidFile)) { return @() }
    try {
        $saved = Get-Content $PidFile -Raw | ConvertFrom-Json
        $alive = @()
        foreach ($p in $saved) {
            if ($p -and (Get-Process -Id ([int]$p) -ErrorAction SilentlyContinue)) {
                $alive += [int]$p
            }
        }
        return $alive
    } catch {
        return @()
    }
}

$livePids = Get-LiveBotPids

if ($livePids.Count -gt 0) {
    Write-Host "Mematikan $($livePids.Count) bot yang sedang aktif..." -ForegroundColor Yellow
    foreach ($pidVal in $livePids) {
        Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    & $VenvPython (Join-Path $ProjectDir 'scripts\bot_status.py') offline
    Write-Host ""
    Write-Host "🔴 SEMUA 4 BOT SEKARANG OFFLINE!" -ForegroundColor Red
} else {
    Write-Host "Menyalakan Ollama + 4 Bot Discord..." -ForegroundColor Cyan

    # Ensure Ollama is running
    try {
        Invoke-RestMethod -Uri 'http://localhost:11434/api/tags' -TimeoutSec 2 | Out-Null
    } catch {
        $ollamaExe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (Test-Path $ollamaExe) {
            Start-Process -FilePath $ollamaExe -ArgumentList 'serve' -WindowStyle Hidden
        } else {
            Start-Process -FilePath 'ollama' -ArgumentList 'serve' -WindowStyle Hidden
        }
        Start-Sleep -Seconds 2
    }

    $env:PYTHONUNBUFFERED = '1'
    $newPids = @()

    $p1 = Start-Process -FilePath $VenvPython -ArgumentList 'bot_core.py' -WorkingDirectory $ProjectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'bot_core.out.log') -RedirectStandardError (Join-Path $LogDir 'bot_core.err.log') -PassThru
    $newPids += $p1.Id

    $p2 = Start-Process -FilePath $VenvPython -ArgumentList 'verify_gundar_bot.py' -WorkingDirectory $ProjectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'verify_bot.out.log') -RedirectStandardError (Join-Path $LogDir 'verify_bot.err.log') -PassThru
    $newPids += $p2.Id

    $p3 = Start-Process -FilePath $VenvPython -ArgumentList 'praison_task_bot.py' -WorkingDirectory $ProjectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'praison_bot.out.log') -RedirectStandardError (Join-Path $LogDir 'praison_bot.err.log') -PassThru
    $newPids += $p3.Id

    $p4 = Start-Process -FilePath $HermesExe -ArgumentList 'gateway' -WorkingDirectory $ProjectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'hermes_gw.out.log') -RedirectStandardError (Join-Path $LogDir 'hermes_gw.err.log') -PassThru
    $newPids += $p4.Id

    $newPids | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

    Write-Host ""
    Write-Host "🟢 SEMUA 4 BOT SEKARANG ONLINE!" -ForegroundColor Green
    Write-Host "   - Bot Gunadarma (PID $($p1.Id))"
    Write-Host "   - Gundar Verif  (PID $($p2.Id))"
    Write-Host "   - PraisonAI     (PID $($p3.Id))"
    Write-Host "   - Hermes AI     (PID $($p4.Id))"
}
