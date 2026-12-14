Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | ? { $_.CommandLine -like '*desktop_pet*' } | % { Stop-Process -Id $_.ProcessId }
Start-Sleep 1
Start-ScheduledTask -TaskName '뭉치'
Start-Sleep 5
'pid: ' + (Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | ? { $_.CommandLine -like '*desktop_pet*' }).ProcessId
