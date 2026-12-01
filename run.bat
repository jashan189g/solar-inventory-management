@echo off
setlocal EnableDelayedExpansion

echo ========================================================
echo         SOLAR INVENTORY MANAGEMENT SOFTWARE - PHASE 1
echo ========================================================
echo.

:: 1. Detect Python Directory
set "PY_DIR="
where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    for /f "tokens=*" %%i in ('py -c "import sys, os; print(os.path.dirname(sys.executable))" 2^>nul') do (
        set "PY_DIR=%%i"
    )
)

if not defined PY_DIR (
    if exist "%LOCALAPPDATA%\Programs\Python\Python313" set "PY_DIR=%LOCALAPPDATA%\Programs\Python\Python313"
    if exist "%LOCALAPPDATA%\Programs\Python\Python312" set "PY_DIR=%LOCALAPPDATA%\Programs\Python\Python312"
    if exist "%LOCALAPPDATA%\Programs\Python\Python311" set "PY_DIR=%LOCALAPPDATA%\Programs\Python\Python311"
    if exist "%LOCALAPPDATA%\Programs\Python\Python310" set "PY_DIR=%LOCALAPPDATA%\Programs\Python\Python310"
    if exist "C:\Python313" set "PY_DIR=C:\Python313"
    if exist "C:\Python312" set "PY_DIR=C:\Python312"
    if exist "C:\Python311" set "PY_DIR=C:\Python311"
)

if defined PY_DIR (
    set "PATH=%PY_DIR%;%PY_DIR%\Scripts;!PATH!"
) else (
    echo [ERROR] Python installation could not be detected.
    echo Please make sure Python 3.10+ is installed on this PC.
    pause
    exit /b 1
)

echo [INFO] Starting Solar Inventory Software...
python app.py %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Application exited with error code %ERRORLEVEL%.
    pause
)
