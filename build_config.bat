@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYCMD="
where py >nul 2>&1
if not errorlevel 1 set "PYCMD=py -3"
if not defined PYCMD (
  where python >nul 2>&1
  if not errorlevel 1 set "PYCMD=python"
)
if not defined PYCMD (
  echo [ERROR] Python 3 not found. Install Python 3.8+ from https://www.python.org/
  echo         and make sure "py" or "python" is on PATH.
  pause
  exit /b 1
)
%PYCMD% build_config.py %*
if errorlevel 1 (
  echo.
  echo BUILD FAILED - see the message above.
  pause
  exit /b 1
)
echo.
echo Build OK. Restart the game, then open the generals list once.
pause
