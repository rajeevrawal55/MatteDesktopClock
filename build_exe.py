"""Build MatteClock.exe using the current Windows Python environment."""
from pathlib import Path
import sys

try:
    import PyInstaller.__main__
except ImportError:
    print("PyInstaller is not installed. Run BUILD_AND_INSTALL.bat first.")
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "matte_clock.py"
DIST = ROOT / "dist"
WORK = ROOT / "build"

if not SOURCE.is_file():
    print(f"Source file not found: {SOURCE}")
    raise SystemExit(2)

# PyInstaller's script path is deliberately the final positional argument.
# This avoids the earlier 'required: scriptname' failure caused by omitting it.
args = [
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--name=MatteClock",
    f"--distpath={DIST}",
    f"--workpath={WORK}",
    f"--specpath={ROOT}",
    "--hidden-import=winsound",
    str(SOURCE.resolve()),
]

print("Building MatteClock.exe from:", SOURCE)
print("PyInstaller arguments:")
for item in args:
    print("  ", item)

try:
    PyInstaller.__main__.run(args)
except SystemExit as exc:
    code = exc.code if isinstance(exc.code, int) else 1
    if code:
        raise SystemExit(code)

EXE = DIST / "MatteClock.exe"
if not EXE.is_file() or EXE.stat().st_size == 0:
    print("Build did not produce dist\\MatteClock.exe")
    raise SystemExit(1)

print(f"\nBuild successful: {EXE}")
print(f"Size: {EXE.stat().st_size:,} bytes")
