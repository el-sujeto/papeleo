"""Integration checks using generated documents without legacy PDF libraries."""
from io import BytesIO
from unittest import TestCase

from docx import Document
from PIL import Image, ImageChops
from pypdf import PdfReader
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from backend.engine import execute
from backend import render


def fixture(draw):
    data = BytesIO()
    canvas = Canvas(data, pagesize=(420, 540))
    draw(canvas)
    canvas.showPage()
    canvas.save()
    return data.getvalue()


class PDFAdapters(TestCase):
    def test_interactive_controls_and_flatten(self):
        def draw(c):
            c.acroForm.textfield(name='Name', x=40, y=450, width=160)
            c.acroForm.checkbox(name='Accept', x=40, y=370)
            c.acroForm.choice(name='City', x=40, y=300, options=['Bonn', 'Lima'], value='Bonn')
        data = fixture(draw)
        fields = execute('inspect', [data])['fields']
        values = {'Name': 'Flores', 'Accept': 'Yes', 'City': 'Lima'}
        changed = execute('forms', [data], fields={str(f['id']): values[f['name']] for f in fields}).data
        self.assertEqual({f['name']: f['value'] for f in execute('inspect', [changed])['fields']}, values)
        flat = execute('flatten', [changed]).data
        self.assertFalse(execute('inspect', [flat])['fields'])
        self.assertNotIn('/AcroForm', PdfReader(BytesIO(flat)).root_object)
        with render.document(flat) as doc:
            bitmap = render.bitmap(doc, 0, dpi=72)
            self.assertLess(bitmap.crop((48, 73, 110, 84)).convert('L').getextrema()[0], 150)

    def test_word_editable_layout(self):
        def draw(c):
            c.setFont('Helvetica-Bold', 17)
            c.drawString(35, 505, 'Inventory')
            c.setFont('Helvetica', 11)
            for x in (35, 175, 315):
                c.line(x, 400, x, 460)
            for y in (400, 430, 460):
                c.line(35, y, 315, y)
            for row, labels in enumerate([('Item', 'Count'), ('Paper', '42')]):
                for col, label in enumerate(labels):
                    c.drawString(45 + col*140, 442 - row*30, label)
            c.drawImage(ImageReader(Image.new('RGB', (40, 35), 'orange')), 35, 315)
        source = fixture(draw)
        result = Document(BytesIO(execute('word', [source], value='Editable').data))
        self.assertEqual(result.paragraphs[0].text, 'Inventory')
        self.assertTrue(result.paragraphs[0].runs[0].bold)
        self.assertEqual(result.tables[0].cell(1, 1).text, '42')
        self.assertEqual(len(result.inline_shapes), 1)
        self.assertNotIn('Paper', ''.join(p.text for p in result.paragraphs))

    def test_rotation_and_visible_watermark(self):
        source = fixture(lambda c: c.drawString(100, 100, 'Original'))
        for angle in (0, 90, 180, 270):
            rotated = execute('rotate', [source], value=str(angle)).data if angle else source
            result = execute('watermark', [rotated], value='Paid',
                             watermark={'angle': 0, 'position': 'top'}).data
            with render.document(rotated) as first, render.document(result) as second:
                before = render.bitmap(first, 0, dpi=72)
                after = render.bitmap(second, 0, dpi=72)
                bbox = ImageChops.difference(before, after).getbbox()
                self.assertIsNotNone(bbox)
                self.assertLess(bbox[3], after.height * .25)
                self.assertAlmostEqual((bbox[0] + bbox[2])/2, after.width/2, delta=6)

    def test_metadata_and_compression(self):
        def draw(c):
            c.setTitle('Confidential')
            c.drawString(10, 510, 'Preserve this line')
            c.drawImage(ImageReader(Image.effect_noise((1600, 1800), 64)), 20, 40, width=380, height=440)
        data = fixture(draw)
        cleaned = PdfReader(BytesIO(execute('clean', [data]).data))
        self.assertFalse(cleaned.metadata)
        for mode in ('Lossless', 'Smaller'):
            compressed = execute('compress', [data], value=mode).data
            self.assertLessEqual(len(compressed), len(data))
            self.assertIn('Preserve this line', PdfReader(BytesIO(compressed)).pages[0].extract_text())
            if mode == 'Smaller':
                self.assertLess(len(compressed), len(data) * .75)
