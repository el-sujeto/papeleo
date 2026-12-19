# Papeleo licensing

Papeleo’s original code and documentation are covered by the [MIT license](../LICENSE). Keep its copyright and permission notice when sharing copies or substantial portions, including modified builds. The Python wheel includes the license in its distribution metadata. Debian also installs the combined notices at `/usr/share/doc/papeleo/copyright`.

Third-party libraries, fonts and runtimes retain their own terms. The tables and notes below describe the current source tree. Consult the notices shipped with each build for its exact components.

## Desktop, CLI, batch and MCP

| Component | Purpose | License |
| --- | --- | --- |
| [pypdf](https://github.com/py-pdf/pypdf) | Page structure, forms, metadata and password handling | BSD-3-Clause |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) and [PDFium](https://pdfium.googlesource.com/pdfium/) | Rendering and annotation flattening | Apache-2.0 for the wrapper, BSD-style PDFium license plus bundled component licenses |
| [ReportLab](https://pypi.org/project/reportlab/) | Vector overlays and image pages | BSD |
| [pdfplumber](https://github.com/jsvine/pdfplumber) and [pdfminer.six](https://github.com/pdfminer/pdfminer.six) | Editable text and ruled table extraction | MIT |
| [python-docx](https://github.com/python-openxml/python-docx) | Word output | MIT |
| [Pillow](https://github.com/python-pillow/Pillow) | Image processing | MIT-CMU |

The interface uses Flask (BSD-3-Clause). QuickJS and the optional MCP SDK use MIT. The packaged app excludes ReportLab’s sample fonts. Keep the FreeType and Independent JPEG Group acknowledgments with the desktop notices. GCC runtime libraries in Linux distributions have their own terms, including the GCC Runtime Library Exception. Check those libraries and their corresponding source against the target distribution before publishing binaries.

Each frozen build includes **Open-source licenses** in its footer. The offline file contains the Python runtime license, the PyInstaller bootloader exception, QuickJS notices, PDFium build notices and license files from the installed dependencies. The CLI shares the file at `_internal/static/licenses.txt` on Windows and Debian or `Contents/Resources/static/licenses.txt` on Mac. A source install keeps upstream license files with the Python distributions. Run `python packaging/notices.py` in the desktop build environment to generate `build/licenses.txt`.

The desktop builds use the PyInstaller bootloader under its [distribution exception](https://pyinstaller.org/en/stable/license.html). The unmodified certifi trust store is covered by MPL-2.0. Its exact version and source link are in the generated file. Keep upstream notices, access to the matching certifi source and any applicable file-level obligations when redistributing. LibreOffice and Tesseract are optional, separately installed applications.

The earlier PyMuPDF and pdf2docx engines are excluded from 0.4. This change does not alter rights or obligations for earlier distributions. Do not republish the old binaries or draft under the new notices.

## Browser and Apple

The browser footer links to a local `licenses.txt` containing the installed license texts for pdf-lib, its embedded dependencies, fflate, PDF.js and the Foxit (BSD-style PDFium license) and Liberation (SIL Open Font License 1.1) fonts. Retain the font notices and respect reserved names if modifying the fonts. The native app bundles the MIT license and uses the shared JavaScript planner and Apple system frameworks. It does not embed the desktop or web PDF engines.

## Before distributing

Build in a clean environment. Review the dependency versions, the generated notices and native libraries on each target, especially after updating packages. Keep the notices with every redistribution. Third-party terms can change between versions.
