<#
    Starts the SilentVoice_AI backend from the project virtualenv.

    Always launching through this script avoids the failure mode where a
    second interpreter (e.g. the system Python, which lacks the project
    dependencies) grabs port 8000 first.

    Usage:
        powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
        powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1 -Background
#>

[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$Background
)

$ErrorActionPreference = 'Stop'

$BackendDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'backend'
$Python = Join-Path $BackendDir '.venv\Scripts\python.exe'

if (-not (Test-Path $Python)) {
    Write-Error "Virtualenv missing at $Python. Create it with: python -m venv backend\.venv; backend\.venv\Scripts\pip install -r backend\requirements.txt"
}

# --- Free the port so a stale process cannot shadow this one -----------------
$listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($procId in ($listeners.OwningProcess | Sort-Object -Unique)) {
    Write-Host "Stopping stale listener on port $Port (PID $procId)"
    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
}
if ($listeners) { Start-Sleep -Seconds 2 }

# --- Allow phones on the same Wi-Fi to reach the backend --------------------
$RuleName = "SilentVoice_AI Backend $Port"
if (-not (Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue)) {
    try {
        New-NetFirewallRule -DisplayName $RuleName -Direction Inbound -Protocol TCP `
            -LocalPort $Port -Action Allow -Profile Any -ErrorAction Stop | Out-Null
        Write-Host "Created firewall rule '$RuleName'"
    } catch {
        Write-Warning "Could not create the firewall rule (needs an Administrator shell)."
        Write-Warning "The APK on your phone may not reach the backend until you run:"
        Write-Warning "  New-NetFirewallRule -DisplayName '$RuleName' -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Any"
    }
}

# --- Report the address the phone should use -------------------------------
$lanIp = (Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
    Select-Object -First 1).IPAddress

Write-Host ""
Write-Host "Backend         : http://127.0.0.1:$Port"
if ($lanIp) { Write-Host "Phone / APK URL : http://${lanIp}:$Port" }
Write-Host ""

$uvicornArgs = @('-m', 'uvicorn', 'server:app', '--host', '0.0.0.0', '--port', "$Port")

if ($Background) {
    $logDir = Join-Path $BackendDir 'logs'
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
    $proc = Start-Process -FilePath $Python -ArgumentList $uvicornArgs `
        -WorkingDirectory $BackendDir `
        -RedirectStandardOutput (Join-Path $logDir 'backend.out.log') `
        -RedirectStandardError (Join-Path $logDir 'backend.err.log') `
        -WindowStyle Hidden -PassThru
    Write-Host "Started in background (PID $($proc.Id)); logs in backend\logs\"
} else {
    Push-Location $BackendDir
    try { & $Python @uvicornArgs } finally { Pop-Location }
}
