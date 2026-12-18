"""Desktop entry point. Keep app.py's fixed-port source workflow independent."""
import multiprocessing
import os
import subprocess
import sys
import time
import webbrowser

from flask import abort, request
from werkzeug.serving import make_server

from app import app
from backend.helpers import external_env


def main():
    # GUI builds have no console. Libraries such as pdf2docx use stderr.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w')
    if sys.stderr is None:
        sys.stderr = open(os.devnull, 'w')

    testing = '--test-server' in sys.argv
    last_seen = time.monotonic()
    running = True

    @app.get('/desktop')
    def heartbeat():
        nonlocal last_seen
        if request.headers.get('X-Local') != '1':
            abort(403)
        last_seen = time.monotonic()
        return '', 204

    @app.post('/quit')
    def quit_app():
        nonlocal running
        if request.headers.get('X-Local') != '1':
            abort(403)
        running = False
        return '', 204

    # Ask the OS for a free port. Bind before opening the browser.
    with make_server('127.0.0.1', 18765 if testing else 0, app) as server:
        server.timeout = 1
        if not testing:
            url = f'http://127.0.0.1:{server.server_port}/'
            if sys.platform.startswith('linux') and getattr(sys, 'frozen', False):
                subprocess.Popen(['xdg-open', url], env=external_env())
            else:
                webbrowser.open(url)
        while running and time.monotonic() - last_seen < 1800:
            server.handle_request()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
