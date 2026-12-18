from contextlib import closing
import io, zipfile
import pymupdf as pdf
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
doc=pdf.open()
for n in range(2):
    page=doc.new_page()
    page.insert_text((100,100),'Hello world '+str(n),fontsize=23)
w=pdf.Widget()
w.field_type=7
w.field_name='Name'
w.rect=pdf.Rect(100,150,300,190)
page.add_widget(w)
raw=doc.tobytes()

def run(op,value='',data=raw,**opts):
    r=client.post('/run/'+op,headers={'X-Local':'1'},data=dict(file=[(io.BytesIO(data),'a.pdf') for _ in range(2 if op=='merge' else 1)],value=value,**opts))
    print(op,r.status_code,len(r.data),flush=True)
    assert r.status_code==200,r.data[:200]
    return r.data

import json
assert len(json.loads(run('preview'))['previews'])==2
field=json.loads(run('inspect'))['fields'][0]
def read(data):
    return pdf.open(stream=data,filetype='pdf')
filled=read(run('forms',fields=json.dumps({field['id']:'Santiago'})))
assert filled[1].first_widget.field_value=='Santiago'
assert len(read(run('merge')))==4
assert 'world 1' in read(run('order','2,1'))[0].get_text()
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
    print(mode,len(output),output[0].get_text())
    assert len(output)==2
    if mode=='Editable':
        assert 'Hello' in output[0].get_text()
if not os.environ.get('PAPERWORK_CORE_ONLY'):
    assert 'Hello' in read(run('ocr'))[0].get_text()
