async function reader(file) {
  const api = await import('./reader.js')
  api.GlobalWorkerOptions.workerSrc = new URL(
    'reader.worker.js',
    location.href,
  ).href
  return api.getDocument({
    data: new Uint8Array(await file.arrayBuffer()),
    isEvalSupported: false,
    useSystemFonts: false,
    standardFontDataUrl: new URL('standard_fonts/', location.href).href,
  }).promise
}
async function draw(page, dpi) {
  const canvas = document.createElement('canvas')
  const natural = page.getViewport({ scale: 1 })
  const scale = Math.min(
    dpi / 72,
    Math.sqrt(10000000 / (natural.width * natural.height)),
    6000 / Math.max(natural.width, natural.height),
  )
  const viewport = page.getViewport({ scale })
  canvas.width = Math.ceil(viewport.width)
  canvas.height = Math.ceil(viewport.height)
  try {
    await page.render({ canvasContext: canvas.getContext('2d'), viewport })
      .promise
    return canvas
  } catch (err) {
    canvas.width = canvas.height = 0
    throw err
  }
}
function wordDocument(pages) {
  const bytes = fflate.strToU8
  const xml = (t) =>
    t
      .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
  const content = pages
    .map((t) =>
      t
        .split('\n')
        .map(
          (line) =>
            '<w:p><w:r><w:t xml:space="preserve">' +
            xml(line) +
            '</w:t></w:r></w:p>',
        )
        .join(''),
    )
    .join('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
  return fflate.zipSync({
    '[Content_Types].xml': bytes(
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
    ),
    '_rels/.rels': bytes(
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    ),
    'word/document.xml': bytes(
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' +
        content +
        '</w:body></w:document>',
    ),
  })
}
async function renderOutput(op, file, value, progress) {
  const source = await reader(file)
  const texts = [],
    zip = {},
    doc = await PDFDocument.create()
  let size = 0
  try {
    const request = { tool: op, sources: [{ count: source.numPages }] }
    if (PaperworkCore.tools[op].action === 'raster') request.dpi = Number(value)
    const plan = PaperworkCore.plan(request)
    for (const step of plan.pages) {
      const i = step.index + 1
      progress('Processing page ' + i + ' of ' + source.numPages)
      const p = await source.getPage(i)
      if (op === 'word' || op === 'text') {
        const txt = await p.getTextContent()
        texts.push(
          txt.items
            .map((t) => t.str + (t.hasEOL ? '\n' : ' '))
            .join('')
            .trim(),
        )
      } else {
        const canvas = await draw(p, plan.dpi)
        const blob = await new Promise((r) =>
          canvas.toBlob(
            r,
            op === 'png' ? 'image/png' : 'image/jpeg',
            plan.quality,
          ),
        )
        canvas.width = canvas.height = 0
        if (!blob) throw Error('Image rendering failed.')
        const bytes = new Uint8Array(await blob.arrayBuffer())
        size += bytes.length
        if (size > 96 * 1024 * 1024)
          throw Error('Result too large. Try a smaller document or resolution.')
        if (op === 'compress') {
          const { width, height } = p.getViewport({ scale: 1 })
          doc
            .addPage([width, height])
            .drawImage(await doc.embedJpg(bytes), { x: 0, y: 0, width, height })
        } else if (!plan.archive) return resultFile(bytes, plan.format)
        else zip[step.name] = bytes
      }
      p.cleanup()
    }
    if (op === 'text' || op === 'word') {
      if (!texts.some(Boolean))
        throw Error('No selectable text. Scans need OCR in the desktop app.')
      return op === 'word'
        ? resultFile(wordDocument(texts), 'docx')
        : resultFile(texts.join('\n\n'), 'txt')
    }
    if (op === 'compress') {
      const data = await doc.save()
      if (data.length >= file.size)
        throw Error('The original is already smaller. Keep it as is.')
      return resultFile(data, 'pdf')
    }
    return resultFile(fflate.zipSync(zip, { level: 0 }), 'zip')
  } finally {
    await source.destroy()
  }
}

// Page sorting reuses one reader. A merge releases each input after its cover.
function browserThumbnails(operation) {
  let source, previous
  async function release() {
    const current = source
    source = previous = null
    if (current) await current.destroy()
  }
  return thumbnailList(async (file, index) => {
    if (file !== previous) {
      await release()
      source = await reader(file)
      previous = file
    }
    let page, canvas
    try {
      page = await source.getPage(index + 1)
      const size = page.getViewport({ scale: 1 })
      canvas = await draw(page, 72 * 144 / Math.max(size.width, size.height))
      return [canvas.toDataURL('image/png')]
    } finally {
      if (canvas) canvas.width = canvas.height = 0
      page?.cleanup()
      if (operation !== 'order') await release()
    }
  }, release)
}
