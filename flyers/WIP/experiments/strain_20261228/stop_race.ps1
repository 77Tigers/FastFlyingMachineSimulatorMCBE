# stops the loop of compare.sh and the searches that it started, nothing else
Get-CimInstance Win32_Process -Filter "name='bash.exe'" | Where-Object { $_.CommandLine -match 'compare\.sh \d+ \d+ ' } | ForEach-Object { "loop $($_.ProcessId)"; Stop-Process -Id $_.ProcessId -Force }
Get-CimInstance Win32_Process -Filter "name='python.exe'" | Where-Object { $_.CommandLine -match 'breed(_old_tmp)?\.py .*strain_20261228/out/race' } | ForEach-Object { "search $($_.ProcessId)"; taskkill /PID $_.ProcessId /T /F | Out-Null }
