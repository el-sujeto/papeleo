"""Generate offline notices for the actual desktop dependency graph at freeze time."""
from importlib.metadata import distribution
from pathlib import Path
import sys
import sysconfig

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def packages():
    pending = [Requirement(r) for path in ('requirements.txt', 'requirements-engine.txt',
                                           'automation/requirements.txt')
               for r in Path(path).read_text().splitlines() if r and not r.startswith(('-', '#'))]
    pending.extend([Requirement('mcp'), Requirement('pyinstaller')])
    seen, graph = set(), {}
    while pending:
        req = pending.pop()
        name = canonicalize_name(req.name)
        if name in {'pymupdf', 'pymupdfb', 'pdf2docx', 'fitz'}:
            raise RuntimeError(f'Disallowed PDF dependency: {name}')
        key = (name, tuple(sorted(req.extras)))
        if key in seen:
            continue
        seen.add(key)
        pkg = distribution(req.name)
        if not req.specifier.contains(pkg.version):
            raise RuntimeError(f'Installed {name} {pkg.version} does not match {req}')
        graph[name] = pkg
        if name == 'pyinstaller':
            continue  # bootloader exception, not the build tool's own dependency tree
        for line in pkg.requires or ():
            dep = Requirement(line)
            if not dep.marker or any(dep.marker.evaluate({'extra': e}) for e in req.extras | {''}):
                pending.append(dep)
    return graph


def notice_text(path):
    try:
        return path.read_text(encoding='utf8')
    except UnicodeDecodeError:
        # PDFium ships the FreeType copyright symbol as a single Latin-1 byte.
        if path.name.lower() != 'freetype.txt':
            raise
        return path.read_text(encoding='latin-1')


def write_notices(output):
    graph = packages()
    lines = ['Papeleo', Path('LICENSE').read_text(encoding='utf8'),
             'Third-party software notices',
             'The following terms apply to the individual components.\n'
             'The PyInstaller bootloader is used under its distribution exception.\n'
             'PDFium is distributed with its dependency notices. The pypdfium2 wrapper is used under Apache 2.0.\n'
             'pypdfium2 copyright 2026 geisserml <geisserml@gmail.com>.\n'
             'Portions of this software are copyright © The FreeType Project (www.freetype.org). '
             'All rights reserved.\n'
             'This software is based in part on the work of the Independent JPEG Group.\n'
             'The unmodified certifi trust store is available in source form at '
             f'https://pypi.org/project/certifi/{graph["certifi"].version}/#files',
             Path('packaging/quickjs-license.txt').read_text(encoding='utf8')]
    candidates = (Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt', Path(sys.base_prefix) / 'LICENSE.txt')
    license_path = next(p for p in candidates if p.exists())
    lines.extend([f'Python {sys.version.split()[0]}', license_path.read_text(encoding='utf8')])
    for name, pkg in sorted(graph.items()):
        entries = [f for f in pkg.files or [] if '..' not in f.parts and
                   ('licenses' in f.parts or f.name.lower().startswith(('license', 'copying', 'notice', 'copyright')))]
        if not entries:
            raise RuntimeError(f'No license files for {name} {pkg.version}. Review its packaging.')
        lines.append(f'{pkg.name} {pkg.version}  https://pypi.org/project/{name}/{pkg.version}/')
        for f in sorted(entries):
            lines.append(str(f) + '\n' + notice_text(f.locate()))
    output.write_text(('\n\n' + '=' * 64 + '\n\n').join(lines), encoding='utf8')


if __name__ == '__main__':
    Path('build').mkdir(exist_ok=True)
    write_notices(Path('build/licenses.txt'))
