@echo off
cd /d "%~dp0"
if exist "..\.venv\Scripts\python.exe" (
  "..\.venv\Scripts\python.exe" demo.py --open
) else (
  python demo.py --open
)
pause
