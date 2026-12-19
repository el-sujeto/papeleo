import io
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from backend import pdf, render
from backend.engine import execute
from backend.workflow import plan


class ContractTests(unittest.TestCase):
    def test_examples(self):
        path = Path(__file__).resolve().parents[1] / 'core' / 'cases.json'
        for case in json.loads(path.read_text()):
            with self.subTest(case=case['name']):
                if case.get('invalid'):
                    with self.assertRaises(ValueError):
                        plan(case['input'])
                    continue
                job = plan(case['input'])
                for field in ('format', 'archive', 'dpi'):
                    if field in case:
                        self.assertEqual(job[field], case[field])
                for name, field in [('order', 'index'), ('sources', 'source'), ('angles', 'rotation')]:
                    if name in case:
                        self.assertEqual([p[field] for p in job['pages']], case[name])


class BackendTests(unittest.TestCase):
    def setUp(self):
        buf = io.BytesIO()
        c = Canvas(buf, pagesize=(200, 300))
        for i in range(2):
            c.drawString(40, 250, f'Fixture {i}')
            c.showPage()
        c.save()
        doc = PdfWriter(clone_from=PdfReader(buf))
        doc.pages[1].rotation = 270
        self.source = pdf.serialize(doc)

    def test_no_http_or_filesystem_needed(self):
        result = execute('order', [self.source], value='2,1-2')
        doc = pdf.open_pdf(result.data).pages
        self.assertEqual([p.rotation for p in doc], [270, 0, 270])
        self.assertEqual([p.extract_text().strip() for p in doc], ['Fixture 1', 'Fixture 0', 'Fixture 1'])

    def test_interleaved_sources_with_independent_copies(self):
        docs = [pdf.open_pdf(self.source) for _ in range(2)]
        selection = [{"source": 1, "index": 1}, {"source": 0, "index": 0},
                     {"source": 1, "index": 1, "turns": 2}]
        job = plan({"tool": "merge", "sources": [{"count": 2, "rotations": [0, 270]}] * 2,
                    "selection": selection})
        result = pdf.compose(docs, job["pages"]).pages
        self.assertEqual([p.rotation for p in result], [270, 0, 90])
        self.assertEqual([p.extract_text().strip() for p in result], ["Fixture 1", "Fixture 0", "Fixture 1"])

    def test_render_container(self):
        images = execute('png', [self.source], value='150')
        self.assertEqual(images.extension, 'zip')
        self.assertEqual(ZipFile(io.BytesIO(images.data)).namelist(), ['page-0001.png', 'page-0002.png'])
        first = execute('order', [self.source], value='1')
        self.assertEqual(execute('png', [first.data], value='96').extension, 'png')

    def test_invalid_input_rejected(self):
        for tool, value in [('rotate', '1'), ('png', '9000'), ('order', '0'), ('merge', '')]:
            with self.subTest(tool=tool), self.assertRaises(ValueError):
                execute(tool, [self.source], value=value)

    def test_no_code_interpolation(self):
        with self.assertRaises(ValueError):
            execute('order', [self.source], value='1"+"2')

    def test_watermark_preview_matches_export(self):
        import base64
        settings = dict(angle=-28, size=34, opacity=73, color="#ab3600", position="bottom")
        args = dict(value="Paid", watermark=settings)
        stamped = execute("watermark", [self.source], **args)
        doc = pdf.open_pdf(stamped.data).pages
        for i, page in enumerate(doc):
            preview = execute("watermark", [self.source], preview_page=i, **args)
            self.assertEqual(preview["count"], 2)
            self.assertIn("Paid", page.extract_text())
            with render.document(stamped.data) as exported:
                expected = render.encode(render.bitmap(exported, i, longest=900))
                self.assertEqual(base64.b64decode(preview["preview"]), expected)
        with self.assertRaises(ValueError):
            execute("watermark", [self.source], value="test", watermark={"opacity": 101})

    def test_preview_large_document_in_small_windows(self):
        buf = io.BytesIO()
        c = Canvas(buf, pagesize=(200, 300))
        for i in range(125):
            c.drawString(10, 270, str(i))
            c.showPage()
        c.save()
        source = buf.getvalue()
        cover = execute("preview", [source], preview_page=0)
        self.assertEqual(cover["count"], 125)
        self.assertEqual(len(cover["previews"]), 1)
        last = execute("preview", [source], preview_page=122, preview_limit=12)
        self.assertEqual(len(last["previews"]), 3)
        self.assertNotEqual(last["previews"][0], cover["previews"][0])
        with self.assertRaises(ValueError):
            execute("preview", [source], preview_page=0, preview_limit=100)
