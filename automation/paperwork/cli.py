"""Console entry point. Keep stdout machine-readable even for native converters."""
import argparse
import json
import os
from pathlib import Path
import sys

from .jobs import Job, OPTIONS, TOOLS, execute, failure, read_files, run_batch, run_job


def parser():
    cli = argparse.ArgumentParser(prog="paperwork", description="Local PDF automation", epilog="Made by el sujeto")
    commands = cli.add_subparsers(dest="tool", required=True)
    commands.add_parser("list", help="List supported commands")
    commands.add_parser("inspect", help="Read page count and form fields").add_argument("input")
    batch = commands.add_parser("batch", help="Run a JSON array of jobs")
    batch.add_argument("manifest", type=Path)
    batch.add_argument("--keep-going", action="store_true", help="Continue after errors in independent jobs")
    mcp = commands.add_parser("mcp", help="Run the optional local stdio server")
    mcp.add_argument("--root", type=Path, required=True, help="Dedicated folder for agent files")
    for tool in sorted(TOOLS):
        command = commands.add_parser(tool)
        command.add_argument("inputs", nargs="+")
        command.add_argument("-o", "--output", required=True, help="New file, extension optional")
        match OPTIONS.get(tool):
            case "pages":
                command.add_argument("--pages", required=True, help="One-based selection, e.g. 3,1-2")
            case "degrees":
                command.add_argument("--degrees", type=int, help="Clockwise, default 90")
            case "dpi":
                command.add_argument("--dpi", type=int, help="Default 150")
            case "mode":
                choices = ["editable", "appearance"] if tool == "word" else ["lossless", "smaller"]
                command.add_argument("--mode", choices=choices, help=f"Default {choices[0]}")
            case "fields":
                command.add_argument("--fields", type=Path, required=True, help="JSON file of field IDs and values")
            case "label":
                command.add_argument("--color", help="Hex, e.g. #354052")
                command.add_argument("--opacity", type=int, help="1–100 percent, default 30")
                command.add_argument("--angle", type=int, help="Degrees, default 30")
                command.add_argument("--size", type=int, help="Maximum points, default 48")
                command.add_argument("--position", choices=["top", "bottom", "left", "right", "center"])
                command.add_argument("--label", required=True, help="Watermark text")
    return cli


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dispatch(args):
    if args.tool == "list":
        return {"ok": True, "tools": sorted(TOOLS)}
    if args.tool == "inspect":
        return {"ok": True, **execute("inspect", read_files(Path.cwd(), [args.input]))}
    if args.tool == "batch":
        return run_batch(args.manifest.resolve().parent, load_json(args.manifest),
                         keep_going=args.keep_going)
    if args.tool == "forms":
        args.fields = load_json(args.fields)
    return run_job(Path.cwd(), Job.model_validate(vars(args)))


def main():
    args = parser().parse_args()
    # Reserve the original pipe for JSON. C libraries may print directly to fd 1.
    output = os.fdopen(os.dup(sys.stdout.fileno()), "w", encoding="utf-8")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        if args.tool == "mcp":
            try:
                from .agent import serve
            except ModuleNotFoundError as error:
                if error.name != "mcp":
                    raise
                sys.exit("Install the MCP extra with python -m pip install '.[mcp]'.")
            root = args.root.resolve(strict=True)
            if not root.is_dir() or root == root.parent:
                sys.exit("Choose an existing, dedicated folder for agent files.")
            sys.stdout = output
            serve(root)
            return 0
        result = dispatch(args)
    except Exception as error:
        result = failure(error)
        if args.tool == "mcp":
            sys.exit(result["error"])
    print(json.dumps(result), file=output, flush=True)
    output.close()
    return 0 if result["ok"] else 1
