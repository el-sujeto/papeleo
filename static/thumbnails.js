// One renderer per open tool. Keys follow the File and source page, never the row.
function thumbnailList(renderPDF, dispose = () => {}) {
  const sources = new WeakMap(), cache = new Map(), queue = new Map()
  let serial = 0, running = false, closed = false
  function key(file, page) {
    if (!sources.has(file)) sources.set(file, ++serial)
    return sources.get(file) + ':' + page
  }
  function cachePage(id, src) {
    cache.delete(id)
    cache.set(id, src)
    if (cache.size > 64) cache.delete(cache.keys().next().value)
  }
  async function pump() {
    if (running || closed) return
    running = true
    try {
      while (queue.size && !closed) {
        const [img, item] = queue.entries().next().value
        queue.delete(img)
        if (!img.isConnected) continue
        const {file, page, image} = item
        const id = key(file, page)
        try {
          if (!cache.has(id)) {
            const images = image ? [await imageThumb(file)] : await renderPDF(file, page)
            if (closed) break
            images.forEach((src, i) => cachePage(key(file, page + i), src))
          }
          if (img.isConnected && cache.has(id)) {
            img.src = cache.get(id)
            cachePage(id, img.src)
          }
        } catch {
          // A preview failure must never prevent sorting or exporting the input.
          if (img.isConnected) img.alt = '—'
        }
      }
    } finally {
      running = false
      if (closed) await dispose()
    }
  }
  const items = new WeakMap()
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      const img = entry.target
      if (entry.isIntersecting) {
        if (!img.hasAttribute('src')) queue.set(img, items.get(img))
      } else {
        queue.delete(img)
        img.removeAttribute('src')
      }
    }
    pump()
  }, { rootMargin: '100px 0px' })
  function reset() {
    observer.disconnect()
    queue.clear()
  }
  return {
    add(file, page = 0, image = false) {
      const img = new Image()
      img.className = 'thumb'
      img.alt = ''
      img.decoding = 'async'
      img.draggable = false
      items.set(img, {file, page, image})
      observer.observe(img)
      return img
    },
    seed(file, sources) {
      sources.forEach((src, i) => cachePage(key(file, i), src))
    },
    reset,
    close() {
      closed = true
      reset()
      cache.clear()
      if (!running) dispose()
    }
  }
}

async function imageThumb(file) {
  const bitmap = await createImageBitmap(file)
  try {
    const scale = Math.min(1, 128 / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(bitmap.width * scale))
    canvas.height = Math.max(1, Math.round(bitmap.height * scale))
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/png')
  } finally { bitmap.close() }
}

// Keep the number of row controls bounded even for very long documents.
function orderWindow(parent, length, focus, redraw) {
  const limit = 48
  const start = Math.floor(Math.max(0, Math.min(focus, length - 1)) / limit) * limit
  const end = Math.min(start + limit, length)
  if (length > limit) {
    const nav = document.createElement('div')
    nav.className = 'thumb-nav'
    for (const [label, target] of [['Previous', start - limit], ['Next', end]]) {
      const button = document.createElement('button')
      button.type = 'button'
      button.textContent = label
      button.disabled = target < 0 || target >= length
      button.onclick = () => { redraw(target); parent.scrollTop = 0; parent.parentElement.scrollTop = 0 }
      nav.append(button)
      if (label === 'Previous') nav.append((start + 1) + '–' + end + ' of ' + length)
    }
    parent.append(nav)
  }
  return {start, end}
}
