"""Exercise the actual frozen console and MCP transport in every distribution."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pymupdf as pdf
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(exe, folder):
    result = subprocess.check_output([exe, "list"], cwd=folder, timeout=60)
    assert "watermark" in json.loads(result)["tools"]
    with pdf.open() as doc:
        doc.new_page()
        doc.save(folder / "input.pdf")
    jobs = [{"tool": "rotate", "inputs": ["input.pdf"], "output": "first.pdf"},
            {"tool": "rotate", "inputs": ["first.pdf"], "output": "second.pdf"}]
    (folder / "jobs.json").write_text(json.dumps(jobs))
    subprocess.run([exe, "batch", "jobs.json"], cwd=folder, check=True, timeout=60)
    with pdf.open(folder / "second.pdf") as doc:
        assert doc[0].rotation == 180
    params = StdioServerParameters(command=str(exe), args=["mcp", "--root", str(folder)])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        result = await client.call_tool("pdf_run", {"job": {
            "tool": "rotate", "inputs": ["input.pdf"], "output": "output.pdf"}})
        assert not result.isError, result
        with pdf.open(folder / "output.pdf") as doc:
            assert doc[0].rotation == 90


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(asyncio.wait_for(check(Path(sys.argv[1]).absolute(), Path(tmp)), timeout=120))
