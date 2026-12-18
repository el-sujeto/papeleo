const atlas = ['Coast', 'Forest', 'Desert']
const journal = ['Lake', 'Canyon']
const colors = ['#d95d35', '#278662', '#ae6711', '#277caa', '#854d86']
async function sample(titles, fillable = false) {
  const { PDFDocument, rgb } = PDFLib
  const doc = await PDFDocument.create()
  for (const title of titles) {
    const n = atlas.concat(journal).indexOf(title)
    const ink = colors[n]
      .slice(1)
      .match(/../g)
      .map((x) => parseInt(x, 16) / 255)
    const page = doc.addPage([400, 520])
    page.drawRectangle({
      x: 25,
      y: 245,
      width: 350,
      height: 250,
      color: rgb(...ink),
    })
    page.drawText('0' + (n + 1), {
      x: 50,
      y: 335,
      size: 100,
      color: rgb(1, 1, 1),
    })
    page.drawText(title, { x: 30, y: 180, size: 38 })
    page.drawText((n < 3 ? 'Atlas' : 'Journal') + '   /   Field notes', {
      x: 30,
      y: 150,
      size: 14,
    })
    if (fillable && n === 0) {
      const f = doc.getForm().createTextField('Traveler')
      page.drawText('Traveler', { x: 30, y: 101, size: 12 })
      f.addToPage(page, { x: 30, y: 60, width: 320, height: 32 })
    }
  }
  return doc
}
