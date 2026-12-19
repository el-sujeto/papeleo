"""Start the actual bundled application and run smoke.py over loopback."""
import os
import subprocess
import sys
import time
from http.client import HTTPConnection
from pathlib import Path


def check(path, expected, method='GET', local=True):
    conn = HTTPConnection('127.0.0.1', 18765, timeout=5)
    conn.request(method, path, headers={'X-Local':'1'} if local else {})
    response = conn.getresponse()
    data = response.read()
    conn.close()
    assert response.status == expected, (path, response.status, data[:200])
    return data


exe = {'win32':'Papeleo/Papeleo.exe',
       'darwin':'Papeleo.app/Contents/MacOS/Papeleo'}.get(sys.platform,'Papeleo/Papeleo')
launcher = sys.argv[1] if len(sys.argv) > 1 else str(Path('dist', exe).resolve())
process = subprocess.Popen([launcher, '--test-server'])
try:
    for attempt in range(90):
        assert process.poll() is None, process.returncode
        try:
            check('/desktop', 204)
            break
        except (ConnectionRefusedError, TimeoutError):
            time.sleep(.5)
    else:
        raise TimeoutError('Desktop app did not start')
    assert b'Papeleo' in check('/', 200)
    assert b'Organize PDF' in check('/static/main.js', 200)
    assert check('/core.js', 200) == Path('core/PaperworkCore.js').read_bytes()
    check('/static/style.css', 200)
    licenses = check('/licenses', 200)
    assert Path('LICENSE').read_text(encoding='utf8') in licenses.decode('utf8').replace('\r\n', '\n')
    assert '�' not in licenses.decode('utf8')
    for notice in [b'Independent JPEG Group', b'The FreeType Project', b'pypdfium2', b'pdfium.txt', b'pdfplumber', b'ReportLab', b'QuickJS']:
        assert notice.lower() in licenses.lower(), notice
    check('/quit', 403, 'POST', False)
    check('/run/order', 403, 'POST', False)
    subprocess.run([sys.executable, 'smoke.py'], check=True,
                   env={**os.environ,'PAPERWORK_TEST_BINARY':'1'})
    check('/quit', 204, 'POST')
    assert process.wait(timeout=15) == 0
finally:
    if process.poll() is None:
        process.kill()
        process.wait()
