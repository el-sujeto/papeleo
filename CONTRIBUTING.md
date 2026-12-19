# Contributing to Papeleo

A small fix, a conversion example built from scratch, or clearer setup instructions are all useful. For a new tool, open an issue first to describe the input, expected output and platforms you have in mind.

## Work locally

1. Fork the repository, clone your fork and create a branch for one change.
2. Follow the [Python 3.12 setup](docs/guide.md#run-from-source) for desktop or the [Apple setup](apps/ios/README.md) for native work. For a browser-only change, use Node 22 and the web commands below.
3. Check the [architecture map](docs/architecture.md). Shared page and watermark rules live in `core/PaperworkCore.js`. Add examples in `core/cases.json` so Node, QuickJS and JavaScriptCore check the same behavior. Keep file access and document bytes in the platform adapter.
4. Add a regression test with generated inputs. Use fictional names and content. Never commit a user's files, credentials, signing material or machine-specific paths.

## Test what changed

Run the relevant checks from the repository root. Activate your Python environment for Python commands.

| Area | Local checks |
| --- | --- |
| Shared planner | `node tests/core.test.cjs` |
| Desktop | `python -m unittest discover -s tests` and `python smoke.py` |
| CLI, batch and MCP | `python -m pip install ".[mcp]"` then `python -m unittest discover -s automation/tests` |
| Browser | `npm --prefix apps/web ci --ignore-scripts --omit=optional`, `npm --prefix apps/web run build`, then `npm --prefix apps/web test` |
| Native Apple | On a Mac with Xcode and XcodeGen, run `bash apps/ios/check.sh` and `bash apps/ios/archive.sh preflight` |
| Packaging | Follow the [desktop build checks](docs/guide.md#desktop-builds) on the target OS. Use unsigned builds for testing. |

The full desktop smoke test needs LibreOffice Writer and Tesseract with English data. Set `PAPERWORK_CORE_ONLY=1` to skip those two integrations. Public pull requests to `main` run shared planner, browser and desktop tests on Linux. The dependency check runs npm audit (moderate and higher) and pip-audit on the resolved Python dependencies, including MCP. Full builds and external converter tests remain manual. List what you ran and anything you could not verify.

## Open a pull request

Send a pull request from your fork to `main`. Santiago Flores reviews changes and makes the final merge decision. Contributors do not need write access, signing keys or Actions minutes. The [maintainer checklist](docs/repository.md) explains how checks are recorded.

Describe the user-visible change, link the issue if there is one, and include a synthetic example or test. For a UI change, show a small screen as well as a desktop view when applicable. Check screenshots for names, paths, other tabs and metadata.

Keep processing local. Preserve loopback binding, offline assets, restricted MCP paths and the no-overwrite default. Explain any new dependency, its license, its size and why it needs to ship. Update the [component notices](docs/licenses.md) and build checks when needed.

By submitting a contribution, you confirm you have the right to share it under the [MIT license](LICENSE). Keep third-party notices intact. Follow the [security policy](SECURITY.md) for sensitive reports.
