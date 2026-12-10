# 뭉치 설치: 바탕화면 뭉치 + Claude 입력창 위 뭉치(모드)
# 설치하기.cmd를 더블클릭하면 이 스크립트가 실행돼요.
param(
    [string]$Root = $env:USERPROFILE,  # 설치할 사용자 폴더
    [switch]$NoTask,                   # 시험용: 자동 실행 등록과 실행을 건너뜀
    [switch]$NoClaude                  # 시험용: Claude가 없는 컴퓨터처럼 설치
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$claudeDir = Join-Path $Root '.claude'
$modDir = Join-Path $claudeDir 'mods\pixel-pet'
$petDir = Join-Path $claudeDir 'pixel-pet'
$taskName = '뭉치'
$updating = Test-Path (Join-Path $petDir 'desktop_pet.pyw')
# Claude(데스크톱 앱이나 Claude Code)가 있을 때만 입력창 뭉치(모드)를 설치해요
$hasClaude = (-not $NoClaude) -and ((Test-Path "$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc") -or
    (Test-Path "$env:LOCALAPPDATA\AnthropicClaude") -or
    [bool](Get-Command claude -ErrorAction SilentlyContinue) -or
    (Test-Path (Join-Path $claudeDir 'settings.json')) -or (Test-Path $modDir))

function Say($text) { Write-Host "  $text" }
Write-Host ''
if ($updating) { Write-Host '뭉치를 새 버전으로 업데이트할게요. (고른 스킨과 설정은 그대로예요)' -ForegroundColor Yellow }
else { Write-Host '뭉치를 설치할게요.' -ForegroundColor Yellow }
Write-Host ''

# 1. Python 찾기 (바탕화면 뭉치에 필요). 없으면 winget으로 설치해요.
function Find-Python {
    $tries = @()
    foreach ($cmd in @('py', 'python')) {
        $c = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($c -and $c.Source -notlike '*\WindowsApps\*') { $tries += $c.Source }
    }
    # 방금 설치해서 PATH에 아직 없을 때를 위한 기본 설치 위치
    $tries += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | ForEach-Object FullName
    $tries += Get-ChildItem "$env:LOCALAPPDATA\Python\pythoncore-3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | ForEach-Object FullName
    foreach ($exe in $tries) {
        try {
            $out = (& $exe -c "import sys, tkinter; print(sys.executable)" 2>$null | Select-Object -Last 1)
            if ($out -and (Test-Path $out) -and $out -notlike '*\WindowsApps\*') { return $out }
        } catch { }
    }
    return $null
}
$python = Find-Python
if (-not $python) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host '  Python이 없고, 자동으로 설치할 winget도 없어요.' -ForegroundColor Red
        Say 'https://www.python.org/downloads/ 에서 Python을 설치한 뒤 다시 실행해 주세요.'
        exit 1
    }
    Say 'Python이 없어서 설치하는 중이에요. 1~3분 걸려요...'
    winget install --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
    $python = Find-Python
    if (-not $python) {
        Write-Host '  Python 설치가 끝나지 않았어요.' -ForegroundColor Red
        Say '설치하기.cmd를 한 번 더 실행해 주세요. 그래도 안 되면 python.org에서 직접 설치해 주세요.'
        exit 1
    }
}
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { $pythonw = $python }
Say "Python: $pythonw"

# 2. 파일 복사 (기존 설정과 상태 파일은 그대로 둬요)
New-Item -ItemType Directory -Force $petDir | Out-Null
Copy-Item (Join-Path $here 'desktop\*') $petDir -Recurse -Force
Say "바탕화면 뭉치: $petDir"
if ($hasClaude) {
New-Item -ItemType Directory -Force $modDir | Out-Null
# 예전 버전에만 있던 파일 정리
Remove-Item (Join-Path $modDir 'hooks\bear.ts') -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $here 'mod\pixel-pet\*') $modDir -Recurse -Force
Say "입력창 뭉치 모드: $modDir"

# 3. 모든 대화에서 모드를 불러오도록 Claude 설정에 등록
$settingsFile = Join-Path $claudeDir 'settings.json'
if (Test-Path $settingsFile) {
    Copy-Item $settingsFile "$settingsFile.before-pixel-pet" -Force
    $raw = [IO.File]::ReadAllText($settingsFile)
    $settings = if ($raw.Trim()) { $raw | ConvertFrom-Json } else { New-Object PSObject }
} else {
    $settings = New-Object PSObject
}
if (-not $settings.PSObject.Properties['env']) {
    $settings | Add-Member -NotePropertyName env -NotePropertyValue (New-Object PSObject)
}
$modPath = $modDir -replace '\\', '/'
$current = $settings.env.PSObject.Properties['CLAUDE_CODE_PLUGIN_DIRS']
if (-not $current) {
    $settings.env | Add-Member -NotePropertyName CLAUDE_CODE_PLUGIN_DIRS -NotePropertyValue $modPath
} elseif (($current.Value -split ';') -notcontains $modPath) {
    $current.Value = "$($current.Value);$modPath"
}
[IO.File]::WriteAllText($settingsFile, ($settings | ConvertTo-Json -Depth 32), (New-Object Text.UTF8Encoding $false))
Say "Claude 설정에 등록: $settingsFile"
} else {
    Say 'Claude가 없어서 입력창 뭉치(모드)는 건너뛰었어요. 바탕화면 뭉치만 설치해요.'
    Say '(뭉치를 더블클릭하면 말 걸기 칸이 열려요)'
}

if ($NoTask) { Write-Host ''; Say '(시험 모드: 자동 실행 등록은 건너뛰었어요)'; exit 0 }

# 4. 로그인할 때 바탕화면 뭉치가 켜지도록 등록하고 지금 켜기
$script = Join-Path $petDir 'desktop_pet.pyw'
$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $petDir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
# 예전 이름으로 등록된 자동 실행은 지워요
if (Get-ScheduledTask -TaskName '뭉치 곰돌이 펫' -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName '뭉치 곰돌이 펫' -Confirm:$false
}
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $set -Force `
    -Description '바탕화면 뭉치를 로그인할 때 켭니다' | Out-Null
Say "로그인할 때 자동 실행: 작업 스케줄러 '$taskName'"

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
    Where-Object { $_.CommandLine -like '*desktop_pet*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep -Milliseconds 500
Start-ScheduledTask -TaskName $taskName

Write-Host ''
if ($updating) {
    Write-Host '업데이트 끝! 새 뭉치가 화면 위에서 떨어질 거예요.' -ForegroundColor Green
    if ($hasClaude) { Say 'Claude 입력창 위 뭉치는 Claude를 다시 켜거나 새 대화를 열면 새 버전이 나와요.' }
} else {
    Write-Host '설치 끝! 뭉치가 화면 위에서 떨어질 거예요.' -ForegroundColor Green
    if ($hasClaude) { Say 'Claude 입력창 위 뭉치는 Code·Cowork 칸에서 새로 연 대화부터 나와요.' }
}
Write-Host ''
