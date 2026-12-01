@echo off
setlocal EnableDelayedExpansion

echo ========================================================
echo     BUILDING STANDALONE EXECUTABLE (SolarInventory.exe)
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
    echo [INFO] Using Python at: !PY_DIR!
) else (
    echo [ERROR] Python installation could not be detected.
    echo Please make sure Python 3.10+ is installed on this PC.
    pause
    exit /b 1
)

:: 2. Verify Python & PyInstaller
python --version
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python command failed.
    pause
    exit /b 1
)

where pyinstaller >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [INFO] PyInstaller not found. Installing required packages...
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
)

echo.
echo [INFO] Closing any currently running SolarInventory instances...
taskkill /F /IM SolarInventory.exe >nul 2>&1

echo [INFO] Packaging Solar Inventory into standalone Windows .exe...
echo [INFO] Please wait a moment while files are compiled...
echo.

python -m PyInstaller --noconsole --onefile --name "SolarInventory" --add-data "templates;templates" app.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================================
    echo  [BUILD SUCCESSFUL!]
    echo  Your standalone desktop app is ready:
    echo  dist\SolarInventory.exe
    echo.
    echo  You can copy 'SolarInventory.exe' anywhere or make a
    echo  desktop shortcut. It runs standalone without Python!
    echo ========================================================
) else (
    echo.
    echo [BUILD ERROR] An error occurred during executable creation.
)

echo.
pause
