"""Document conversions requiring a separate engine or application."""
import io
import shutil

import pymupdf as pdf

from .helpers import converter, convert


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
    return source.with_suffix('.pdf').read_bytes()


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
    return path.read_bytes()


def ocr(doc, dpi):
    exe = converter('tesseract')
    if not exe:
        raise ValueError('Install Tesseract with English language data.')
    result = pdf.open()
    for page in doc:
        data = convert([exe, 'stdin', 'stdout', 'pdf'],
                       input=page.get_pixmap(dpi=dpi).tobytes(),
                       capture_output=True, check=True, timeout=120).stdout
        result.insert_pdf(pdf.open(stream=data, filetype='pdf'))
    return result
