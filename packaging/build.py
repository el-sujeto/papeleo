"""Build on each target OS with Python 3.12 and PyInstaller."""
import sys
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

build = Path('build')
build.mkdir(exist_ok=True)
icon = Image.new('RGBA', (1024, 1024))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((62,62,962,962), radius=194, fill='#fffaf6')
for y in (0, 216, 432):
    points = [(150,300),(512,130),(874,300),(512,470)]
    if y:
        points = [(150,300),(274,242),(512,354),(750,242),(874,300),(512,470)]
    draw.polygon([(x,v+y) for x,v in points], fill='#ff6338')
options = []
if sys.platform in ('darwin','win32'):
    path = build / ('paperwork.icns' if sys.platform == 'darwin' else 'paperwork.ico')
    icon.save(path)
    options = ['--icon', str(path)]
if sys.platform == 'darwin':
    options += ['--osx-bundle-identifier','com.santiagoflores97.paperwork']
subprocess.run([
    sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed',
    '--name', 'Paperwork', '--add-data', 'static:static',
    '--add-data', 'core/PaperworkCore.js:core', '--collect-data', 'docx',
    '--collect-data', 'pymupdf', '--recursive-copy-metadata', 'pdf2docx',
    '--recursive-copy-metadata', 'Flask', '--copy-metadata', 'Pillow',
    *options, 'desktop.py'
],check=True)
