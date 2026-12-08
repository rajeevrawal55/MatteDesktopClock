@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Matte Desktop Clock - Build and Install

echo ============================================================
echo       MATTE DESKTOP CLOCK - WINDOWS BUILD AND INSTALL
echo ============================================================
echo.

REM Select the Windows Python launcher when available.
where py >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python 3 was not found.
        echo Install Python 3 from https://www.python.org/downloads/windows/
        echo During setup, enable the option to add Python to PATH.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=python"
)

echo Checking Python, Tkinter and Windows sound support...
%PYTHON_CMD% -c "import sys, tkinter, winsound; print('Python:', sys.version.split()[0])"
if errorlevel 1 (
    echo.
    echo ERROR: Python, Tkinter, or Windows winsound support is missing.
    echo Run this installer on Windows with a standard Python 3 installation.
    pause
    exit /b 1
)

echo.
echo Checking pip...
%PYTHON_CMD% -m pip --version >nul 2>&1
if errorlevel 1 (
    %PYTHON_CMD% -m ensurepip --upgrade
    if errorlevel 1 (
        echo ERROR: pip could not be enabled for this Python installation.
        pause
        exit /b 1
    )
)

echo.
echo Installing or updating PyInstaller...
%PYTHON_CMD% -m pip install --user --upgrade pyinstaller
if errorlevel 1 (
    echo Retrying PyInstaller installation without --user...
    %PYTHON_CMD% -m pip install --upgrade pyinstaller
    if errorlevel 1 (
        echo ERROR: PyInstaller installation failed.
        pause
        exit /b 1
    )
)

echo.
echo Building the standalone EXE...
%PYTHON_CMD% "%~dp0build_exe.py"
if errorlevel 1 (
    echo.
    echo ERROR: Windows EXE build failed. Check the build output above.
    pause
    exit /b 1
)

echo.
echo Installing Matte Desktop Clock and creating shortcuts...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -SourceExe "%~dp0dist\MatteClock.exe"
if errorlevel 1 (
    echo.
    echo ERROR: EXE was built, but installation or shortcut creation failed.
    pause
    exit /b 1
)

echo.
echo SUCCESS: Matte Desktop Clock has been built and installed.
pause
exit /b 0
