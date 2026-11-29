@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ====================================================
echo   CAI DAT MEDIA2MD STUDIO CHO WINDOWS 10 / 11
echo ====================================================
echo.
where python >nul 2>&1
if errorlevel 1 (
    echo [LOI] May chua cai Python 3.10+. Hay tai tai https://www.python.org/downloads/
    echo Luu y tich chon "Add Python to PATH" khi cai dat!
    pause
    exit /b 1
)

if not exist ".venv" (
    echo ==^> Dang tao moi truong ao .venv...
    python -m venv .venv
)

echo ==^> Dang cai dat thu vien (faster-whisper, yt-dlp, pypdf, pymupdf, ffmpeg)...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements_windows.txt

where tesseract >nul 2>&1
if errorlevel 1 (
    if not exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
        where winget >nul 2>&1
        if not errorlevel 1 (
            echo ==^> Dang cai them Tesseract OCR de doc PDF Scan tieng Viet chuan nhat...
            winget install --id UB-Mannheim.TesseractOCR -e --silent --accept-package-agreements --accept-source-agreements
        )
    )
)

echo ==^> Dang tai goi ngon ngu OCR tieng Viet (vie + eng)...
".venv\Scripts\python.exe" -c "import converter_core as c; c._ensure_cached_tessdata(['vie', 'eng'])"

echo.
echo ==^> CAI DAT HOAN TAT! Hay nhap dup Chay_Media2MD_Studio.bat de mo phan mem.
pause
