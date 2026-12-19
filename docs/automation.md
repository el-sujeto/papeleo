# Automate Papeleo

The **v0.4.0 desktop builds** include the graphical app and `papeleo-cli`. Both use the same local PDF engine. You can run commands without opening a browser, installing Python or starting the graphical app.

## Upgrading from 0.3

Update aliases and MCP command paths to the new launcher before removing your older installation. Existing job manifests, MCP tool names and the `PAPERWORK_PASSWORD` environment variable remain compatible. The Python package and module are now `papeleo`. Reinstall in a clean environment to avoid keeping the old PDF dependencies.

## Find the command

**Windows** · Open PowerShell. With the installer’s default location, run these two lines.

```powershell
Set-Alias papeleo "$env:LOCALAPPDATA\Programs\Papeleo\papeleo-cli.exe"
papeleo list
```

**macOS** · In Terminal, after dragging Papeleo into Applications, run these lines.

```sh
alias papeleo='/Applications/Papeleo.app/Contents/MacOS/papeleo-cli'
papeleo list
```

The alias lasts for this terminal session. For portable ZIPs use the corresponding executable in the extracted folder. Keep the application together with its libraries.

**Debian 12 and 13 (amd64)** · Install the DEB and run `papeleo-cli list`. Use `papeleo-cli` wherever the examples say `papeleo`. The package leaves the separate Debian document manager’s command alone. If you have no existing command by that name, `alias papeleo=papeleo-cli` makes the examples work unchanged for this shell session.

**Developers** · With Python 3.12 and pipx, run `pipx install ".[mcp]"` from the repository root. This installs the `papeleo` command in an isolated environment. Use `pipx install .` for CLI and batch alone. Inside an existing virtual environment, use `python -m pip install ".[mcp]"`. Reinstall after source changes.

## One job

Run commands in a folder containing your inputs. Use new output names. Quotes protect spaces in paths.

```sh
papeleo merge "Part 1.pdf" "Part 2.pdf" -o book.pdf
papeleo order book.pdf --pages "2,1" -o reordered.pdf
papeleo watermark reordered.pdf --label "For review" --opacity 35 --color "#284CB0" --angle 25 --size 42 --position center -o review.pdf
papeleo png review.pdf --dpi 150 -o pages
```

Omit an output extension to infer it. The last example creates `pages.zip` for multiple pages or `pages.png` for a single page. Output directories must already exist. Existing files are never replaced. Success returns JSON on stdout and exit status 0. Job failures return status 1. Command syntax errors return status 2. Diagnostics go to stderr.

| Operation | Inputs and options |
| --- | --- |
| `merge`, `images` | Two or more PDFs, or one or more images, in argument order |
| `order` | `--pages "3,1-2,1"` selects, reorders or repeats pages |
| `rotate`, `split` | `--degrees 90` is the clockwise default for rotate. Split exports a ZIP |
| `compress` | `--mode lossless` (default) or `smaller` |
| `png`, `jpg` | `--dpi 150` by default, up to 600 |
| `text`, `word` | Selectable text to TXT or DOCX. Word accepts `--mode editable` or `appearance` |
| `watermark` | Required `--label`. Optional `--color "#354052"`, `--opacity 30`, `--angle 30`, `--size 48`, `--position center` |
| `forms` | Run `papeleo inspect input.pdf` to see IDs, then pass `--fields edits.json` containing a map like `{"17":"Alice"}`. Inspect can print private field values |
| `flatten`, `number`, `clean` | Flatten, add page numbers or clear metadata. Metadata removal does not redact page contents |
| `office`, `ocr` | DOCX to PDF using LibreOffice or searchable PDF using Tesseract |
| `protect`, `unlock` | Supply `PAPERWORK_PASSWORD` through the process environment. Keep secrets out of arguments and manifests. Clear the variable after use |

## Batch jobs

Save this array in `jobs.json` beside `a.pdf` and `b.pdf`. Run `papeleo batch jobs.json`.

```json
[
  {"tool":"merge","inputs":["a.pdf","b.pdf"],"output":"combined.pdf"},
  {"tool":"watermark","inputs":["combined.pdf"],"output":"draft.pdf","label":"Draft","opacity":30},
  {"tool":"png","inputs":["draft.pdf"],"output":"proofs","dpi":150}
]
```

Paths resolve relative to the manifest. Jobs run in order, one at a time. On failure, earlier files remain and later jobs are skipped. Use `--keep-going` only for independent jobs. The JSON result includes an entry for each attempted job, a skipped count and overall success. Every job has a 200 MiB input limit. Treat manifests like local scripts and review their paths before running them.

## Connect a local MCP client

1. Create a dedicated folder such as `Papeleo-Inbox`. Copy only the documents the agent should process.
2. Add the following server entry to a client that supports MCP over standard input and output. Replace both paths with absolute paths on your computer. Use the actual executable path even if you set a shell alias.
3. Restart the client. Try asking it to merge `a.pdf` and `b.pdf` into a new file named `combined.pdf`.

```json
{
  "mcpServers": {
    "papeleo": {
      "command": "/Applications/Papeleo.app/Contents/MacOS/papeleo-cli",
      "args": ["mcp", "--root", "/Users/YOUR_NAME/Papeleo-Inbox"]
    }
  }
}
```

For Debian use `/usr/bin/papeleo-cli` with an absolute inbox path such as `/home/alex/Papeleo-Inbox`. For Windows, the default command is `C:/Users/YOUR_NAME/AppData/Local/Programs/Papeleo/papeleo-cli.exe`. Use a folder such as `C:/Users/YOUR_NAME/Papeleo-Inbox`. For Codex, an equivalent entry in `config.toml` is shown below.

```toml
[mcp_servers.papeleo]
command = "/Applications/Papeleo.app/Contents/MacOS/papeleo-cli"
args = ["mcp", "--root", "/Users/YOUR_NAME/Papeleo-Inbox"]
```

- **pdf_run** accepts `{"job":{"tool":"rotate","inputs":["a.pdf"],"output":"turned.pdf"}}`.
- **pdf_batch** accepts `{"jobs":[...]}` with up to 50 jobs. Check `ok`, `results` and `skipped`. It stops on the first failure.
- The server exposes 15 operations. Passwords, external office conversion, OCR, inspection and folder listing are excluded. Use simple filenames directly in the folder. Absolute paths, subfolders, links and overwrites are rejected.
- The server listens on stdio only. A text extraction writes a local file. Successful replies contain status and file metadata. Agent prompts, arguments, filenames and errors may be visible to the client or its model provider. The folder restriction applies only to Papeleo tools. A client with separate filesystem tools may have additional access. Use a private, trusted directory and trusted documents.

*Made by el sujeto*
