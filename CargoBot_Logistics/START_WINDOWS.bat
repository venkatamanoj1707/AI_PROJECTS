@echo off
setlocal
cd /d "%~dp0"
title CargoBot - Robot Logistics Planner
echo.
echo  CargoBot - Robot Logistics Planner
echo  =================================
echo.
where py >nul 2>nul
if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python was not found. Install Python 3.10 or newer and try again.
        pause
        exit /b 1
    )
    set "CB_PYTHON=python"
) else (
    set "CB_PYTHON=py"
)
if not exist ".venv\Scripts\python.exe" (
    echo Creating the project environment...
    %CB_PYTHON% -m venv .venv
    if errorlevel 1 goto failed
)
echo Checking Flask...
".venv\Scripts\python.exe" -c "import flask" >nul 2>nul
if errorlevel 1 (
    echo Installing Flask. Internet is needed only for this first setup.
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
echo Opening CargoBot. Keep this window open while using it.
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo Setup or startup failed. Read the error above and START_HERE.txt.
pause
exit /b 1
