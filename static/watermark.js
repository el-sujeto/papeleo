// Both UIs render an actual stamped PDF page using their export adapter.
function watermarkEditor({host, renderPage, changed}) {
  const panel = document.createElement('div')
  panel.className = 'wm'
  panel.innerHTML = `
    <div class="wm-stage">
      <div class="wm-sheet"><img hidden alt="Watermark preview"><span>Choose a PDF to preview</span></div>
      <div class="wm-nav">
        <button type="button" aria-label="Previous page" disabled>‹</button>
        <span aria-live="polite">Live preview</span>
        <button type="button" aria-label="Next page" disabled>›</button>
      </div>
    </div>
    <div class="wm-options">
      <label>Watermark text<input name="label" required maxlength="160" placeholder="Draft"></label>
      <div class="wm-pair">
        <label>Color<input name="color" type="color"></label>
        <label>Position<select name="position">
          <option value="center">Center</option><option value="top">Top</option>
          <option value="bottom">Bottom</option><option value="left">Left</option><option value="right">Right</option>
        </select></label>
      </div>
      <label>Opacity <span></span><input type="range" min="1" max="100" name="opacity"></label>
      <label>Angle <span></span><input type="range" min="-180" max="180" name="angle"></label>
      <label>Size <span></span><input type="range" min="8" max="144" name="size"></label>
      <button type="button" class="wm-reset">Reset to defaults</button>
    </div>`
  host.append(panel)
  const field = name => panel.querySelector('[name="' + name + '"]')
  const image = panel.querySelector('img')
  const note = panel.querySelector('.wm-sheet span')
  const counter = panel.querySelector('.wm-nav span')
  const [back, next] = panel.querySelectorAll('.wm-nav button')
  let file, index = 0, count = 0, revision = 0, timer, busy = false, queued = false
  function settings() {
    return PaperworkCore.watermark({
      color: field('color').value, opacity: field('opacity').valueAsNumber,
      angle: field('angle').valueAsNumber, size: field('size').valueAsNumber,
      position: field('position').value,
    })
  }
  function navigation() {
    back.disabled = index === 0
    next.disabled = index + 1 >= count
    counter.textContent = count ? 'Page ' + (index + 1) + ' of ' + count : 'Live preview'
  }
  async function paint() {
    if (!panel.isConnected || !file) return
    if (busy) { queued = true; return }
    busy = true
    const id = revision
    try {
      const label = field('label').value.trim()
      if (!label) throw Error('Enter watermark text.')
      const result = await renderPage(file, index, label, settings())
      if (id !== revision || !panel.isConnected) return
      count = result.count
      image.src = 'data:image/png;base64,' + result.preview
      image.hidden = true
      await image.decode()
      if (id !== revision) return
      image.hidden = false
      note.hidden = true
      navigation()
    } catch (error) {
      if (id === revision) {
        image.hidden = true
        note.hidden = false
        note.textContent = error.message || 'Preview unavailable.'
      }
    } finally {
      busy = false
      if (queued) { queued = false; paint() }
    }
  }
  function update() {
    revision++
    clearTimeout(timer)
    queued = false
    for (const [key, unit] of [['opacity','%'],['angle','°'],['size',' pt']]) {
      field(key).previousElementSibling.textContent = field(key).value + unit
    }
    navigation()
    if (!file) return
    note.textContent = 'Updating…'
    note.hidden = false
    timer = setTimeout(paint, 160)
  }
  function reset() {
    field('label').value = 'Draft'
    for (const [key, value] of Object.entries(PaperworkCore.watermark())) field(key).value = value
    update()
  }
  reset()
  panel.oninput = () => { changed(); update() }
  panel.querySelector('.wm-reset').onclick = () => { changed(); reset() }
  back.onclick = () => { index--; update() }
  next.onclick = () => { index++; update() }
  return {
    settings, input: field('label'),
    load(source) {
      file = source
      count = index = 0
      image.hidden = true
      image.removeAttribute('src')
      update()
    }
  }
}

function addCredit() {
  const footer = document.createElement('footer')
  footer.className = 'credit'
  const credit = document.createElement('button')
  credit.type = 'button'
  credit.textContent = 'Made by el sujeto'
  const joke = document.createElement('p')
  joke.hidden = true
  joke.lang = 'es'
  joke.textContent = '¿No ordenaste tu papeleo anoche?'
  credit.onclick = () => {
    joke.hidden = !joke.hidden
    if (!joke.hidden) joke.scrollIntoView({block: 'nearest'})
  }
  footer.append(credit, joke)
  document.querySelector('main').append(footer)
  return footer
}
