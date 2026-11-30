@echo off
REM Hands-free NGX data extract. Started by Task Scheduler (task "MSRe NGX Data Extract"):
REM weekdays every 10 minutes from 17:00 to 21:30 London time. The script itself decides
REM whether a run is due (see tools\ngx_extract_local.py), so most starts exit at once.
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
cd /d "%~dp0.."
"C:\Users\odbal\AppData\Local\Python\bin\python.exe" tools\ngx_extract_local.py %*
