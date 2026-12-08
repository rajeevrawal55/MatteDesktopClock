MATTE DESKTOP CLOCK - WINDOWS BUILD AND INSTALL PACKAGE

WHAT THIS PACKAGE BUILDS
- Matte 7-segment desktop clock with steady center colon dots
- Five brightness presets, Ctrl + mouse wheel dimming
- Six size presets, Shift + mouse wheel sizing, and corner-grip resizing
- Calendar view and daily alarm with Windows chime
- Delhi temperature and humidity from Open-Meteo (internet required)
- Saves position, size, brightness, topmost state, and alarm settings

INSTALL
1. Extract the complete ZIP to a normal folder (do not run it inside the ZIP viewer).
2. On Windows 10/11, double-click BUILD_AND_INSTALL.bat.
3. The script checks Python/Tkinter, installs PyInstaller, builds MatteClock.exe,
   installs it under %LOCALAPPDATA%\Programs\Matte Desktop Clock, creates
   Desktop and Start Menu shortcuts, and launches the clock.

REQUIREMENTS
- Windows 10 or Windows 11, 64-bit recommended.
- Python 3 installed with Tkinter and pip. During Python setup, enable Add Python to PATH.
- Internet access is needed for the first PyInstaller installation and weather data.

BUILD DETAILS
- The EXE is built on the Windows computer, not on this Linux build host.
- build_exe.py uses the PyInstaller Python API and explicitly supplies the full
  matte_clock.py script path as the final argument. This prevents the prior
  missing-scriptname PyInstaller error.
- The built EXE is written to the package's dist\MatteClock.exe folder.

UNINSTALL
Run UNINSTALL.bat. The app's settings file is intentionally preserved at:
%USERPROFILE%\.matte_clock_config.json

NOTES
- The application uses winsound and is intended for Windows.
- Weather is for Delhi coordinates as defined in the supplied source guide.
- The clock does not automatically start with Windows; use the shortcuts to launch it.
