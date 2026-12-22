# 뭉치 설치: 바탕화면 뭉치 + Claude 입력창 위 뭉치(모드)
# zip설치\설치하기.cmd를 더블클릭하거나 설치 프로그램(Munchi-Setup.exe)이 실행하면 이 스크립트가 실행돼요.
param(
    [string]$Root = $env:USERPROFILE,  # 설치할 사용자 폴더
    [switch]$NoTask,                   # 시험용: 자동 실행 등록과 실행을 건너뜀
    [switch]$NoClaude,                 # 시험용: Claude가 없는 컴퓨터처럼 설치
    # 설치 프로그램(뭉치-설치.exe)이 고른 것들
    [string]$Skin = '',                # 처음 같이 지낼 친구 (예: 고양이)
    [string]$AI = '',                  # 더블클릭하면 열 AI: claude, chatgpt, gemini, copilot, custom, none
    [string]$AICustom = '',            # AI가 custom일 때 열 주소나 프로그램
    [switch]$NoAutostart,              # 로그인할 때 자동으로 켜지 않기
    [switch]$NoShortcut,               # 바탕화면 아이콘 만들지 않기
    [switch]$NoClaudeMod,              # Claude 입력창 뭉치 설치하지 않기
    [switch]$NoUpdate,                 # 자동 업데이트 끄기
    [switch]$NoStart,                  # 설치 프로그램이 마지막 화면에서 켜요: 여기서는 켜지 않기
    [switch]$CheckPythonDownload,      # 시험용: winget이 없을 때 python.org에서 받을 주소만 확인
    [switch]$FromSetup                 # 설치 프로그램이 실행함: 진행 단계를 STEP 줄로 알려요
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
# 펫 파일(desktop, mod)이 있는 곳: 설치 프로그램 안에서는 같은 폴더, 저장소에서는 한 칸 위(setup의 부모)
$src = if (Test-Path (Join-Path $here 'desktop')) { $here } else { Split-Path -Parent $here }
$claudeDir = Join-Path $Root '.claude'
$modDir = Join-Path $claudeDir 'mods\pixel-pet'
$petDir = Join-Path $claudeDir 'pixel-pet'
$taskName = '뭉치'
$updating = Test-Path (Join-Path $petDir 'desktop_pet.pyw')
# Claude(데스크톱 앱이나 Claude Code)가 있을 때만 입력창 뭉치(모드)를 설치해요
$hasClaude = (-not $NoClaude) -and (-not $NoClaudeMod) -and ((Test-Path "$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc") -or
    (Test-Path "$env:LOCALAPPDATA\AnthropicClaude") -or
    [bool](Get-Command claude -ErrorAction SilentlyContinue) -or
    (Test-Path (Join-Path $claudeDir 'settings.json')) -or (Test-Path $modDir))

function Say($text) { Write-Host "  $text" }
function Step($n, $text) { if ($FromSetup) { Write-Output "STEP $n $text" } }
$testing = $Root -ne $env:USERPROFILE  # 시험 폴더에 설치할 때는 바탕화면·앱 목록을 건드리지 않아요
Write-Host ''
if ($updating) { Write-Host '뭉치를 새 버전으로 업데이트할게요. (고른 스킨과 설정은 그대로예요)' -ForegroundColor Yellow }
else { Write-Host '뭉치를 설치할게요.' -ForegroundColor Yellow }
Write-Host ''

Step 1 '짐 풀기'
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
# winget이 없거나 실패하면: python.org에서 공식 설치 파일을 받아서 이 사용자에게만 조용히 설치해요
function Get-PythonInstallerUrl {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12  # 오래된 Windows도 python.org에 닿게
    $global:ProgressPreference = 'SilentlyContinue'  # 진행 표시를 끄면 받기가 훨씬 빨라요
    $arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'amd64' }
    $index = (Invoke-WebRequest 'https://www.python.org/ftp/python/' -UseBasicParsing).Content
    $versions = [regex]::Matches($index, 'href="(3\.(13|14)\.\d+)/"') | ForEach-Object { $_.Groups[1].Value } |
        Sort-Object { [version]$_ } -Descending
    foreach ($v in $versions) {  # the newest one that still has a Windows installer (old ones get source-only fixes)
        $url = "https://www.python.org/ftp/python/$v/python-$v-$arch.exe"
        try { $r = Invoke-WebRequest $url -Method Head -UseBasicParsing; if ($r.StatusCode -eq 200) { return $url } } catch { }
    }
    return $null
}
function Install-PythonDirect {
    $url = Get-PythonInstallerUrl
    if (-not $url) { return $false }
    $file = Join-Path $env:TEMP ([IO.Path]::GetFileName($url))
    Say "python.org에서 받는 중: $url"
    Invoke-WebRequest $url -OutFile $file -UseBasicParsing
    $sig = Get-AuthenticodeSignature $file  # 진짜 Python 재단 서명인지 확인하고 실행해요
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
        Remove-Item $file -Force -ErrorAction SilentlyContinue
        Write-Host '  받은 Python 설치 파일의 서명이 맞지 않아서 실행하지 않았어요.' -ForegroundColor Red
        return $false
    }
    $p = Start-Process $file -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_test=0', 'Include_launcher=0', 'Include_tcltk=1' -Wait -PassThru
    Remove-Item $file -Force -ErrorAction SilentlyContinue
    return $p.ExitCode -eq 0
}
if ($CheckPythonDownload) { Get-PythonInstallerUrl; exit 0 }  # 시험용: 받을 주소만 보여 줘요

