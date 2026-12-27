# stop.ps1 PATTERN..: stops the python processes (with their children) whose command line has one of the patterns; never a shell
foreach ($p in $args) { Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*$p*" } | ForEach-Object { taskkill /T /F /PID $_.ProcessId | Out-Null; "stopped $($_.ProcessId)" } }
