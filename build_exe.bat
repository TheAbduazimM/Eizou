@echo off
cd /d "%~dp0"
if exist "dist" rmdir /S /Q "dist"
".venv\Scripts\pyinstaller.exe" --noconfirm --clean Eizou.spec
if %ERRORLEVEL% NEQ 0 (
    echo Build failed!
    pause
    exit /b %ERRORLEVEL%
)
echo.
echo Build complete (single portable file): dist\Eizou.exe
