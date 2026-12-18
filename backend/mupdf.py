"""PyMuPDF primitives. Document order, output names and render settings come from the plan."""
import base64
import io
import zipfile

import pymupdf as pdf
from PIL import Image, ImageOps


def open_pdf(data, password=None):
    if not data:
        raise ValueError("The selected PDF is empty.")
    doc = pdf.open(stream=data, filetype="pdf")
    if doc.needs_pass and (password is None or not doc.authenticate(password)):
        raise ValueError("Use Unlock PDF with the correct password first.")
    return doc


def preview(doc, start=None, limit=1):
    if start is None:
        # Keep the original API for clients that request the full thumbnail grid.
        start, limit = 0, len(doc) if len(doc) <= 100 else 0
    elif not (0 <= start < len(doc) and 1 <= limit <= 12):
        raise ValueError("Invalid preview window.")
    previews = []
    for i in range(start, min(start + limit, len(doc))):
        page = doc[i]
        scale = 144 / max(page.rect.width, page.rect.height)
        image = page.get_pixmap(matrix=pdf.Matrix(scale, scale)).tobytes()
        previews.append(base64.b64encode(image).decode())
    return dict(count=len(doc), previews=previews)


def inspect(doc):
    fields = []
    for page in doc:
        for widget in page.widgets():
            if widget.field_type in (2, 7, 3, 4):
                fields.append(dict(id=widget.xref, name=widget.field_name, page=page.number + 1,
                                   value=widget.field_value, check=widget.field_type == 2,
                                   on=widget.on_state(), choices=widget.choice_values))
    return dict(count=len(doc), fields=fields)


def fill(doc, fields):
    if not isinstance(fields, dict):
        raise ValueError("Expected a mapping of form fields.")
    for page in doc:
        for widget in page.widgets():
            if str(widget.xref) in fields:
                widget.field_value = fields[str(widget.xref)]
                widget.update()


def images(files, pages):
    doc = pdf.open()
    for step in pages:
        with Image.open(io.BytesIO(files[step["source"]])) as image:
            img = ImageOps.exif_transpose(image)
            data = io.BytesIO()
            img.convert("RGBA").save(data, "PNG")
            page = doc.new_page(width=img.width * .48, height=img.height * .48)
            page.insert_image(page.rect, stream=data.getvalue())
    return doc.tobytes(deflate=True)


def extract_text(doc):
    return "\n".join(page.get_text(sort=True) for page in doc).encode()


def compose(docs, steps):
    # Keep whole documents intact where possible (bookmarks, forms and links).
    # doc.select can alias duplicate pages, so copy independently if turns differ.
    doc = docs[0]
    order = [(s["source"], s["index"]) for s in steps]
    whole = sum(map(len, docs)) == len(order) and order == [
        (source, i) for source, d in enumerate(docs) for i in range(len(d))
    ]
    rotations = {ref: step["rotation"] for ref, step in zip(order, steps)}
    independent = any(rotations[ref] != step["rotation"] for ref, step in zip(order, steps))
    if whole:
        for other in docs[1:]:
            doc.insert_pdf(other)
    elif len(docs) == 1 and not independent:
        doc.select([index for _, index in order])
    else:
        doc = pdf.open()
        for source, index in order:
            doc.insert_pdf(docs[source], from_page=index, to_page=index)
    for page, step in zip(doc, steps, strict=True):
        if step["rotation"] != page.rotation:
            page.set_rotation(step["rotation"])
    return doc


def per_page(doc, job):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for step in job["pages"]:
            i = step["index"]
            if job["action"] == "split":
                single = pdf.open()
                single.insert_pdf(doc, from_page=i, to_page=i)
                data = single.tobytes()
            else:
                pix = doc[i].get_pixmap(dpi=job["dpi"])
                data = pix.tobytes(job["format"], jpg_quality=round(job["quality"] * 100))
            if not job["archive"]:
                return data
            archive.writestr(step["name"], data)
    return buffer.getvalue()


def measure_mark(doc, label, indices):
    if not isinstance(label, str) or not label.strip() or len(label) > 160:
        raise ValueError("Use 1–160 characters for the watermark.")
    if any(not c.isprintable() or ord(c) > 255 for c in label):
        raise ValueError("The watermark font supports single-line Latin text.")
    width = pdf.get_text_length(label, fontname="hebo", fontsize=1)
    return [[page.rect.width, page.rect.height, width] for page in (doc[i] for i in indices)]


def watermark(doc, label, job):
    style = job["watermark"]
    rgb = tuple(v / 255 for v in bytes.fromhex(style["color"][1:]))
    for step in job["pages"]:
        page = doc[step["index"]]
        spot = step["placement"]
        size = spot["size"]
        width = pdf.get_text_length(label, fontname="hebo", fontsize=size)
        center = pdf.Point(spot["x"], spot["y"])
        start = pdf.Point(center.x - width / 2, center.y + size * .35)
        page.insert_text(start * page.derotation_matrix, label, fontname="hebo",
                         fontsize=size, rotate=page.rotation, color=rgb,
                         fill_opacity=style["opacity"] / 100,
                         morph=(center * page.derotation_matrix, pdf.Matrix(style["angle"])))


def mark_preview(doc, index):
    page = doc[index]
    scale = 900 / max(page.rect.width, page.rect.height)
    data = page.get_pixmap(matrix=pdf.Matrix(scale, scale)).tobytes()
    return dict(count=len(doc), preview=base64.b64encode(data).decode())


def number_pages(doc):
    for page in doc:
        text = str(page.number + 1)
        x = (page.rect.width - pdf.get_text_length(text, fontsize=12)) / 2
        page.insert_text(pdf.Point(x, page.rect.height - 20) * page.derotation_matrix,
                         text, fontsize=12, rotate=page.rotation)


def export_pdf(docs, job, tool, value, fields):
    doc = docs[0]
    action = job["action"]
    save = {}
    if action == "compose":
        doc = compose(docs, job["pages"])
    elif action == "forms":
        fill(doc, fields)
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
        if tool == "number":
            number_pages(doc)
        else:
            watermark(doc, value, job)
    elif action not in ("unlock", "ocr"):
        raise ValueError("Unsupported PDF action.")

    return doc.tobytes(garbage=4, deflate=True, use_objstms=1, **save)
