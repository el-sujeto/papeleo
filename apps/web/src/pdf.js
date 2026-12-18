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
async function produce(op, files, order, value, apply, progress) {
  const rule = PaperworkCore.tools[op]
  if (!rule) throw Error('Unknown tool.')
  if (['raster', 'text', 'word', 'compress'].includes(rule.action)) {
    return renderOutput(op, files[0], value, progress)
  }
  const inputs = rule.multiple ? order.map((i) => files[i]) : [files[0]]
  const docs = []
  const request = { tool: op, sources: [] }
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
      const mark = op === 'watermark',
        text = mark ? value : String(i + 1)
      const { x, y, width, height } = page.getCropBox(),
        angle = page.getRotation().angle
      const a = (angle * Math.PI) / 180
      const w = angle % 180 ? height : width,
        h = angle % 180 ? width : height
      const size = mark
        ? Math.min(48, (w * 0.9) / face.widthOfTextAtSize(text, 1))
        : 12
      const dx = -face.widthOfTextAtSize(text, size) / 2,
        dy = mark ? 0 : 18 - h / 2
      page.drawText(text, {
        x: x + width / 2 + dx * Math.cos(a) - dy * Math.sin(a),
        y: y + height / 2 + dx * Math.sin(a) + dy * Math.cos(a),
        rotate: degrees(angle),
        size,
        font: face,
        opacity: mark ? 0.35 : 1,
      })
    })
  } else throw Error('Unsupported tool.')
  return resultFile(await doc.save(), plan.format)
}
