"""Wrap the existing desktop distribution without a second copy of the engine."""
import shutil
import stat
import subprocess
import tempfile
import tomllib
from pathlib import Path


def build():
    if subprocess.check_output(['dpkg', '--print-architecture'], text=True).strip() != 'amd64':
        raise SystemExit('Build on Debian amd64')
    project = tomllib.loads(Path('pyproject.toml').read_text())['project']
    author = project['authors'][0]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'papeleo'
        base = root / 'opt/papeleo'
        shutil.copytree('dist/Papeleo', base, symlinks=True)
        commands = root / 'usr/bin'
        commands.mkdir(parents=True)
        for command, binary in [('papeleo-cli', 'papeleo-cli'), ('papeleo-desktop', 'Papeleo')]:
            if not (base / binary).is_file():
                raise SystemExit(f'Missing executable {binary}')
            (commands / command).symlink_to('/opt/papeleo/' + binary)
        applications = root / 'usr/share/applications'
        applications.mkdir(parents=True)
        shutil.copy('packaging/papeleo.desktop', applications)
        icons = root / 'usr/share/icons/hicolor/scalable/apps'
        icons.mkdir(parents=True)
        shutil.copyfile('docs/logo.svg', icons / 'papeleo.svg')
        docs = root / 'usr/share/doc/papeleo'
        docs.mkdir(parents=True)
        shutil.copyfile(base / '_internal/static/licenses.txt', docs / 'copyright')
        size = subprocess.check_output(['du', '-sk', root], text=True).split()[0]
        (root / 'DEBIAN').mkdir()
        (root / 'DEBIAN/control').write_text(f"""Package: papeleo
Version: {project['version']}
Architecture: amd64
Maintainer: {author['name']} <{author['email']}>
Section: graphics
Priority: optional
Installed-Size: {size}
Depends: libc6 (>= 2.36), xdg-utils
Suggests: www-browser, libreoffice-writer, tesseract-ocr, tesseract-ocr-eng
Homepage: https://github.com/santiagoflores97/papeleo
Description: Local PDF tools for desktop and automation
 Organize, edit and convert documents in a local browser or with
 the command line, JSON batches and the stdio MCP server.
""")
        # A restrictive build umask must not make the app root-only.
        for path in [root, *root.rglob('*')]:
            if path.is_symlink():
                continue
            executable = path.is_dir() or path.stat().st_mode & stat.S_IXUSR
            path.chmod(0o755 if executable else 0o644)
        subprocess.run(['dpkg-deb', '--root-owner-group', '-Zxz', '-z3', '--build',
                        root, 'dist/Papeleo-Debian-amd64.deb'], check=True)


if __name__ == '__main__':
    build()
