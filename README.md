# MatteDesktopClock

An ultra-lightweight, zero-glare **Matte Desktop Clock, Calendar & Alarm** widget for Windows 10/11 built in pure Python `tkinter` with custom crisp 7-segment rendering and High-DPI awareness.

## Features
- **Eye-Care Matte Charcoal UI (`#18191C`):** Zero-glare 7-segment digital clock with steady colon dots and subtle 1px border.
- **5 Brightness Presets + Dimming:** Click `DIM` or hold `Ctrl + Mouse Wheel` to smoothly dim from `100%` down to `18%` Night mode.
- **6 Size Presets + Corner Resize:** Drag the bottom-left grip (`⋰`) or hold `Shift + Mouse Wheel` (`260×195` up to `680×510`, locked 4:3 aspect ratio).
- **Built-In Monthly Calendar (`CAL`):** Clean calendar view with today highlight and month navigation.
- **Daily Alarm (`ALM`):** Set a daily alarm time with Windows chime (`winsound`) and click-to-silence.
- **Live Weather Integration:** Displays current temperature and humidity via Open-Meteo (default configured for Delhi).
- **Persistent Preferences:** Saves window position, size, brightness, always-on-top state, and alarm settings in `%USERPROFILE%\.matte_clock_config.json`.

## Quick Start

### Option 1: Download Ready-to-Run EXE
Download **`MatteClock.exe`** from [Releases](https://github.com/rajeevrawal55/MatteDesktopClock/releases) and double-click to run.

### Option 2: Build & Install From Source
Requires Python 3 (with `tkinter` and `pip`) on Windows 10/11:

```bat
BUILD_AND_INSTALL.bat
```

Or run directly with Python:

```bat
python matte_clock.py
```

## Uninstall
Run `UNINSTALL.bat` (preserves `%USERPROFILE%\.matte_clock_config.json`).

## License
[MIT](LICENSE)
