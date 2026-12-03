@echo off
title Lab 11 Maryam Aboumerhi
cd /d "%~dp0"
echo Building Lab 11 packages, then publishing the GitHub repo.
echo.

set "PY=%LocalAppData%\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0setup_lab11.py"

echo.
echo Exit code: %errorlevel%
echo.
echo If this succeeded, upload this file to Moodle:
echo %USERPROFILE%\OneDrive - American University of Beirut\Desktop\Lab11-Maryam-Aboumerhi-github.txt
echo.
pause
