"""Request-independent desktop API. No HTTP objects, GUI or server required."""
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf as pdf

from . import converters, mupdf
from .workflow import plan, TOOLS


class UnknownTool(ValueError):
    pass


@dataclass(frozen=True)
class Output:
    data: bytes
    extension: str


def execute(tool: str, files: list[bytes], *, value="", fields=None) -> Output | dict:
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
        doc = mupdf.images(files, job["pages"])
        return Output(doc.tobytes(deflate=True), job["format"])

    doc = mupdf.open_pdf(files[0], value if tool == "unlock" else None)
    if tool == "preview":
        return mupdf.preview(doc)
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
    job = plan(request)

    action = job["action"]
    save = {}
    if action == "word":
        with tempfile.TemporaryDirectory() as tmp:
            return Output(converters.word(doc, value, Path(tmp)), job["format"])
    if action == "text":
        text = "\n".join(page.get_text(sort=True) for page in doc)
        return Output(text.encode(), job["format"])
    if action in ("raster", "split"):
        return Output(mupdf.per_page(doc, job), "zip" if job["archive"] else job["format"])
    if action == "compose":
        doc = mupdf.compose(docs, job["pages"])
    elif action == "forms":
        mupdf.fill(doc, fields)
    elif action == "flatten":
        doc.bake()
    elif action == "protect":
        if not value:
            raise ValueError("Enter a password.")
        save.update(encryption=pdf.PDF_ENCRYPT_AES_256, user_pw=value, owner_pw=value)
    elif action == "clean":
        doc.set_metadata({})
        doc.del_xml_metadata()
    elif action == "compress":
        if value != "Lossless":
            doc.rewrite_images(dpi_threshold=180, dpi_target=150, quality=82)
    elif action == "stamp":
        mupdf.stamp(doc, None if tool == "number" else value)
    elif action == "ocr":
        doc = converters.ocr(doc, job["dpi"])
    elif action != "unlock":
        raise UnknownTool(tool)

    data = doc.tobytes(garbage=4, deflate=True, use_objstms=1, **save)
    if action == "compress" and len(files[0]) <= len(data):
        data = files[0]
    return Output(data, job["format"])
