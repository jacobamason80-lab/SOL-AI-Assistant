@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto check
where py >nul 2>&1
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if errorlevel 1 goto failed
:check
".venv\Scripts\python.exe" -c "import psutil; assert psutil.__version__=='7.2.2'" >nul 2>&1
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" sol.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo SOL could not start. Check Python 3.10+ and internet access for first setup.
pause
exit /b 1
