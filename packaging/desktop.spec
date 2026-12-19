import os
import sys
import tomllib
from PyInstaller.utils.hooks import collect_data_files, copy_metadata

# A single analysis keeps the native libraries and shared workflow in one place.
root = os.path.dirname(SPECPATH)
with open(os.path.join(root, 'pyproject.toml'), 'rb') as metadata:
    project = tomllib.load(metadata)['project']
identity = os.getenv('PAPERWORK_MAC_IDENTITY') if sys.platform == 'darwin' else None
assets = [(os.path.join(root, 'static'), 'static'),
          (os.path.join(root, 'build', 'licenses.txt'), 'static'),
          (os.path.join(root, 'core', 'PaperworkCore.js'), 'core')]
for package in ('docx',):
    assets += collect_data_files(package)
for package in ('Flask', 'mcp', 'Pillow'):
    assets += copy_metadata(package, recursive=True)
a = Analysis([os.path.join(root, 'desktop.py'), os.path.join(SPECPATH, 'console.py')],
             pathex=[root], datas=assets, hiddenimports=['anyio._backends._asyncio'])
# Only built-in PDF fonts are used. Do not ship ReportLab's example fonts.
a.datas = [item for item in a.datas if not item[0].replace('\\', '/').startswith('reportlab/fonts/')]
pyz = PYZ(a.pure)
hooks = a.scripts[:-2]
assert [s[0] for s in a.scripts[-2:]] == ['desktop', 'console']
icon = os.path.join(root, 'build', 'papeleo.ico') if sys.platform == 'win32' else None
def windows_version(name):
    if sys.platform != 'win32':
        return None
    from PyInstaller.utils.win32 import versioninfo as v
    version = project['version']
    parts = tuple(map(int, version.split('.'))) + (0,)
    fields = {'CompanyName': project['authors'][0]['name'], 'FileDescription': name,
              'FileVersion': version, 'ProductName': 'Papeleo', 'ProductVersion': version,
              'OriginalFilename': name + '.exe'}
    strings = v.StringTable('040904B0', [v.StringStruct(k, value) for k, value in fields.items()])
    return v.VSVersionInfo(v.FixedFileInfo(filevers=parts, prodvers=parts),
                           [v.StringFileInfo([strings]), v.VarFileInfo([v.VarStruct('Translation', [1033, 1200])])])


gui = EXE(pyz, hooks + [a.scripts[-2]], [], name='Papeleo', console=False, version=windows_version('Papeleo'),
          exclude_binaries=True, icon=icon, codesign_identity=identity, upx=False)
cli = EXE(pyz, hooks + [a.scripts[-1]], [], name='papeleo-cli', console=True, version=windows_version('papeleo-cli'),
          exclude_binaries=True, icon=icon, codesign_identity=identity, upx=False)
dist = COLLECT(gui, cli, a.binaries, a.datas, name='Papeleo', upx=False)
if sys.platform == 'darwin':
    app = BUNDLE(dist, name='Papeleo.app', icon=os.path.join(root, 'build', 'papeleo.icns'),
                 bundle_identifier='com.santiagoflores97.paperwork', version=project['version'],
                 info_plist={'CFBundleDisplayName': 'Papeleo', 'CFBundleExecutable': 'Papeleo', 'LSBackgroundOnly': False,
                             'NSHumanReadableCopyright': project['authors'][0]['name']})
