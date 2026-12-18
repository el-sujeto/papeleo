"""Optional stdio MCP transport. No listener, arbitrary commands or file browsing."""
import sys
from contextlib import redirect_stdout
from pathlib import Path
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .jobs import AgentJob, failure, run_batch, run_job


def serve(root: Path):
    server = FastMCP("Paperwork", log_level="WARNING", instructions=(
        "Use only filenames supplied by the user in the shared folder. "
        "Create new files. Omit the output extension to infer PDF, DOCX, TXT, image or ZIP. "
        "Results contain status and filenames only."
    ))
    hints = ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                            idempotentHint=False, openWorldHint=False)

    # The SDK captures its protocol pipe before calling tools. Execute jobs
    # serially on one thread because PyMuPDF and stdout are process-wide.
    @server.tool(annotations=hints, structured_output=True)
    async def pdf_run(job: AgentJob) -> dict[str, Any]:
        """Run one local PDF operation. Use plain filenames, with no directory components."""
        with redirect_stdout(sys.stderr):
            try:
                return run_job(root, job)
            except Exception as error:
                raise ValueError(failure(error, restricted=True)["error"]) from None

    @server.tool(annotations=hints, structured_output=True)
    async def pdf_batch(jobs: Annotated[list[AgentJob], Field(min_length=1, max_length=50)]) -> dict[str, Any]:
        """Run up to 50 jobs in order. Stops on failure. Check ok, results and skipped."""
        with redirect_stdout(sys.stderr):
            return run_batch(root, jobs, restricted=True)

    server.run(transport="stdio")
