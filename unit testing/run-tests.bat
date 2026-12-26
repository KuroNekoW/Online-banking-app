@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
where dotnet >nul 2>&1 || (echo Install .NET SDK 8 & exit /b 1)
if not exist .venv\Scripts\python.exe (
 where py >nul 2>&1
 if errorlevel 1 (python -m venv .venv) else (py -3.12 -m venv .venv)
 if errorlevel 1 exit /b 1
)
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || exit /b 1
.venv\Scripts\python.exe run.py %*
exit /b %errorlevel%