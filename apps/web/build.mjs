import { cpSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

process.chdir(fileURLToPath(new URL('.', import.meta.url)))
mkdirSync('dist', { recursive: true })
cpSync('src', 'dist', { recursive: true })
for (const name of ['watermark.css', 'watermark.js', 'thumbnails.js', 'thumbnails.css', 'credit.js', 'credit.css']) cpSync('../../static/' + name, 'dist/' + name)
cpSync('../../core/PaperworkCore.js', 'dist/core.js')
for (const [file, vendor] of Object.entries({
  'pdf-lib.js': 'pdf-lib/dist/pdf-lib.min.js',
  'LICENSE-pdf-lib.txt': 'pdf-lib/LICENSE.md',
  'zip.js': 'fflate/umd/index.js',
  'LICENSE-fflate.txt': 'fflate/LICENSE',
  'reader.js': 'pdfjs-dist/legacy/build/pdf.min.mjs',
  'reader.worker.js': 'pdfjs-dist/legacy/build/pdf.worker.min.mjs',
  standard_fonts: 'pdfjs-dist/standard_fonts',
  'LICENSE-pdfjs.txt': 'pdfjs-dist/LICENSE',
}))
  cpSync('node_modules/' + vendor, 'dist/' + file, { recursive: true })
