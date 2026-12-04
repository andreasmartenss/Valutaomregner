"""Builds the standalone macOS app: run `python build.py`."""

from pathlib import Path

import PyInstaller.__main__

PROJECT_DIR = Path(__file__).resolve().parent

PyInstaller.__main__.run([
    str(PROJECT_DIR / "app.py"),
    "--name", "Currency Converter",
    "--windowed",
    "--icon", str(PROJECT_DIR / "currency-converter.icns"),
    "--collect-all", "customtkinter",
    "--noconfirm",
    "--clean",
])