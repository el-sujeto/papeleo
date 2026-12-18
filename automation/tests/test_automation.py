"""Integration tests against an installed wheel, with no GUI or network."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

import pymupdf as pdf
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class Workspace:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "job inputs"
        self.folder.mkdir()
        with pdf.open() as doc:
            for title in ("private coast", "private forest"):
                page = doc.new_page(width=220, height=300)
                page.insert_text((20, 50), title)
            doc.save(self.folder / "source.pdf")

    def rotations(self, name):
        with pdf.open(self.folder / name) as doc:
            return [p.rotation for p in doc]


class ConsoleTests(Workspace, unittest.TestCase):
    def command(self, *args, code=0):
        result = subprocess.run([shutil.which("paperwork"), *args], cwd=self.folder,
                                capture_output=True, timeout=60,
                                env={**os.environ, "PAPERWORK_PASSWORD": "sample-secret"})
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn(b"sample-secret", result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_cli_and_archive(self):
        self.assertEqual(len(self.command("list")["tools"]), 19)
        self.assertEqual(self.command("inspect", "source.pdf")["count"], 2)
        self.command("order", "source.pdf", "--pages", "2,1,2", "-o", "ordered")
        self.command("merge", "ordered.pdf", "source.pdf", "-o", "merged.pdf")
        with pdf.open(self.folder / "merged.pdf") as doc:
            self.assertEqual(len(doc), 5)
            self.assertIn("forest", doc[0].get_text())
        self.command("png", "source.pdf", "--dpi", "96", "-o", "images")
        with ZipFile(self.folder / "images.zip") as archive:
            self.assertEqual(archive.namelist(), ["page-0001.png", "page-0002.png"])

    def test_manifest_location_and_partial_failure(self):
        jobs = [
            {"tool": "rotate", "inputs": ["source.pdf"], "output": "turned"},
            {"tool": "rotate", "inputs": ["turned.pdf"], "output": "source.pdf"},
            {"tool": "text", "inputs": ["turned.pdf"], "output": "notes"},
        ]
        manifest = self.root / "tasks.json"
        for job in jobs:
            job["inputs"] = ["job inputs/" + job["inputs"][0]]
            job["output"] = "job inputs/" + job["output"]
        manifest.write_text(json.dumps(jobs))
        failed = self.command("batch", "../tasks.json", code=1)
        self.assertEqual(failed["skipped"], 1)
        self.assertFalse((self.folder / "notes.txt").exists())
        self.assertEqual(self.rotations("turned.pdf"), [90, 90])
        self.assertEqual(self.rotations("source.pdf"), [0, 0])
        continued = self.command("batch", "../tasks.json", "--keep-going", code=1)
        self.assertEqual([r["ok"] for r in continued["results"]], [False, False, True])
        self.assertIn("coast", (self.folder / "notes.txt").read_text())

    def test_credentials_and_validation(self):
        self.command("protect", "source.pdf", "-o", "secret.pdf")
        with pdf.open(self.folder / "secret.pdf") as doc:
            self.assertTrue(doc.needs_pass)
        self.command("unlock", "secret.pdf", "-o", "restored.pdf")
        self.assertEqual(self.rotations("restored.pdf"), [0, 0])
        for args in [("png", "--dpi", "0"), ("order", "--pages", "3"), ("merge",)]:
            self.assertFalse(self.command(*args, "source.pdf", "-o", "invalid", code=1)["ok"])
        self.assertFalse(any(self.folder.glob("invalid*")))


class AgentTests(Workspace, unittest.IsolatedAsyncioTestCase):
    async def test_real_stdio_session(self):
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "paperwork", "mcp", "--root", str(self.folder)])
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = await client.list_tools()
            self.assertEqual({tool.name for tool in tools.tools}, {"pdf_run", "pdf_batch"})
            job = {"tool": "text", "inputs": ["source.pdf"], "output": "notes"}
            reply = await client.call_tool("pdf_run", {"job": job})
            self.assertFalse(reply.isError, reply)
            self.assertEqual(reply.structuredContent["output"], "notes.txt")
            self.assertNotIn("private coast", str(reply))
            self.assertNotIn(str(self.root), str(reply))
            self.assertIn("private coast", (self.folder / "notes.txt").read_text())
            stamp = dict(job, tool="watermark", label="Reviewed", color="#ce2910",
                         opacity=55, size=22, angle=15, position="top", output="marked")
            marked = await client.call_tool("pdf_run", {"job": stamp})
            self.assertFalse(marked.isError, marked)
            with pdf.open(self.folder / "marked.pdf") as doc:
                self.assertIn("Reviewed", doc[1].get_text())
            repeat = await client.call_tool("pdf_run", {"job": job})
            self.assertTrue(repeat.isError)
            batch = await client.call_tool("pdf_batch", {"jobs": [
                dict(job, tool="rotate", output="turned"),
                dict(job, tool="order", inputs=["turned.pdf"], pages="2", output="one.pdf"),
            ]})
            self.assertFalse(batch.isError, batch)
            self.assertTrue(batch.structuredContent["ok"], batch)
            self.assertEqual(self.rotations("one.pdf"), [90])

            outside = self.root / "outside.pdf"
            shutil.copyfile(self.folder / "source.pdf", outside)
            forbidden = [
                {"inputs": ["../outside.pdf"]}, {"inputs": [str(outside)]},
                {"output": "../escape"}, {"output": "C:\\escape"}, {"output": "notes:ads"},
                {"output": "notes.exe"}, {"tool": "office"}, {"tool": "unlock"},
                {"tool": "ocr"}, {"tool": "protect"}, {"root": ".."},
            ]
            if os.name != "nt":
                (self.folder / "link.pdf").symlink_to(outside)
                forbidden.append({"inputs": ["link.pdf"]})
            for change in forbidden:
                attempted = {"job": {**job, "output": "forbidden", **change}}
                result = await client.call_tool("pdf_run", attempted)
                self.assertTrue(result.isError, (change, result))
            self.assertFalse((self.root / "escape.txt").exists())
            self.assertFalse(any(self.folder.glob("forbidden*")))