$python = Find-Python
if (-not $python) {
    Step 1 'Python 설치 중 (1~3분)'
    Say 'Python이 없어서 설치하는 중이에요. 1~3분 걸려요...'
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
        $python = Find-Python
    }
    if (-not $python) {
        try { if (Install-PythonDirect) { $python = Find-Python } } catch { Say "python.org에서 받지 못했어요: $($_.Exception.Message)" }
    }
    if (-not $python) {
        Write-Host '  Python 설치가 끝나지 않았어요.' -ForegroundColor Red
        Say '인터넷 연결을 확인하고 한 번 더 실행해 주세요. 그래도 안 되면 https://www.python.org/downloads/ 에서 직접 설치해 주세요.'
        exit 1
    }
}
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { $pythonw = $python }
Say "Python: $pythonw"
if ($FromSetup) { Write-Output "PYTHONW $pythonw" }

# 2. 파일 복사 (기존 설정과 상태 파일은 그대로 둬요)
Step 2 '친구들 데려오기'
New-Item -ItemType Directory -Force $petDir | Out-Null
Copy-Item (Join-Path $src 'desktop\*') $petDir -Recurse -Force
Get-ChildItem (Join-Path $petDir 'skins') -File | Where-Object { $_.Name -match '^(도넛|버거|식빵|데빌|개구리)([@_].*)?\.(png|json)$' } |
    Remove-Item -Force  # 이제 없는 친구들의 그림: 예전 뭉치 위에 다시 설치해도 목록에 남지 않게
Copy-Item (Join-Path $here 'uninstall.ps1') $petDir -Force  # 앱 목록의 "제거"가 이걸 실행해요
Say "바탕화면 뭉치: $petDir"

# 설치 프로그램에서 고른 것: 펫 설정에 넣어요 (다른 설정은 그대로)
$petSettings = Join-Path $petDir 'settings.json'
$ps = $null
if (Test-Path $petSettings) { try { $ps = [IO.File]::ReadAllText($petSettings) | ConvertFrom-Json } catch { $ps = $null } }
if (-not $ps) { $ps = New-Object PSObject }
function Set-Pet($key, $value) {
    if ($ps.PSObject.Properties[$key]) { $ps.$key = $value } else { $ps | Add-Member -NotePropertyName $key -NotePropertyValue $value }
}
$changed = $false
if ($Skin -and (Test-Path (Join-Path $petDir "skins\$Skin.png"))) { Set-Pet 'skin' "$Skin.png"; $changed = $true }
if ($AI) { Set-Pet 'ai' $AI; $changed = $true }
if ($AICustom) { Set-Pet 'ai_custom' $AICustom; $changed = $true }
if ($FromSetup) { Set-Pet 'auto_update' (-not $NoUpdate); $changed = $true }
if ($changed) { [IO.File]::WriteAllText($petSettings, ($ps | ConvertTo-Json -Depth 32), (New-Object Text.UTF8Encoding $false)) }
Step 3 '집 꾸미기'
if ($hasClaude) {
Step 4 'Claude 입력창에 자리 만들기'
New-Item -ItemType Directory -Force $modDir | Out-Null
# 예전 버전에만 있던 파일 정리
Remove-Item (Join-Path $modDir 'hooks\bear.ts') -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $src 'mod\pixel-pet\*') $modDir -Recurse -Force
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
    if ($NoClaudeMod) { Say 'Claude 입력창 뭉치(모드)는 고르지 않아서 건너뛰었어요.' }
    else {
        Say 'Claude가 없어서 입력창 뭉치(모드)는 건너뛰었어요. 바탕화면 뭉치만 설치해요.'
        Say '(뭉치를 더블클릭하면 말 걸기 칸이 열려요)'
    }
}

