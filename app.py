import base64
import io
import json
import shutil
from helpers import converter, convert
import tempfile
import zipfile
from pathlib import Path

import pymupdf as pdf
from flask import Flask, request, send_file, abort
from PIL import Image, ImageOps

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


def download(data, ext='pdf'):
    return send_file(io.BytesIO(data), as_attachment=True, download_name='result.'+ext)


def office(data, root):
    exe = converter('soffice') or shutil.which('libreoffice')
    if not exe:
        raise ValueError('Install LibreOffice in its default location and reopen Paperwork.')
    source = root/'input.docx'
    source.write_bytes(data)
    convert([exe, '-env:UserInstallation='+(root/'profile').as_uri(),
                    '--headless','--convert-to','pdf','--outdir',str(root),str(source)],
                   timeout=120, check=True, capture_output=True)
    if not source.with_suffix('.pdf').exists():
        raise ValueError('LibreOffice could not read this DOCX.')
    return download(source.with_suffix('.pdf').read_bytes())


def word(doc, mode, root):
    path = root/'output.docx'
    if mode == 'Editable':
        from pdf2docx import Converter
        converter = Converter(stream=doc.tobytes())
        try:
            converter.convert(str(path), ignore_page_error=False)
        finally:
            converter.close()
    else:
        from docx import Document
        from docx.shared import Pt
        out = Document()
        for page in doc:
            section = out.add_section() if page.number else out.sections[0]
            w,h = page.rect.width,page.rect.height
            section.page_width,section.page_height = Pt(w),Pt(h)
            section.left_margin=section.right_margin=section.top_margin=section.bottom_margin=Pt(0)
            p = out.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = Pt(h-1)
            img = page.get_pixmap(dpi=240).tobytes()
            p.add_run().add_picture(io.BytesIO(img),width=Pt(w-2),height=Pt(h-2))
        out.save(path)
    return download(path.read_bytes(),'docx')


def selected(spec, count):
    pages = []
    for part in spec.split(','):
        limits = [int(x) for x in part.split('-')]
        if len(limits)>2 or not 1<=limits[0]<=limits[-1]<=count:
            raise ValueError('Check page numbers and ranges.')
        pages.extend(range(limits[0]-1,limits[-1]))
        if len(pages)>10000:
            raise ValueError('Too many pages.')
    return pages


def images(files):
    doc = pdf.open()
    for f in files:
        with Image.open(f.stream) as im:
            img = ImageOps.exif_transpose(im)
            data = io.BytesIO()
            img.convert('RGBA').save(data,'PNG')
            page = doc.new_page(width=img.width*.48,height=img.height*.48)
            page.insert_image(page.rect,stream=data.getvalue())
    return download(doc.tobytes(deflate=True))


@app.post('/run/<op>')
def run(op):
    if request.headers.get('X-Local')!='1':
        abort(403)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            return process(op, Path(tmp))
    except ValueError as e:
        return str(e),400
    except Exception as e:
        return 'Conversion failed. Check the file format and installed dependencies. ('+type(e).__name__+')',400


def process(op, root):
    files = request.files.getlist('file')
    opts = request.form
    value = opts.get('value','')
    if op=='images':
        return images(files)
    raw = files[0].read()
    if op=='office':
        return office(raw,root)
    doc = pdf.open(stream=raw,filetype='pdf')
    if doc.needs_pass and (op!='unlock' or not doc.authenticate(value)):
        raise ValueError('Use Unlock PDF with the correct password first.')
    if op=='preview':
        previews=[]
        if len(doc)<=100:
            for page in doc:
                scale=180/max(page.rect.width,page.rect.height)
                image=page.get_pixmap(matrix=pdf.Matrix(scale,scale)).tobytes()
                previews.append(base64.b64encode(image).decode())
        return dict(count=len(doc),previews=previews)
    if op=='inspect':
        fields=[]
        for page in doc:
            for w in page.widgets():
                if w.field_type in (2,7,3,4):
                    fields.append(dict(id=w.xref,name=w.field_name,page=page.number+1,
                        value=w.field_value,check=w.field_type==2,on=w.on_state(),choices=w.choice_values))
        return dict(count=len(doc),fields=fields)
    if op=='word':
        return word(doc,value,root)
    if op=='text':
        return download('\n'.join(p.get_text(sort=True) for p in doc).encode(),'txt')
    if op in ('png','jpg','split'):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as archive:
            for p in doc:
                if op=='split':
                    single=pdf.open()
                    single.insert_pdf(doc,from_page=p.number,to_page=p.number)
                    data=single.tobytes()
                    ext='pdf'
                else:
                    ext=op
                    data=p.get_pixmap(dpi=int(value)).tobytes(op,jpg_quality=95)
                    if len(doc)==1:
                        return download(data,ext)
                archive.writestr(f'page-{p.number+1:04}.{ext}',data)
        return download(buffer.getvalue(),'zip')
    save={}
    if op=='merge':
        for f in files[1:]:
            doc.insert_pdf(pdf.open(stream=f.read(),filetype='pdf'))
    elif op=='order':
        doc.select(selected(value,len(doc)))
    elif op=='rotate':
        for page in doc:
            page.set_rotation(page.rotation+int(value))
    elif op=='forms':
        values=json.loads(opts['fields'])
        for page in doc:
            for w in page.widgets():
                if str(w.xref) in values:
                    w.field_value=values[str(w.xref)]
                    w.update()
    elif op=='flatten':
        doc.bake()
    elif op=='protect':
        if not value:
            raise ValueError('Enter a password.')
        save.update(encryption=pdf.PDF_ENCRYPT_AES_256,user_pw=value,owner_pw=value)
    elif op=='clean':
        doc.set_metadata({})
        doc.del_xml_metadata()
    elif op=='compress':
        if value!='Lossless':
            doc.rewrite_images(dpi_threshold=180,dpi_target=150,quality=82)
    elif op in ('number','watermark'):
        for p in doc:
            number=op=='number'
            label=str(p.number+1) if number else value
            size=12 if number else min(48,p.rect.width*.9/pdf.get_text_length(label,fontsize=1))
            point=pdf.Point((p.rect.width-pdf.get_text_length(label,fontsize=size))/2,
                            p.rect.height-20 if number else p.rect.height/2)
            p.insert_text(point*p.derotation_matrix,label,fontsize=size,rotate=p.rotation,
                          fill_opacity=1 if number else .28)
    elif op=='ocr':
        exe=converter('tesseract')
        if not exe:
            raise ValueError('Install Tesseract with English language data.')
        result=pdf.open()
        for p in doc:
            data=convert([exe,'stdin','stdout','pdf'],input=p.get_pixmap(dpi=300).tobytes(),
                                capture_output=True,check=True,timeout=120).stdout
            result.insert_pdf(pdf.open(stream=data,filetype='pdf'))
        doc=result
    elif op!='unlock':
        abort(404)
    data=doc.tobytes(garbage=4,deflate=True,use_objstms=1,**save)
    return download(raw if op=='compress' and len(raw)<=len(data) else data)


if __name__=='__main__':
    app.run(host='127.0.0.1',port=8765,threaded=False)
