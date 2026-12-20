// Exercise shipped scripts as classic browser globals with Node's File/Blob API.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const test = require('node:test')
const scope = vm.createContext({
  console,
  File,
  Blob,
  ArrayBuffer,
  Uint8Array,
  TextDecoder,
  TextEncoder,
  setTimeout,
  clearTimeout,
})
scope.self = scope
const scripts = Array.from(
  fs
    .readFileSync('dist/index.html', 'utf8')
    .matchAll(/<script defer src="([^"]+)"/g),
  (m) => m[1],
)
for (const script of scripts) {
  if (script === 'main.js') {
    new vm.Script(fs.readFileSync('dist/main.js', 'utf8'))
    continue
  }
  vm.runInContext(fs.readFileSync('dist/' + script, 'utf8'), scope, {
    filename: script,
  })
}
assert.deepEqual(
  fs.readFileSync('dist/core.js'),
  fs.readFileSync('../../core/PaperworkCore.js'),
)
async function fixture(names) {
  const doc = await scope.sample(names)
  doc.getPages().forEach((page, i) => page.setWidth(400 + i + names.length))
  return new File([await doc.save()], 'test.pdf')
}
test('real browser document adapters honor source and page order', async () => {
  const first = await fixture(['Coast', 'Forest', 'Desert'])
  const second = await fixture(['Lake'])
  const bytes = await scope.produce('merge', [first, second], [1, 0])
  const merged = await scope.readPDF(bytes)
  assert.deepEqual(
    Array.from(merged.getPages(), (p) => p.getWidth()),
    [401, 403, 404, 405],
  )
  const rotated = await scope.produce('rotate', [first], [], '270')
  const reordered = await scope.produce('order', [rotated], [2, 0])
  const doc = await scope.readPDF(reordered)
  assert.deepEqual(
    Array.from(doc.getPages(), (p) => p.getWidth()),
    [405, 403],
  )
  assert.equal(doc.getPage(0).getRotation().angle, 270)
  const zip = await scope.produce('split', [reordered], [])
  const files = scope.fflate.unzipSync(new Uint8Array(await zip.arrayBuffer()))
  assert.deepEqual(Object.keys(files), ['page-0001.pdf', 'page-0002.pdf'])
  await assert.rejects(scope.produce('order', [first], [3]), /outside document/)
})

test('stamp selected colors and angles on actual source pages', async () => {
  const file = await fixture(['Coast', 'Forest'])
  const style = { color: '#CC0000', opacity: 60, position: 'bottom', angle: -15, size: 22 }
  const stamped = await scope.produce('watermark', [file], [], 'Filed', null, null, style)
  const doc = await scope.readPDF(stamped)
  assert.equal(doc.getPageCount(), 2)
  assert.ok(stamped.size > file.size)
  await assert.rejects(scope.produce('watermark', [file], [], 'Bad', null, null,
    { ...style, opacity: 200 }), /opacity/)
})

test('thumbnails follow their files, reuse cache and skip offscreen rows', async () => {
  let observe
  scope.IntersectionObserver = class {
    constructor(callback) { observe = callback }
    observe() {}
    disconnect() {}
  }
  scope.Image = class {
    isConnected = true
    hasAttribute() { return Boolean(this.src) }
    removeAttribute() { this.src = '' }
  }
  const calls = []
  const thumbs = scope.thumbnailList(async (file, page) => {
    calls.push([file, page])
    return [file.name + '-' + page]
  })
  const a = {name: 'atlas'}, b = {name: 'forest'}
  const visible = target => ({target, isIntersecting: true})
  const cover = thumbs.add(a), hidden = thumbs.add(b), second = thumbs.add(a, 1)
  observe([visible(cover), visible(second), {target: hidden, isIntersecting: false}])
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(cover.src, 'atlas-0')
  assert.equal(second.src, 'atlas-1')
  assert.equal(calls.length, 2)
  thumbs.reset()
  const moved = thumbs.add(a, 1)
  observe([visible(moved), visible(hidden)])
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(moved.src, 'atlas-1')
  assert.equal(hidden.src, 'forest-0')
  assert.equal(calls.length, 3)
  thumbs.close()
})

test('offline license notices cover the renderer, fonts and embedded dependencies', () => {
  const notices = fs.readFileSync('dist/licenses.txt', 'utf8')
  assert.ok(notices.includes(fs.readFileSync('../../LICENSE', 'utf8')))
  for (const name of ['pdf-lib', '@pdf-lib/standard-fonts', '@pdf-lib/upng', 'pako',
    'tslib', 'fflate', 'pdfjs-dist', 'LICENSE_FOXIT', 'LICENSE_LIBERATION']) {
    assert.ok(notices.includes(name), name)
  }
  assert.ok(fs.readFileSync('dist/main.js', 'utf8').includes("'licenses.txt'"))
})

test('home screen icons and launch URL work under a subdirectory', () => {
  const manifest = JSON.parse(fs.readFileSync('dist/manifest.webmanifest'))
  assert.equal(manifest.start_url, './')
  assert.equal(manifest.scope, './')
  assert.equal(manifest.display, 'standalone')
  for (const icon of manifest.icons) {
    const png = fs.readFileSync('dist/' + icon.src)
    assert.equal(icon.sizes, png.readUInt32BE(16) + 'x' + png.readUInt32BE(20))
  }
})
