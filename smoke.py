from contextlib import closing
import io, zipfile
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from app import app

import os
from http.client import HTTPConnection
from types import SimpleNamespace
from werkzeug.test import EnvironBuilder


class DesktopClient:
    def post(self, path, headers, data):
        conn = HTTPConnection('127.0.0.1', 18765, timeout=150)
        with closing(EnvironBuilder(path, method='POST', data=data)) as builder:
            env = builder.get_environ()
            conn.request('POST', path, env['wsgi.input'].read(),
                         {**headers, 'Content-Type': env['CONTENT_TYPE']})
            response = conn.getresponse()
            result = SimpleNamespace(status_code=response.status, data=response.read())
        conn.close()
        return result


client = DesktopClient() if os.environ.get('PAPERWORK_TEST_BINARY') else app.test_client()
buf=io.BytesIO()
canvas=Canvas(buf)
for n in range(2):
    canvas.setFont("Helvetica",23)
    canvas.drawString(100,700,"Hello world "+str(n))
    if n==1:
        canvas.acroForm.textfield(name="Name",x=100,y=580,width=200,height=40)
    canvas.showPage()
canvas.save()
raw=buf.getvalue()

def run(op,value='',data=raw,**opts):
    r=client.post('/run/'+op,headers={'X-Local':'1'},data=dict(file=[(io.BytesIO(data),'a.pdf') for _ in range(2 if op=='merge' else 1)],value=value,**opts))
    print(op,r.status_code,len(r.data),flush=True)
    assert r.status_code==200,r.data[:200]
    return r.data

import json
assert len(json.loads(run('preview'))['previews'])==2
field=json.loads(run('inspect'))['fields'][0]
def read(data):
    return PdfReader(io.BytesIO(data)).pages
filled=read(run('forms',fields=json.dumps({field['id']:'Santiago'})))
assert filled[1]['/Annots'][0].get_object()['/V']=='Santiago'
assert len(read(run('merge')))==4
assert 'world 1' in read(run('order','2,1'))[0].extract_text()
assert read(run('rotate','90'))[0].rotation==90
assert len(read(run('unlock','abc',run('protect','abc'))))==2
for op in ['clean','flatten','watermark','number','compress']:
    assert len(read(run(op,'Test')))==2
for op in ['split','png','jpg']:
    z=zipfile.ZipFile(io.BytesIO(run(op,'150')))
    assert len(z.namelist())==2
assert len(read(run('images',data=z.read(z.namelist()[0]))))==1
assert b'Hello' in run('text')
for mode in ['Editable','Appearance']:
    docx=run('word',mode)
    with zipfile.ZipFile(io.BytesIO(docx)) as package:
        if mode=='Editable':
            assert b'Hello' in package.read('word/document.xml')
        else:
            assert any(n.startswith('word/media/') for n in package.namelist())
    if os.environ.get('PAPERWORK_CORE_ONLY'):
        continue
    output=read(run('office',data=docx))
    print(mode,len(output),output[0].extract_text())
    assert len(output)==2
    if mode=='Editable':
        assert 'Hello' in output[0].extract_text()
if not os.environ.get('PAPERWORK_CORE_ONLY'):
    assert 'Hello' in read(run('ocr'))[0].extract_text()
