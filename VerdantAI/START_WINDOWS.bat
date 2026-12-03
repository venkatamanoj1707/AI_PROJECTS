@echo off
setlocal
cd /d "%~dp0"
title Verdant AI - Setup and Run
echo.
echo   VERDANT AI - Flask Classification Workspace
echo.
if not exist "app.py" (
  echo ERROR: app.py is missing. Extract the entire ZIP before starting.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 (
    echo ERROR: Install Python 3.11 or newer and make sure Python is available.
    pause
    exit /b 1
  )
)
if not exist ".venv\verdant-installed.txt" (
  echo Installing dependencies. Internet is needed for the first setup.
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo Dependency setup failed. Check your internet connection.
    echo If packages do not support your Python version, use Python 3.12 or 3.13.
    pause
    exit /b 1
  )
  echo Installed>".venv\verdant-installed.txt"
)
echo.
echo Open http://127.0.0.1:5000 after the server starts.
echo Keep this window open. Press Ctrl+C to stop.
echo.
".venv\Scripts\python.exe" app.py
if errorlevel 1 (
  echo.
  echo App stopped with an error. Check the message above.
  pause
)
endlocal
