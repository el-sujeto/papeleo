"""Document conversions requiring a separate engine or application."""
import shutil

from pypdf import PdfWriter

from . import pdf, render

from .helpers import converter, convert


def office(data, root):
    exe = converter('soffice') or shutil.which('libreoffice')
    if not exe:
        raise ValueError('Install LibreOffice in its default location and reopen Papeleo.')
    source = root/'input.docx'
    source.write_bytes(data)
    convert([exe, '-env:UserInstallation='+(root/'profile').as_uri(),
                    '--headless','--convert-to','pdf','--outdir',str(root),str(source)],
                   timeout=120, check=True, capture_output=True)
    if not source.with_suffix('.pdf').exists():
        raise ValueError('LibreOffice could not read this DOCX.')
    return source.with_suffix('.pdf').read_bytes()


def word(doc, mode):
    from .word import convert
    return convert(pdf.original(doc), mode == 'Editable')


def ocr(doc, dpi):
    exe = converter('tesseract')
    if not exe:
        raise ValueError('Install Tesseract with English language data.')
    result = PdfWriter()
    with render.document(pdf.original(doc)) as source:
        for i in range(len(source)):
            data = convert([exe, 'stdin', 'stdout', 'pdf'],
                           input=render.encode(render.bitmap(source, i, dpi=dpi)),
                           capture_output=True, check=True, timeout=120).stdout
            result.append(pdf.open_pdf(data))
    return pdf.open_pdf(pdf.serialize(result))
