"""Loopback HTTP transport. All document processing lives in backend."""
import io
from pathlib import Path
import json

from flask import Flask, request, send_file, abort

from backend.engine import execute, UnknownTool
from backend.workflow import CORE

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=200*1024**2, TRUSTED_HOSTS=['127.0.0.1','localhost'])


@app.after_request
def secure(response):
    response.headers.update({
        'Cache-Control':'no-store',
        'Content-Security-Policy':"default-src 'self'; img-src 'self' blob: data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        'X-Content-Type-Options':'nosniff'
    })
    return response


@app.get('/')
def home():
    return app.send_static_file('index.html')


@app.get('/licenses')
def notices():
    bundled = Path(app.static_folder) / 'licenses.txt'
    if bundled.is_file():
        return app.send_static_file('licenses.txt')
    return send_file(Path(__file__).parent / 'docs' / 'licenses.md', mimetype='text/plain')


@app.get('/core.js')
def core():
    return send_file(CORE, mimetype='text/javascript')


@app.post('/run/<op>')
def run(op):
    if request.headers.get('X-Local') != '1':
        abort(403)
    try:
        fields = json.loads(request.form.get('fields') or '{}') if op == 'forms' else {}
        options = {}
        if op == "preview" and "page" in request.form:
            options["preview_page"] = int(request.form["page"])
            options["preview_limit"] = int(request.form.get("value") or 1)
        if op == "watermark":
            options["watermark"] = json.loads(request.form.get("fields") or "{}")
            if "page" in request.form:
                options["preview_page"] = int(request.form["page"])
        output = execute(op, [file.read() for file in request.files.getlist('file')],
                         value=request.form.get('value', ''), fields=fields, **options)
        if isinstance(output, dict):
            return output
        return send_file(io.BytesIO(output.data), as_attachment=True,
                         download_name='result.' + output.extension)
    except UnknownTool:
        abort(404)
    except ValueError as error:
        return str(error), 400
    except Exception as error:
        return f'Conversion failed. Check the file format and installed dependencies. ({type(error).__name__})', 400


if __name__=='__main__':
    app.run(host='127.0.0.1',port=8765,threaded=False)