# 바탕화면 아이콘과 Windows 앱 목록(설정 → 앱 → 제거)
$script = Join-Path $petDir 'desktop_pet.pyw'
if ($FromSetup -and -not $testing) {
    $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) '뭉치.lnk'
    if ($NoShortcut) { Remove-Item $lnk -Force -ErrorAction SilentlyContinue }
    else {
        $sh = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
        $sh.TargetPath = $pythonw; $sh.Arguments = "`"$script`""; $sh.WorkingDirectory = $petDir
        $sh.IconLocation = (Join-Path $petDir 'bear.ico'); $sh.Description = '뭉치 불러오기'
        $sh.Save()
        Say "바탕화면 아이콘: $lnk"
    }
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Munchi'
    New-Item -Path $key -Force | Out-Null
    $version = ((Get-Content (Join-Path $petDir 'desktop_pet.pyw') -Encoding UTF8 | Select-String '^VERSION = "(.*)"' | Select-Object -First 1).Matches.Groups[1].Value)
    $values = @{ DisplayName = '뭉치'; DisplayVersion = $version; Publisher = 'zulu003'; DisplayIcon = (Join-Path $petDir 'bear.ico');
        UninstallString = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $petDir 'uninstall.ps1')`"";
        InstallLocation = $petDir; URLInfoAbout = 'https://github.com/zulu003/munchi' }
    foreach ($k in $values.Keys) { Set-ItemProperty -Path $key -Name $k -Value $values[$k] }
    Set-ItemProperty -Path $key -Name NoModify -Value 1 -Type DWord
    Set-ItemProperty -Path $key -Name NoRepair -Value 1 -Type DWord
}

if ($NoTask) { Write-Host ''; Say '(시험 모드: 자동 실행 등록은 건너뛰었어요)'; Step 9 '끝'; exit 0 }

# 4. 로그인할 때 바탕화면 뭉치가 켜지도록 등록하고 지금 켜기
$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $petDir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
# 예전 이름으로 등록된 자동 실행은 지워요
if (Get-ScheduledTask -TaskName '뭉치 곰돌이 펫' -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName '뭉치 곰돌이 펫' -Confirm:$false
}
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $set -Force `
    -Description '바탕화면 뭉치를 로그인할 때 켭니다' | Out-Null
if ($NoAutostart) { Disable-ScheduledTask -TaskName $taskName | Out-Null; Say '로그인할 때 자동 실행은 꺼 뒀어요' }
else { Say "로그인할 때 자동 실행: 작업 스케줄러 '$taskName'" }

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
    Where-Object { $_.CommandLine -like '*desktop_pet*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep -Milliseconds 500
if ($NoStart) { }
elseif ($NoAutostart) { Start-Process -FilePath $pythonw -ArgumentList "`"$script`"" -WorkingDirectory $petDir }
else { Start-ScheduledTask -TaskName $taskName }
Step 9 '끝'

Write-Host ''
if ($updating) {
    Write-Host '업데이트 끝! 새 뭉치가 화면 위에서 떨어질 거예요.' -ForegroundColor Green
    if ($hasClaude) { Say 'Claude 입력창 위 뭉치는 Claude를 다시 켜거나 새 대화를 열면 새 버전이 나와요.' }
} else {
    Write-Host '설치 끝! 뭉치가 화면 위에서 떨어질 거예요.' -ForegroundColor Green
    if ($hasClaude) { Say 'Claude 입력창 위 뭉치는 Code·Cowork 칸에서 새로 연 대화부터 나와요.' }
}
Write-Host ''
