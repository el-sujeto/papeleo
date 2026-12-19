import { cpSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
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

// The PDF library bundle includes its own dependencies. Ship their notices
// alongside the renderer, worker and fonts even for an offline copy.
const licenses = [
  ['pdf-lib', 'LICENSE.md'],
  ['@pdf-lib/standard-fonts', 'LICENSE.md'],
  ['@pdf-lib/upng', 'LICENSE'],
  ['pako', 'LICENSE'],
  ['tslib', 'LICENSE.txt'],
  ['fflate', 'LICENSE'],
  ['pdfjs-dist', 'LICENSE'],
  ['pdfjs-dist', 'standard_fonts/LICENSE_FOXIT'],
  ['pdfjs-dist', 'standard_fonts/LICENSE_LIBERATION'],
]
const notices = licenses.map(([name, path]) => {
  const root = 'node_modules/' + name + '/'
  const { version } = JSON.parse(readFileSync(root + 'package.json', 'utf8'))
  return [name + ' ' + version + ' / ' + path, readFileSync(root + path, 'utf8')].join('\n\n')
})
const license = readFileSync('../../LICENSE', 'utf8')
writeFileSync('dist/licenses.txt', ['Papeleo', license, 'Third-party notices', ...notices].join('\n\n' + '='.repeat(60) + '\n\n'))
