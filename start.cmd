@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto fail
)
.venv\Scripts\python.exe -X utf8 setup_windows.py || goto fail
.venv\Scripts\python.exe -X utf8 main.py || goto fail
exit /b 0
:fail
pause
exit /b 1
