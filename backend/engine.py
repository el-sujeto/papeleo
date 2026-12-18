"""Request-independent desktop API. No HTTP objects, GUI or server required."""
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import converters, mupdf
from .workflow import plan, TOOLS


class UnknownTool(ValueError):
    pass


@dataclass(frozen=True)
class Output:
    data: bytes
    extension: str


def execute(tool: str, files: list[bytes], *, value="", fields=None, watermark=None, preview_page=None, preview_limit=1) -> Output | dict:
    if tool not in TOOLS and tool not in ("inspect", "preview"):
        raise UnknownTool(tool)
    if not files:
        raise ValueError("Choose at least one file.")
    request = {"tool": tool, "searchablePDF": True}
    if tool in ("images", "office"):
        job = plan(dict(request, sources=[{"count": 1} for _ in files]))
        if job["action"] == "office":
            with tempfile.TemporaryDirectory() as tmp:
                return Output(converters.office(files[0], Path(tmp)), job["format"])
        return Output(mupdf.images(files, job["pages"]), job["format"])

    doc = mupdf.open_pdf(files[0], value if tool == "unlock" else None)
    if tool == "preview":
        return mupdf.preview(doc, preview_page, preview_limit)
    if tool == "inspect":
        return mupdf.inspect(doc)

    docs = [doc]
    if tool == "merge":
        docs.extend(mupdf.open_pdf(data) for data in files[1:])
    request["sources"] = [{"count": len(d)} for d in docs]
    if tool in ("order", "rotate", "merge"):
        for source, document in zip(request["sources"], docs):
            source["rotations"] = [page.rotation for page in document]
    if tool == "order":
        request["range"] = value
    elif tool == "rotate":
        request["rotation"] = int(value)
    elif tool in ("png", "jpg"):
        request["dpi"] = int(value)
    elif tool == "watermark":
        if preview_page is not None:
            if not 0 <= preview_page < len(doc):
                raise ValueError("Page outside document.")
            request["selection"] = [{"source": 0, "index": preview_page}]
        indices = range(len(doc)) if preview_page is None else [preview_page]
        request["metrics"] = mupdf.measure_mark(doc, value, indices)
        if watermark is not None:
            request["watermark"] = watermark
    job = plan(request)
    if tool == "watermark" and preview_page is not None:
        mupdf.watermark(doc, value, job)
        return mupdf.mark_preview(doc, preview_page)


    action = job["action"]
    if action == "word":
        with tempfile.TemporaryDirectory() as tmp:
            return Output(converters.word(doc, value, Path(tmp)), job["format"])
    if action == "text":
        return Output(mupdf.extract_text(doc), job["format"])
    if action in ("raster", "split"):
        return Output(mupdf.per_page(doc, job), "zip" if job["archive"] else job["format"])
    if action == "ocr":
        docs = [converters.ocr(doc, job["dpi"])]
    data = mupdf.export_pdf(docs, job, tool, value, fields)
    if action == "compress" and len(files[0]) <= len(data):
        data = files[0]
    return Output(data, job["format"])
