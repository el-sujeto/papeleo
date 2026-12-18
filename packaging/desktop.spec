import os
import sys
from PyInstaller.utils.hooks import collect_data_files, copy_metadata

# A single analysis keeps the native libraries and shared workflow in one place.
root = os.path.dirname(SPECPATH)
assets = [(os.path.join(root, 'static'), 'static'),
          (os.path.join(root, 'core', 'PaperworkCore.js'), 'core')]
for package in ('docx', 'pymupdf'):
    assets += collect_data_files(package)
for package in ('pdf2docx', 'Flask', 'mcp', 'Pillow'):
    assets += copy_metadata(package, recursive=True)
a = Analysis([os.path.join(root, 'desktop.py'), os.path.join(SPECPATH, 'console.py')],
             pathex=[root], datas=assets, hiddenimports=['anyio._backends._asyncio'])
pyz = PYZ(a.pure)
hooks = a.scripts[:-2]
assert [s[0] for s in a.scripts[-2:]] == ['desktop', 'console']
icon = os.path.join(root, 'build', 'paperwork.ico') if sys.platform == 'win32' else None
gui = EXE(pyz, hooks + [a.scripts[-2]], [], name='Paperwork', console=False,
          exclude_binaries=True, icon=icon, upx=False)
cli = EXE(pyz, hooks + [a.scripts[-1]], [], name='paperwork-cli', console=True,
          exclude_binaries=True, icon=icon, upx=False)
dist = COLLECT(gui, cli, a.binaries, a.datas, name='Paperwork', upx=False)
if sys.platform == 'darwin':
    app = BUNDLE(dist, name='Paperwork.app', icon=os.path.join(root, 'build', 'paperwork.icns'),
                 bundle_identifier='com.santiagoflores97.paperwork', version='0.2.0',
                 info_plist={'CFBundleExecutable': 'Paperwork', 'LSBackgroundOnly': False,
                             'NSHumanReadableCopyright': 'Made by el sujeto'})
