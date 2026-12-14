# 뭉치 지우기: zip설치\제거하기.cmd를 더블클릭하거나 앱 목록에서 제거하면 이 스크립트가 실행돼요.
param(
    [string]$Root = $env:USERPROFILE,  # 설치된 사용자 폴더
    [switch]$NoTask,                   # 시험용: 켜져 있는 펫과 자동 실행은 건드리지 않음
    [switch]$KeepSettings,             # 묻지 않고 설정을 바탕화면에 백업
    [switch]$DeleteSettings            # 묻지 않고 설정까지 지움
)
$ErrorActionPreference = 'Stop'
# 다른 폴더(시험 폴더)를 지울 때는 이 컴퓨터의 진짜 뭉치와 자동 실행을 절대 건드리지 않아요
if ($Root -ne $env:USERPROFILE) { $NoTask = [switch]$true }
$claudeDir = Join-Path $Root '.claude'
$modDir = Join-Path $claudeDir 'mods\pixel-pet'
$petDir = Join-Path $claudeDir 'pixel-pet'
$taskName = '뭉치'
function Say($text) { Write-Host "  $text" }

Write-Host ''
Write-Host '뭉치를 지울게요.' -ForegroundColor Yellow
Write-Host ''
if (-not (Test-Path $petDir) -and -not (Test-Path $modDir)) {
    Say '설치된 뭉치가 없어요.'
    exit 0
}

# 1. 켜져 있는 뭉치 끄기, 로그인할 때 자동 실행 해제
if (-not $NoTask) {
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
        Where-Object { $_.CommandLine -like '*desktop_pet*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    foreach ($name in @($taskName, '뭉치 곰돌이 펫')) {  # the second: its name before 1.0.2
        if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $name -Confirm:$false
            Say "자동 실행을 껐어요: 작업 스케줄러 '$name'"
        }
    }
    Start-Sleep -Milliseconds 500
}

# 2. 할 일·알림·바로가기 같은 설정: 지울지, 바탕화면에 남길지
$settings = Join-Path $petDir 'settings.json'
if (Test-Path $settings) {
    if ($DeleteSettings) { $keep = $false }
    elseif ($KeepSettings) { $keep = $true }
    else {
        Write-Host ''
        $answer = Read-Host '  할 일·알림·바로가기 같은 설정을 바탕화면에 남겨 둘까요? 다시 설치하면 "설정 불러오기"로 되살릴 수 있어요 (Y/N, 그냥 Enter는 Y)'
        $keep = -not ($answer -match '^\s*[nNㄴ]')
    }
    if ($keep) {
        $desktop = [Environment]::GetFolderPath('Desktop')
        if ($Root -ne $env:USERPROFILE) { $desktop = $Root }  # 시험할 때는 시험 폴더에
        $backup = Join-Path $desktop ("뭉치-설정-백업-{0}.json" -f (Get-Date -Format 'yyyyMMdd'))
        Copy-Item $settings $backup -Force
        Say "설정을 남겨 뒀어요: $backup"
    }
}

# 3. Claude 설정에서 입력창 뭉치(모드) 등록 빼기 (다른 설정은 그대로)
$claudeSettings = Join-Path $claudeDir 'settings.json'
if (Test-Path $claudeSettings) {
    $raw = [IO.File]::ReadAllText($claudeSettings)
    if ($raw.Trim()) {
        $obj = $raw | ConvertFrom-Json
        $env_ = $obj.PSObject.Properties['env']
        $dirs = if ($env_) { $env_.Value.PSObject.Properties['CLAUDE_CODE_PLUGIN_DIRS'] } else { $null }
        if ($dirs) {
            $modPath = $modDir.Replace('\', '/')
            $left = @($dirs.Value -split ';' | Where-Object { $_ -and $_.Replace('\', '/') -ne $modPath })
            if ($left.Count) { $dirs.Value = $left -join ';' }
            else { $env_.Value.PSObject.Properties.Remove('CLAUDE_CODE_PLUGIN_DIRS') }
            if (-not @($env_.Value.PSObject.Properties).Count) { $obj.PSObject.Properties.Remove('env') }
            [IO.File]::WriteAllText($claudeSettings, ($obj | ConvertTo-Json -Depth 32), (New-Object Text.UTF8Encoding $false))
            Say "Claude 설정에서 입력창 뭉치를 뺐어요: $claudeSettings"
        }
    }
}

# 4. 바탕화면 아이콘과 Windows 앱 목록에서 빼기 (설치 프로그램으로 설치했을 때)
if ($Root -eq $env:USERPROFILE) {
    $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) '뭉치.lnk'
    if (Test-Path $lnk) { Remove-Item $lnk -Force; Say "바탕화면 아이콘을 지웠어요" }
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Munchi'
    if (Test-Path $key) { Remove-Item $key -Recurse -Force }
}

# 5. 파일 지우기
foreach ($dir in @($modDir, $petDir)) {
    if (Test-Path $dir) {
        Remove-Item $dir -Recurse -Force
        Say "지웠어요: $dir"
    }
}

Write-Host ''
Write-Host '다 지웠어요. 그동안 함께해 줘서 고마워요!' -ForegroundColor Green
Write-Host ''
if ($MyInvocation.MyCommand.Path -like "$petDir*") { Read-Host '  Enter를 누르면 창이 닫혀요' | Out-Null }  # 앱 목록에서 지웠을 때
