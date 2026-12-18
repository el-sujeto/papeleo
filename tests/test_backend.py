import io
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

import pymupdf as pdf

from backend import mupdf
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
        doc = pdf.open()
        for i in range(2):
            page = doc.new_page(width=200, height=300)
            page.insert_text((40, 50), f'Fixture {i}')
            page.set_rotation(i * 270)
        self.source = doc.tobytes()

    def test_no_http_or_filesystem_needed(self):
        result = execute('order', [self.source], value='2,1-2')
        doc = pdf.open(stream=result.data, filetype=result.extension)
        self.assertEqual([p.rotation for p in doc], [270, 0, 270])
        self.assertEqual([p.get_text().strip() for p in doc], ['Fixture 1', 'Fixture 0', 'Fixture 1'])

    def test_interleaved_sources_with_independent_copies(self):
        docs = [mupdf.open_pdf(self.source) for _ in range(2)]
        selection = [{"source": 1, "index": 1}, {"source": 0, "index": 0},
                     {"source": 1, "index": 1, "turns": 2}]
        job = plan({"tool": "merge", "sources": [{"count": 2, "rotations": [0, 270]}] * 2,
                    "selection": selection})
        result = mupdf.compose(docs, job["pages"])
        self.assertEqual([p.rotation for p in result], [270, 0, 90])
        self.assertEqual([p.get_text().strip() for p in result], ["Fixture 1", "Fixture 0", "Fixture 1"])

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
        doc = pdf.open(stream=stamped.data, filetype="pdf")
        for i, page in enumerate(doc):
            preview = execute("watermark", [self.source], preview_page=i, **args)
            self.assertEqual(preview["count"], 2)
            self.assertIn("Paid", page.get_text())
            scale = 900 / max(page.rect.width, page.rect.height)
            self.assertEqual(base64.b64decode(preview["preview"]),
                             page.get_pixmap(matrix=pdf.Matrix(scale, scale)).tobytes())
        with self.assertRaises(ValueError):
            execute("watermark", [self.source], value="test", watermark={"opacity": 101})

    def test_preview_large_document_in_small_windows(self):
        doc = pdf.open()
        for i in range(125):
            doc.new_page(width=200, height=300).insert_text((10, 30), str(i))
        source = doc.tobytes()
        cover = execute("preview", [source], preview_page=0)
        self.assertEqual(cover["count"], 125)
        self.assertEqual(len(cover["previews"]), 1)
        last = execute("preview", [source], preview_page=122, preview_limit=12)
        self.assertEqual(len(last["previews"]), 3)
        self.assertNotEqual(last["previews"][0], cover["previews"][0])
        with self.assertRaises(ValueError):
            execute("preview", [source], preview_page=0, preview_limit=100)
