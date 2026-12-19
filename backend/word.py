"""Reconstruct editable DOCX content or preserve page appearance with PDFium."""
from contextlib import nullcontext
from io import BytesIO
import re

from docx import Document
from docx.shared import Pt, RGBColor
import pdfplumber

from . import render

_INVALID = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def _inside(obj, box):
    x = (obj['x0'] + obj['x1']) / 2
    y = (obj['top'] + obj['bottom']) / 2
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def _text(paragraph, line):
    """Retain style changes within a line and spaces inferred from glyph positions."""
    position = 0
    run, previous = None, None
    pieces = []
    for char in line['chars']:
        value = char['text']
        if not value:
            continue
        index = line['text'].find(value, position)
        if index < 0:
            continue
        family = char['fontname'].split('+')[-1]
        size = min(200, max(2, char['size']))
        color = char.get('non_stroking_color')
        style = (family, size, color)
        if style != previous:
            if run is not None:
                run.text = ''.join(pieces)
                pieces.clear()
            run = paragraph.add_run()
            run.font.name = family.split('-')[0]
            run.font.size = Pt(size)
            run.bold = 'bold' in family.lower()
            run.italic = any(x in family.lower() for x in ('italic', 'oblique'))
            if isinstance(color, (tuple, list)) and len(color) == 3:
                run.font.color.rgb = RGBColor(*(round(255 * min(1, max(0, v))) for v in color))
            previous = style
        end = index + len(value)
        pieces.append(_INVALID.sub('', line['text'][position:end]))
        position = end
    if run is not None:
        run.text = ''.join(pieces)
    if position < len(line['text']):
        paragraph.add_run(_INVALID.sub('', line['text'][position:]))


def _editable(out, page, pdf, index):
    # Extract ruled tables once, then omit their glyphs from the text paragraphs.
    blocks, boxes = [], []
    for table in page.find_tables():
        if len(table.rows) < 2 or len(table.columns) < 2:
            continue
        boxes.append(table.bbox)
        blocks.append((table.bbox, 'table', table.extract()))
    body = page.filter(lambda obj: not any(_inside(obj, box) for box in boxes))
    lines = body.extract_text_lines()
    for line in lines:
        blocks.append(((line['x0'], line['top'], line['x1'], line['bottom']), 'line', line))
    for image in page.images:
        box = (image['x0'], image['top'], image['x1'], image['bottom'])
        if image['width'] < 2 or image['height'] < 2 or any(_inside(c, box) for c in page.chars):
            continue
        if not any(_inside(image, table) for table in boxes):
            blocks.append((box, 'image', None))
    bitmap = None
    bottom = 0
    if not blocks:
        out.add_paragraph()
    for (x, y, right, end), kind, content in sorted(blocks, key=lambda b: (b[0][1], b[0][0])):
        if kind == 'table':
            table = out.add_table(rows=len(content), cols=max(map(len, content)))
            table.style = 'Table Grid'
            for row, values in zip(table.rows, content):
                for cell, value in zip(row.cells, values):
                    cell.text = _INVALID.sub('', value or '')
        else:
            p = out.add_paragraph()
            fmt = p.paragraph_format
            fmt.left_indent = Pt(max(0, x))
            fmt.space_before = Pt(max(0, y - bottom))
            fmt.space_after = Pt(0)
            fmt.line_spacing = Pt(max(2, end - y))
            if kind == 'line':
                _text(p, content)
            else:
                if bitmap is None:
                    bitmap = render.bitmap(pdf, index, dpi=144)
                crop = tuple(round(v * 2) for v in (max(0, x), max(0, y), min(page.width, right), min(page.height, end)))
                if crop[2] > crop[0] and crop[3] > crop[1]:
                    img = bitmap.crop(crop)
                    p.add_run().add_picture(BytesIO(render.encode(img)), width=Pt(img.width / 2), height=Pt(img.height / 2))
        bottom = max(bottom, end)


def convert(data, editable):
    out = Document()
    layout = pdfplumber.open(BytesIO(data)) if editable else nullcontext()
    with render.document(data) as pdf, layout as source:
        for index in range(len(pdf)):
            section = out.add_section() if index else out.sections[0]
            w, h = pdf.get_page_size(index)
            section.page_width, section.page_height = Pt(w), Pt(h)
            section.left_margin = section.right_margin = Pt(0)
            section.top_margin = section.bottom_margin = Pt(0)
            if editable:
                page = source.pages[index]
                _editable(out, page, pdf, index)
                page.close()
            else:
                p = out.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = Pt(h - 1)
                img = render.bitmap(pdf, index, dpi=240)
                p.add_run().add_picture(BytesIO(render.encode(img)), width=Pt(w - 2), height=Pt(h - 2))
    buffer = BytesIO()
    out.save(buffer)
    return buffer.getvalue()
