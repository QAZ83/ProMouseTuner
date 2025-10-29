@echo off
REM ============================================
REM GPU VRAM Sync - Quick Start (Windows)
REM ============================================

echo.
echo ========================================
echo   GPU VRAM Sync - Quick Start
echo ========================================
echo.

REM Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed!
    echo Please install Python 3.8 or newer from https://www.python.org/
    pause
    exit /b 1
)

echo [1/5] Python detected...
python --version

REM Check if venv exists
if not exist "venv" (
    echo.
    echo [2/5] Creating virtual environment...
    python -m venv venv
) else (
    echo.
    echo [2/5] Virtual environment already exists...
)

REM Activate venv
echo.
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat

REM Install requirements
echo.
echo [4/5] Installing requirements...
echo This may take a few minutes...
pip install -r requirements.txt

REM Check NVIDIA drivers
echo.
echo [5/5] Checking NVIDIA drivers...
nvidia-smi >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] NVIDIA drivers not detected!
    echo Please install NVIDIA drivers from: https://www.nvidia.com/Download/index.aspx
    echo.
    echo The program will run in simulation mode.
    timeout /t 3 >nul
)

REM Done
echo.
echo ========================================
echo   Setup Complete!
echo ========================================
echo.
echo What would you like to do?
echo.
echo 1. Run Main Program (GUI)
echo 2. Run Sync Server (for remote GPU)
echo 3. Start Docker Compose
echo 4. Exit
echo.

set /p choice="Enter your choice (1-4): "

if "%choice%"=="1" (
    echo.
    echo Starting Main Program...
    python gpu_vram_sync_module.py
) else if "%choice%"=="2" (
    echo.
    echo Starting Sync Server...
    set /p port="Enter port (default 9090): "
    if "%port%"=="" set port=9090
    python sync_server.py --port %port%
) else if "%choice%"=="3" (
    echo.
    echo Starting Docker Compose...
    docker-compose up -d
    echo.
    echo Services started!
    echo Grafana: http://localhost:3000 (admin/admin)
    echo Prometheus: http://localhost:9091
    pause
) else (
    echo.
    echo Goodbye!
)

echo.
pause
