"""PDFium rendering and flattening. Keep native handles within one document job."""
from contextlib import closing, contextmanager
from io import BytesIO

import pypdfium2 as pdfium


@contextmanager
def document(data):
    with pdfium.PdfDocument(data) as doc:
        doc.init_forms()
        yield doc


def bitmap(doc, index, *, dpi=None, longest=None):
    with closing(doc[index]) as page:
        width, height = page.get_size()
        scale = dpi / 72 if dpi else longest / max(width, height)
        if width * height * scale**2 > 80_000_000:
            raise ValueError('This page is too large to render. Choose a lower DPI.')
        with closing(page.render(scale=scale, draw_annots=True)) as pixels:
            return pixels.to_pil().convert('RGB')


def encode(image, fmt='png', quality=95):
    result = BytesIO()
    image.save(result, 'JPEG' if fmt == 'jpg' else 'PNG', quality=quality)
    return result.getvalue()


def flatten(data):
    with document(data) as doc:
        for index in range(len(doc)):
            with closing(doc[index]) as page:
                page.flatten()
        buffer = BytesIO()
        doc.save(buffer)
        return buffer.getvalue()
