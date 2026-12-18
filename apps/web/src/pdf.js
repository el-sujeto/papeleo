const { PDFDocument, degrees, StandardFonts } = PDFLib
async function readPDF(file) {
  return PDFDocument.load(await file.arrayBuffer(), { updateMetadata: false })
}
function resultFile(data, ext) {
  const types = {
    pdf: 'application/pdf',
    zip: 'application/zip',
    jpg: 'image/jpeg',
    png: 'image/png',
    txt: 'text/plain',
    docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  }
  return new File([data], 'Paperwork.' + ext, { type: types[ext] })
}
// Keep the sample generator and the browser UI separate from the editing engine.
async function produce(op, files, order, value, apply, progress, watermark) {
  const rule = PaperworkCore.tools[op]
  if (!rule) throw Error('Unknown tool.')
  if (['raster', 'text', 'word', 'compress'].includes(rule.action)) {
    return renderOutput(op, files[0], value, progress)
  }
  const inputs = rule.multiple ? order.map((i) => files[i]) : [files[0]]
  const docs = []
  const request = { tool: op, sources: [], watermark }
  for (const input of inputs) {
    if (op === 'images') {
      request.sources.push({ count: 1 })
    } else {
      const doc = await readPDF(input)
      docs.push(doc)
      request.sources.push({
        count: doc.getPageCount(),
        rotations: doc.getPages().map((p) => p.getRotation().angle),
      })
    }
  }
  if (op === 'order')
    request.selection = order.map((index) => ({ source: 0, index }))
  if (op === 'rotate') request.rotation = Number(value)
  const plan = PaperworkCore.plan(request)
  let doc = docs[0]
  if (plan.action === 'compose') {
    if (op === 'images') {
      doc = await PDFDocument.create()
      for (const step of plan.pages) {
        const bytes = await inputs[step.source].arrayBuffer()
        const img =
          new Uint8Array(bytes)[0] === 137
            ? await doc.embedPng(bytes)
            : await doc.embedJpg(bytes)
        const { width, height } = img.scale(
          Math.min(1, 1440 / Math.max(img.width, img.height)),
        )
        doc
          .addPage([width, height])
          .drawImage(img, { x: 0, y: 0, width, height })
      }
    } else {
      if (op !== 'rotate') {
        doc = await PDFDocument.create()
        // Copy consecutive references together to retain shared fonts and images.
        for (let i = 0; i < plan.pages.length; ) {
          const source = plan.pages[i].source,
            indices = []
          while (i < plan.pages.length && plan.pages[i].source === source)
            indices.push(plan.pages[i++].index)
          for (const page of await doc.copyPages(docs[source], indices))
            doc.addPage(page)
        }
      }
      for (const [i, page] of doc.getPages().entries())
        page.setRotation(degrees(plan.pages[i].rotation))
    }
  } else if (plan.action === 'split') {
    const zip = {}
    for (const step of plan.pages) {
      const single = await PDFDocument.create()
      single.addPage((await single.copyPages(doc, [step.index]))[0])
      zip[step.name] = await single.save()
    }
    return resultFile(fflate.zipSync(zip, { level: 0 }), 'zip')
  } else if (plan.action === 'forms') apply(doc.getForm())
  else if (plan.action === 'flatten') {
    doc.getForm().flatten()
    for (const page of doc.getPages()) {
      const annotations = page.node.Annots()
      if (!annotations) continue
      for (let i = annotations.size() - 1; i >= 0; i--) {
        if (!doc.context.lookup(annotations.get(i))) annotations.remove(i)
      }
    }
  } else if (plan.action === 'stamp') {
    const face = await doc.embedFont(StandardFonts.HelveticaBold)
    doc.getPages().forEach((page, i) => {
      if (op === 'watermark') {
        drawMark(page, face, value, plan.watermark)
        return
      }
      const text = String(i + 1)
      const { x, y, width, height } = page.getCropBox()
      const angle = page.getRotation().angle
      const a = angle * Math.PI / 180
      const dx = -face.widthOfTextAtSize(text, 12) / 2
      const dy = 18 - (angle % 180 ? width : height) / 2
      page.drawText(text, {
        x: x + width / 2 + dx * Math.cos(a) - dy * Math.sin(a),
        y: y + height / 2 + dx * Math.sin(a) + dy * Math.cos(a),
        rotate: degrees(angle), size: 12, font: face,
      })
    })
  } else throw Error('Unsupported tool.')
  return resultFile(await doc.save(), plan.format)
}

function drawMark(page, face, text, style) {
  const { x, y, width, height } = page.getCropBox()
  const rotation = page.getRotation().angle
  const w = rotation % 180 ? height : width
  const h = rotation % 180 ? width : height
  const spot = PaperworkCore.place(style, w, h, face.widthOfTextAtSize(text, 1))
  const angle = rotation + style.angle
  const a = rotation * Math.PI / 180
  const b = angle * Math.PI / 180
  const dx = spot.x - w / 2, dy = h / 2 - spot.y
  const left = -face.widthOfTextAtSize(text, spot.size) / 2
  const baseline = -spot.size * .35
  page.drawText(text, {
    x: x + width / 2 + dx * Math.cos(a) - dy * Math.sin(a) + left * Math.cos(b) - baseline * Math.sin(b),
    y: y + height / 2 + dx * Math.sin(a) + dy * Math.cos(a) + left * Math.sin(b) + baseline * Math.cos(b),
    rotate: degrees(angle), size: spot.size, font: face, opacity: style.opacity / 100,
    color: PDFLib.rgb(...style.color.slice(1).match(/../g).map(s => parseInt(s, 16) / 255)),
  })
}

// Copy just the active page and use the exact same drawing path as export.
function previewRenderer() {
  let previous, source
  return async (file, index, label, style) => {
    if (previous !== file) {
      source = await readPDF(file)
      previous = file
    }
    const proof = await PDFDocument.create()
    const [page] = await proof.copyPages(source, [index])
    proof.addPage(page)
    drawMark(page, await proof.embedFont(StandardFonts.HelveticaBold), label, style)
    const pdf = await reader(resultFile(await proof.save(), 'pdf'))
    try {
      const first = await pdf.getPage(1)
      const { width, height } = first.getViewport({ scale: 1 })
      const canvas = await draw(first, 72 * 900 / Math.max(width, height))
      const preview = canvas.toDataURL('image/png').split(',')[1]
      canvas.width = canvas.height = 0
      return { count: source.getPageCount(), preview }
    } finally {
      await pdf.destroy()
    }
  }
}
