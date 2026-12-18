"""Locate optional converters, including when launched from Finder."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def converter(name):
    exe = shutil.which(name)
    if exe:
        return exe
    if sys.platform == 'darwin':
        paths = [Path('/opt/homebrew/bin') / name, Path('/usr/local/bin') / name]
        if name == 'soffice':
            paths.insert(0, Path('/Applications/LibreOffice.app/Contents/MacOS/soffice'))
    elif sys.platform == 'win32':
        relative = 'LibreOffice/program/soffice.exe' if name == 'soffice' else 'Tesseract-OCR/tesseract.exe'
        paths = [Path(os.environ[key]) / relative for key in ('ProgramFiles','ProgramFiles(x86)') if key in os.environ]
    else:
        paths = []
    return next((str(p) for p in paths if p.is_file()), None)


def convert(args, **options):
    # External executables must load their own DLLs, not PyInstaller's.
    frozen_windows = sys.platform == 'win32' and getattr(sys, 'frozen', False)
    if frozen_windows:
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
        options['creationflags'] = subprocess.CREATE_NO_WINDOW
    try:
        return subprocess.run(args, **options)
    finally:
        if frozen_windows:
            ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
