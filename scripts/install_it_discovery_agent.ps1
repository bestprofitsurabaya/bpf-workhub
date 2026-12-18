<#
.SYNOPSIS
  Pasang agen sapuan jaringan Inventaris IT di PC Windows cabang.

.DESCRIPTION
  Menyalin it_discovery_agent.py, menulis config.json (ACL ketat), membuat
  runner cmd, dan mendaftarkan Scheduled Task harian sebagai SYSTEM.
  Jalankan di PowerShell sebagai Administrator. Token tidak pernah dicetak.

.EXAMPLE
  .\install_it_discovery_agent.ps1 -Branch BDG -Subnets 192.168.10.0/24 `
      -ApiUrl https://bpf.example.id/workhub -TokenFile .\token.txt
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9_-]{2,20}$')]
    [string] $Branch,

    [Parameter(Mandatory = $true)]
    [string] $Subnets,

    [Parameter(Mandatory = $true)]
    [string] $ApiUrl,

    [string] $Token = '',
    [string] $TokenFile = '',
    [string] $InstallDir = 'C:\ProgramData\BPFWorkHub\Discovery',
    [string] $TaskName = 'BPFWorkHub-IT-Discovery',
    [string[]] $TriggerTimes = @('12:05', '20:05'),
    [string] $Python = ''
)

$ErrorActionPreference = 'Stop'

function Test-IsAdmin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return ([Security.Principal.WindowsPrincipal]$id).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Show-PythonHelp {
    Write-Host ''
    Write-Host 'Python 3 tidak terdeteksi (atau versi lebih lama dari 3.8).' -ForegroundColor Red
    Write-Host 'Pasang Python 3 terlebih dahulu, lalu jalankan ulang installer ini:'
    Write-Host '  Opsi 1 (winget):'
    Write-Host '    winget install -e --id Python.Python.3.12 --scope machine'
    Write-Host '  Opsi 2 (unduh manual): https://www.python.org/downloads/windows/'
    Write-Host '    Centang "Add python.exe to PATH" dan "Install for all users".'
    Write-Host 'Verifikasi di PowerShell BARU:'
    Write-Host '    py -3 --version'
    Write-Host 'Bila Python terpasang di folder khusus, jalankan ulang dengan:'
    Write-Host '    -Python "C:\Path\To\python.exe"'
    Write-Host ''
}

function Find-Python3 {
    param([string] $Explicit)
    $candidates = @()
    if ($Explicit) { $candidates += ,@($Explicit, @()) }
    $candidates += ,@('py', @('-3'))
    $candidates += ,@('python', @())
    $candidates += ,@('python3', @())
    foreach ($cand in $candidates) {
        $exe = [string]$cand[0]
        $prefix = @($cand[1])
        $cmd = Get-Command $exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        try {
            $out = & $cmd.Source @prefix --version 2>&1
            if ($LASTEXITCODE -eq 0 -and ("$out" -match 'Python 3\.(\d+)') -and ([int]$Matches[1] -ge 8)) {
                return [pscustomobject]@{
                    Exe = $cmd.Source
                    Prefix = $prefix
                    Version = ("$out").Trim()
                }
            }
        } catch { }
    }
    return $null
}

$py = Find-Python3 -Explicit $Python
if (-not $py) {
    Show-PythonHelp
    exit 2
}
Write-Host "Python terdeteksi: $($py.Version) ($($py.Exe))"

if (-not (Test-IsAdmin)) {
    Write-Host 'Installer harus dijalankan sebagai Administrator (Run as Administrator).' -ForegroundColor Red
    exit 1
}

if ($TokenFile) {
    if (-not (Test-Path -LiteralPath $TokenFile)) {
        throw "Berkas token tidak ditemukan: $TokenFile"
    }
    $Token = (Get-Content -Raw -LiteralPath $TokenFile).Trim()
} elseif (-not $Token) {
    $secure = Read-Host -AsSecureString 'Token agen (IT_DISCOVERY_TOKEN)'
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $Token = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    $Token = $Token.Trim()
}
if (-not $Token) {
    throw 'Token agen kosong. Isi -TokenFile, -Token, atau masukkan saat diminta.'
}

$Branch = $Branch.Trim().ToUpper()
$SubnetList = @($Subnets -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
if ($SubnetList.Count -eq 0) {
    throw 'Subnet kosong. Contoh: -Subnets 192.168.10.0/24'
}
$ApiUrl = $ApiUrl.Trim().TrimEnd('/')
if (-not $ApiUrl) { throw 'ApiUrl kosong.' }

$SourceAgent = Join-Path $PSScriptRoot 'it_discovery_agent.py'
if (-not (Test-Path -LiteralPath $SourceAgent)) {
    throw "Agen tidak ditemukan di sisi installer: $SourceAgent"
}

New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
$AgentPath = Join-Path $InstallDir 'it_discovery_agent.py'
$ConfigPath = Join-Path $InstallDir 'config.json'
$RunnerPath = Join-Path $InstallDir 'run-it-discovery.cmd'
Copy-Item -LiteralPath $SourceAgent -Destination $AgentPath -Force

$config = [ordered]@{
    branch   = $Branch
    subnets  = $SubnetList
    url      = $ApiUrl
    token    = $Token
    workers  = 96
    timeout  = 0.35
}
$configJson = $config | ConvertTo-Json -Depth 4
Set-Content -Path $ConfigPath -Value $configJson -Encoding UTF8

# Batasi config (berisi token) dan folder agen ke SYSTEM + Administrators.
& icacls $InstallDir /inheritance:r /grant:r 'SYSTEM:(OI)(CI)F' 'Administrators:(OI)(CI)F' | Out-Null
& icacls $ConfigPath /inheritance:r /grant:r 'SYSTEM:(F)' 'Administrators:(F)' | Out-Null

$pythonCmd = '"' + $py.Exe + '"'
if ($py.Prefix -and $py.Prefix.Count -gt 0) {
    $pythonCmd += ' ' + ($py.Prefix -join ' ')
}
$runnerLines = @(
    '@echo off',
    'setlocal',
    'cd /d "%~dp0"',
    'echo [%DATE% %TIME%] mulai>>"%~dp0agent.log"',
    ($pythonCmd + ' "%~dp0it_discovery_agent.py" --config "%~dp0config.json" >> "%~dp0agent.log" 2>&1'),
    'set RC=%ERRORLEVEL%',
    'echo [%DATE% %TIME%] selesai rc=%RC%>>"%~dp0agent.log"',
    'exit /b %RC%'
)
Set-Content -Path $RunnerPath -Value ($runnerLines -join "`r`n") -Encoding ASCII

$action = New-ScheduledTaskAction -Execute 'cmd.exe' `
    -Argument ('/c "' + $RunnerPath + '"') -WorkingDirectory $InstallDir
