"""PDF structure and vector edits. The portable core decides ordering and geometry."""
import base64
from io import BytesIO
import zipfile

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

from . import forms, render


def open_pdf(data, password=None):
    if not data:
        raise ValueError('The selected PDF is empty.')
    doc = PdfReader(BytesIO(data))
    if doc.is_encrypted and not doc.decrypt(password or ''):
        raise ValueError('Use Unlock PDF with the correct password first.')
    return doc


def serialize(writer):
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def original(doc):
    return serialize(PdfWriter(clone_from=doc)) if doc.is_encrypted else doc.stream.getvalue()


def preview(doc, start=None, limit=1):
    count = len(doc.pages)
    if start is None:
        start, limit = 0, count if count <= 100 else 0
    elif not (0 <= start < count and 1 <= limit <= 12):
        raise ValueError('Invalid preview window.')
    previews = []
    with render.document(original(doc)) as source:
        for i in range(start, min(start + limit, count)):
            data = render.encode(render.bitmap(source, i, longest=144))
            previews.append(base64.b64encode(data).decode())
    return dict(count=count, previews=previews)


def inspect(doc):
    return dict(count=len(doc.pages), fields=list(forms.widgets(doc)))


def images(files, pages):
    out = BytesIO()
    canvas = Canvas(out, pageCompression=1)
    for step in pages:
        with Image.open(BytesIO(files[step['source']])) as image:
            img = ImageOps.exif_transpose(image).convert('RGBA')
            w, h = img.width * .48, img.height * .48
            canvas.setPageSize((w, h))
            canvas.drawImage(ImageReader(img), 0, 0, w, h, mask='auto')
            canvas.showPage()
    canvas.save()
    return out.getvalue()


def extract_text(doc):
    return '\n'.join(page.extract_text() for page in doc.pages).encode()


def compose(docs, steps):
    from itertools import groupby
    if len(docs) == 1 and [s['index'] for s in steps] == list(range(len(docs[0].pages))):
        writer = PdfWriter(clone_from=docs[0])
    else:
        writer = PdfWriter()
        for source, group in groupby(steps, key=lambda step: step['source']):
            writer.append(docs[source], pages=[s['index'] for s in group])
    for page, step in zip(writer.pages, steps, strict=True):
        page.rotation = step['rotation']
    return writer


def per_page(doc, job):
    from contextlib import nullcontext
    split = job['action'] == 'split'
    buffer = BytesIO()
    source = nullcontext() if split else render.document(original(doc))
    with source as pdf, zipfile.ZipFile(buffer, 'w') as archive:
        for step in job['pages']:
            i = step['index']
            if split:
                single = PdfWriter()
                single.append(doc, pages=[i])
                data = serialize(single)
            else:
                img = render.bitmap(pdf, i, dpi=job['dpi'])
                data = render.encode(img, job['format'], round(job['quality'] * 100))
            if not job['archive']:
                return data
            archive.writestr(step['name'], data)
    return buffer.getvalue()


def dimensions(page):
    size = (float(page.cropbox.width), float(page.cropbox.height))
    return size[::-1] if page.rotation % 180 else size


def measure_mark(doc, label, indices):
    if not isinstance(label, str) or not label.strip() or len(label) > 160:
        raise ValueError('Use 1–160 characters for the watermark.')
    if any(not c.isprintable() or ord(c) > 255 for c in label):
        raise ValueError('The watermark font supports single-line Latin text.')
    width = stringWidth(label, 'Helvetica-Bold', 1)
    return [[*dimensions(doc.pages[i]), width] for i in indices]


def stamp(writer, label, job):
    for step in job['pages']:
        page = writer.pages[step['index']]
        w, h = dimensions(page)
        buf = BytesIO()
        canvas = Canvas(buf, pagesize=(w, h))
        if 'watermark' in job:
            style, spot = job['watermark'], step['placement']
            canvas.setFont('Helvetica-Bold', spot['size'])
            canvas.setFillColorRGB(*(v / 255 for v in bytes.fromhex(style['color'][1:])))
            canvas.setFillAlpha(style['opacity'] / 100)
            canvas.translate(spot['x'], h - spot['y'])
            canvas.rotate(style['angle'])
            canvas.drawCentredString(0, -.35 * spot['size'], label)
        else:
            canvas.setFont('Helvetica', 12)
            canvas.drawCentredString(w / 2, 20, str(step['index'] + 1))
        canvas.save()
        # Map visible coordinates back to the original crop box without moving widgets.
        angle = page.rotation % 360
        dx, dy = {0: (0, 0), 90: (h, 0), 180: (w, h), 270: (0, w)}[angle]
        transform = Transformation().rotate(angle).translate(
            float(page.cropbox.left) + dx, float(page.cropbox.bottom) + dy)
        page.merge_transformed_page(PdfReader(buf).pages[0], transform)


def mark_preview(doc, index, label, job):
    with render.document(export_pdf([doc], job, 'watermark', label, None)) as pdf:
        data = render.encode(render.bitmap(pdf, index, longest=900))
    return dict(count=len(doc.pages), preview=base64.b64encode(data).decode())


def compress(writer, smaller):
    for page in writer.pages:
        if page.get_contents() is not None:
            page.compress_content_streams()
        if smaller:
            # Preserve text, masks and vector drawings. Only resample large photos.
            w, h = dimensions(page)
            for image in page.images:
                ref = image.indirect_reference
                if ref is None or any(k in ref.get_object() for k in ('/SMask', '/Mask', '/ImageMask')):
                    continue
                photo = image.image
                if photo is None or photo.mode not in ('RGB', 'L'):
                    continue
                if photo.width > w * 180/72 or photo.height > h * 180/72:
                    scaled = photo.copy()
                    scaled.thumbnail((max(1, round(w * 150/72)), max(1, round(h * 150/72))), Image.Resampling.LANCZOS)
                    image.replace(scaled, quality=82)
    writer.compress_identical_objects()


def export_pdf(docs, job, tool, value, fields):
    doc, action = docs[0], job['action']
    if action == 'compose':
        return serialize(compose(docs, job['pages']))
    if action == 'flatten':
        doc = open_pdf(render.flatten(original(doc)))
    writer = PdfWriter(clone_from=doc)
    if action == 'forms':
        forms.fill(doc, writer, fields)
    elif action == 'flatten':
        writer.root_object.pop('/AcroForm', None)
        writer.compress_identical_objects()
    elif action == 'protect':
        if not value:
            raise ValueError('Enter a password.')
        writer.encrypt(value, algorithm='AES-256')
    elif action == 'clean':
        writer.metadata = None
        writer.root_object.pop('/Metadata', None)
        writer.compress_identical_objects()
    elif action == 'compress':
        compress(writer, value != 'Lossless')
    elif action == 'stamp':
        stamp(writer, value, job)
    elif action not in ('unlock', 'ocr'):
        raise ValueError('Unsupported PDF action.')
    return serialize(writer)
