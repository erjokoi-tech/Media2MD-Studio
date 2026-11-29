@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "windows_gui.py"
) else if exist ".venv\Scripts\python.exe" (
    start "" ".venv\Scripts\python.exe" "windows_gui.py"
) else (
    echo Chua cai dat moi truong! Hay chay CaiDat_Windows.bat truoc.
    pause
)
