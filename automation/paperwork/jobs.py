"""One file-job contract for the CLI, manifests and local agents."""
import os
from pathlib import Path, PureWindowsPath
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .backend.engine import execute
from .backend.workflow import RULES, TOOLS

MAX_BYTES = 200 * 1024**2
PASSWORD_TOOLS = {"protect", "unlock"}
OPTIONS = {
    "order": "pages", "rotate": "degrees", "png": "dpi", "jpg": "dpi",
    "word": "mode", "compress": "mode", "watermark": "label", "forms": "fields",
}


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tool: Literal[*sorted(TOOLS)]
    inputs: list[str] = Field(min_length=1, max_length=10000)
    output: str = Field(min_length=1, description="New file. Omit the extension to infer it.")
    pages: str | None = Field(None, description="Required for order, e.g. 3,1-2")
    degrees: int | None = Field(None, description="Clockwise rotation in multiples of 90. Default 90.")
    dpi: int | None = Field(None, description="Image export resolution. Default 150.")
    mode: Literal["editable", "appearance", "lossless", "smaller"] | None = None
    label: str | None = Field(None, description="Required for watermark")
    color: str | None = Field(None, description="Watermark color in #RRGGBB")
    opacity: int | None = Field(None, description="Watermark opacity in percent, 1–100")
    angle: int | None = Field(None, description="Watermark tilt in degrees, -180 to 180")
    size: int | None = Field(None, description="Maximum type size in points, 8–144")
    position: str | None = Field(None, description="center, top, bottom, left or right")
    fields: dict[str, str] | None = Field(None, description="PDF field IDs mapped to values for forms")

    @model_validator(mode="after")
    def check_options(self):
        if self.tool != "watermark" and self.style():
            raise ValueError("Watermark settings require the watermark operation.")
        rule = RULES[self.tool]
        if len(self.inputs) < rule.get("minimum", 1):
            raise ValueError("Choose at least two PDFs to merge.")
        if not rule.get("multiple") and len(self.inputs) != 1:
            raise ValueError("This operation takes exactly one input.")
        for option in set(OPTIONS.values()):
            if getattr(self, option) is not None and option != OPTIONS.get(self.tool):
                raise ValueError(f"{option} does not apply to {self.tool}.")
        if self.tool in ("order", "watermark", "forms") and not getattr(self, OPTIONS[self.tool]):
            raise ValueError(f"{self.tool} requires {OPTIONS[self.tool]}.")
        if self.mode and self.tool == "word" and self.mode not in ("editable", "appearance"):
            raise ValueError("Word mode must be editable or appearance.")
        if self.mode and self.tool == "compress" and self.mode not in ("lossless", "smaller"):
            raise ValueError("Compression mode must be lossless or smaller.")
        return self

    def style(self):
        return self.model_dump(include={"color", "opacity", "angle", "size", "position"}, exclude_none=True)

    def value(self):
        if self.tool in PASSWORD_TOOLS:
            password = os.environ.get("PAPERWORK_PASSWORD")
            if not password:
                raise ValueError("Set PAPERWORK_PASSWORD for this process.")
            return password
        if self.tool in ("word", "compress"):
            return (self.mode or ("editable" if self.tool == "word" else "lossless")).capitalize()
        if self.tool in ("png", "jpg"):
            return 150 if self.dpi is None else self.dpi
        if self.tool == "rotate":
            return 90 if self.degrees is None else self.degrees
        return self.pages or self.label or ""


# Explicit opt-in. A future desktop operation must be reviewed before agent access.
class AgentJob(Job):
    tool: Literal["merge", "order", "rotate", "split", "images", "png", "jpg",
                  "compress", "text", "word", "forms", "flatten", "clean", "number", "watermark"]


def file_path(root: Path, name: str, restricted: bool):
    if not name or "\0" in name:
        raise ValueError("Expected a filename.")
    if restricted:
        # Permit only direct children, including on Windows (UNC, drives, ADS).
        reserved = os.path.isreserved(name) if hasattr(os.path, "isreserved") else PureWindowsPath(name).is_reserved()
        if (name in (".", "..") or any(c in name for c in "/\\:") or
                name.endswith((" ", ".")) or reserved):
            raise ValueError("Use a plain filename in the shared folder.")
        path = root / name
        if path.is_symlink() or path.is_junction():
            raise ValueError("Links are not accepted.")
    return root / name


def read_files(root, names, restricted=False, images=False):
    data = []
    remaining = MAX_BYTES
    for name in names:
        path = file_path(root, name, restricted)
        if restricted:
            allowed = {".png", ".jpg", ".jpeg"} if images else {".pdf"}
            if path.suffix.lower() not in allowed:
                raise ValueError("Expected a PDF or a supported image for images.")
        if not path.is_file() or (restricted and path.stat().st_nlink != 1):
            raise ValueError("Input must be an existing regular file.")
        if path.stat().st_size > remaining:
            raise ValueError("Input exceeds the 200 MiB job limit.")
        with path.open("rb") as stream:
            content = stream.read(remaining + 1)
        remaining -= len(content)
        if remaining < 0:
            raise ValueError("Input exceeds the 200 MiB job limit.")
        data.append(content)
    return data


def run_job(root: Path, job: Job):
    restricted = isinstance(job, AgentJob)
    target = file_path(root, job.output, restricted)
    inputs = read_files(root, job.inputs, restricted, job.tool == "images")
    if job.tool == "forms":
        info = execute("inspect", inputs)
        if set(job.fields) - {str(field["id"]) for field in info["fields"]}:
            raise ValueError("Unknown form field ID. Use inspect on this PDF first.")
    result = execute(job.tool, inputs, value=job.value(), fields=job.fields, watermark=job.style())
    extension = "." + result.extension
    if not target.suffix:
        target = file_path(root, job.output + extension, restricted)
    if target.suffix.lower() != extension:
        raise ValueError(f"Expected output ending in {extension}.")
    # Exclusive creation protects originals and existing results even across jobs.
    with target.open("xb") as stream:
        try:
            stream.write(result.data)
            stream.flush()
        except OSError:
            stream.close()
            target.unlink(missing_ok=True)
            raise
    return {"ok": True, "tool": job.tool, "output": target.name if restricted else str(target),
            "bytes": len(result.data)}


def failure(error, *, restricted=False):
    if isinstance(error, FileExistsError):
        message = "Output already exists. Choose a new filename."
    elif isinstance(error, ValidationError):
        issue = error.errors(include_input=False)[0]
        message = ".".join(map(str, issue["loc"])) + " " + issue["msg"]
    elif isinstance(error, OSError):
        message = "File access failed. Check paths, permissions and disk space."
    elif isinstance(error, ValueError) and not restricted:
        message = str(error)
    else:
        message = "Processing failed. Check files, options and installed converters."
    return {"ok": False, "error": message.strip()}


def run_batch(root, jobs, *, keep_going=False, restricted=False):
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("Expected a nonempty JSON array of jobs.")
    results = []
    model = AgentJob if restricted else Job
    for index, item in enumerate(jobs, 1):
        try:
            result = run_job(root, model.model_validate(item))
        except Exception as error:
            result = failure(error, restricted=restricted)
        results.append({"index": index, **result})
        if not result["ok"] and not keep_going:
            break
    return {"ok": all(row["ok"] for row in results), "results": results,
            "skipped": len(jobs) - len(results)}