$triggers = @()
foreach ($t in $TriggerTimes) {
    $when = [datetime]::ParseExact($t, 'HH:mm', $null)
    $triggers += New-ScheduledTaskTrigger -Daily -At $when
}
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
try {
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers `
        -Principal $principal -Settings $settings -Force | Out-Null
} catch {
    Write-Warning "Register-ScheduledTask gagal ($_), mencoba schtasks."
    $firstTime = if ($TriggerTimes.Count -gt 0) { $TriggerTimes[0] } else { '12:05' }
    & schtasks /Create /TN $TaskName /SC DAILY /ST $firstTime /RU SYSTEM /RL HIGHEST `
        /TR ('cmd.exe /c "' + $RunnerPath + '"') /F | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Gagal membuat Scheduled Task.' }
}

Write-Host ''
Write-Host 'Agen sapuan jaringan IT terpasang.' -ForegroundColor Green
Write-Host "  Cabang      : $Branch"
Write-Host "  Subnet      : $($SubnetList -join ', ')"
Write-Host "  API URL     : $ApiUrl"
Write-Host "  Folder      : $InstallDir"
Write-Host "  Task        : $TaskName ($($TriggerTimes -join ', '))"
Write-Host "  Log         : $(Join-Path $InstallDir 'agent.log')"
Write-Host ''
Write-Host 'Verifikasi:'
Write-Host "  schtasks /Run /TN `"$TaskName`""
Write-Host "  Get-Content `"$(Join-Path $InstallDir 'agent.log')`" -Tail 30"
Write-Host "  & `"$($py.Exe)`" $($py.Prefix -join ' ') `"$AgentPath`" --config `"$ConfigPath`" --dry-run"
Write-Host 'Hasil sapuan muncul di menu Inventaris IT > Jaringan > Riwayat Sapuan.'
