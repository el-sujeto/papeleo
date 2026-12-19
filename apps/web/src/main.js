const $ = (s) => document.querySelector(s)
const categories = ['All tools', 'Organize', 'Edit', 'Convert']

const tools = [
  [
    'merge',
    1,
    'Merge PDF',
    'Combine multiple PDFs into one document.',
    'M24 24l8 8 8-8M32 32V15M24 41h16',
  ],
  [
    'order',
    1,
    'Organize PDF',
    'Reorder, extract or remove pages.',
    'M21 21h7v7h-7zM36 21h7v7h-7zM21 36h7v7h-7zM36 36h7v7h-7z',
    'Page order, e.g. 3,1-2,5',
  ],
  [
    'forms',
    2,
    'Fill PDF forms',
    'Edit text fields and checkboxes.',
    'M22 20h19M22 27h10M22 40l2-7 16-16 5 5-16 16Z',
  ],
  [
    'rotate',
    1,
    'Rotate PDF',
    'Turn every page clockwise.',
    'M21 27a12 12 0 1 1 2 12M21 17v10h10',
    ['Degrees clockwise', '90', '180', '270'],
  ],
  [
    'watermark',
    2,
    'Watermark PDF',
    'Stamp a translucent label on every page.',
    'A',
    'Watermark text',
  ],
  ['number', 2, 'Page numbers', 'Number pages at the bottom center.', '#'],
  [
    'split',
    1,
    'Split PDF',
    'Save each page as a PDF in a ZIP.',
    'M20 30h4m6 0h4m6 0h4M32 22V12m-5 5 5-5 5 5M32 38v10m-5-5 5 5 5-5',
  ],
  [
    'images',
    3,
    'Images to PDF',
    'Combine JPEG or PNG files.',
    'M19 41l10-13 6 8 5-6 6 11ZM40 21a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  ],
  [
    'png',
    3,
    'PDF to PNG',
    'Export lossless images, up to 10 MP per page.',
    'P',
    ['Resolution (DPI)', '150', '300', '96'],
  ],
  [
    'jpg',
    3,
    'PDF to JPG',
    'Export JPEG images, up to 10 MP per page.',
    'J',
    ['Resolution (DPI)', '150', '300', '96'],
  ],
  [
    'word',
    3,
    'PDF to Word',
    'Export selectable text to DOCX. Images and layout are omitted.',
    'W',
  ],
  ['text', 3, 'Extract text', 'Save selectable text to a text file.', 'T'],
  [
    'flatten',
    2,
    'Flatten forms',
    'Make interactive form fields permanent.',
    'M20 25l12-7 12 7-12 7zM20 32l12 7 12-7M20 38l12 7 12-7',
  ],
  [
    'compress',
    2,
    'Compress scans',
    'Rebuild pages as JPEGs. Removes searchable text, links and forms.',
    'M20 18l9 9m-9 0h9v-9M44 42l-9-9m9 0h-9v9',
  ],
]
tools.unshift(tools.splice(1, 1)[0])
function art(tool) {
  const color = [
    '#ff916a',
    '#c7adff',
    '#84dbbd',
    '#ffda75',
    '#91bdff',
    '#91bdff',
    '#ffaecc',
    '#c7adff',
  ][tools.indexOf(tool) % 8]
  const mark = tool[4]
  return `<svg width="64" height="62" viewBox="0 0 64 62" fill="none" stroke="#252624" stroke-linejoin="round" stroke-linecap="round" stroke-width="2.2" aria-hidden="true">
 <rect x="9" y="9" width="38" height="46" rx="5" transform="rotate(-13 28 32)" fill="${color}"/>
 <path d="M17 5H41L53 17V49Q53 54 48 54H17Q12 54 12 49V10Q12 5 17 5Z" fill="white"/>
 <path d="M41 5V17H53Z" fill="${color}"/>
 ${mark.length === 1 ? `<text x="32" y="40" font-weight="bold" font-size="24" text-anchor="middle" fill="#222" stroke="none">${mark}</text>` : `<path d="${mark}" stroke-width="2.6"/>`}
 </svg>`
}
let category = 0
function render() {
  $('nav').replaceChildren()
  categories.forEach((name, i) => {
    const button = document.createElement('button')
    button.textContent = name
    if (i === category) button.className = 'active'
    button.onclick = () => {
      category = i
      render()
    }
    $('nav').append(button)
  })
  $('#grid').replaceChildren()
  for (const tool of tools) {
    if (category && category !== tool[1]) continue
    if (
      !tool
        .slice(2, 4)
        .join(' ')
        .toLowerCase()
        .includes($('#query').value.trim().toLowerCase())
    )
      continue
    const card = document.createElement('button')
    card.className = 'card'
    card.innerHTML =
      art(tool) +
      '<b>' +
      tool[2] +
      '</b><span class="hint">' +
      tool[3] +
      '</span>'
    card.onclick = () => openTool(tool)
    $('#grid').append(card)
  }
  if (!$('#grid').children.length)
    $('#grid').textContent = 'No matching tools in this category.'
}
$('#query').oninput = render
document.onkeydown = (e) => {
  if (e.key === '/' && !$('dialog').open && e.target !== $('#query')) {
    e.preventDefault()
    $('#query').focus()
  }
}
render()
const dialog = $('dialog'),
  go = $('#go'),
  statusLine = $('[role=status]')
let url,
  revision = 0
function clear() {
  revision++
  if (url) URL.revokeObjectURL(url)
  url = null
  statusLine.textContent = ''
  $('#output').replaceChildren()
}
const pick = $('#pick'),
  sampleBtn = $('#example')
$('#close').onclick = () => dialog.close()
dialog.onclose = () => {
  clear()
  pick.value = ''
  pick.onchange = sampleBtn.onclick = $('form').onsubmit = null
  $('#fields').replaceChildren()
  $('#settings').replaceChildren()
  $('#files').replaceChildren()
}
function message(e) {
  if (/encrypt|password/i.test(e.message))
    return 'Unlock the PDF before using this tool.'
  if (/WinAnsi/.test(e.message))
    return 'The built-in font cannot display those characters. Try Latin text.'
  if (
    /^(Result too|The original|No selectable|No supported|Use a |Choose a )/.test(
      e.message,
    )
  )
    return e.message
  return 'Could not process this file. Check its format and try a smaller, unlocked document.'
}
function openTool(tool) {
  clear()
  const [op, , name, desc, , setting] = tool
  const rule = PaperworkCore.tools[op]
  const multiple = !!rule.multiple
  let order = [],
    files = [],
    input,
    apply = () => {}
  $('h2').textContent = name
  $('#desc').textContent = desc
  pick.accept =
    op === 'images' ? 'image/png,image/jpeg' : '.pdf,application/pdf'
  pick.multiple = multiple
  $('#drop span').textContent =
    op === 'images' ? 'Choose images' : multiple ? 'Choose PDFs' : 'Choose PDF'
  sampleBtn.hidden = op === 'images'
  sampleBtn.textContent = multiple ? 'Use two sample PDFs' : 'Use sample PDF'
  go.textContent =
    op === 'split'
      ? 'Create ZIP'
      : op === 'word'
        ? 'Create DOCX'
        : op === 'text'
          ? 'Extract text'
          : op === 'png' || op === 'jpg'
            ? 'Export images'
            : 'Create PDF'
  go.disabled = true
  $('#fields').className = ''
  let mark
  if (op === 'watermark') {
    mark = watermarkEditor({host: $('#settings'), renderPage: previewRenderer(), changed: clear})
    input = mark.input
  } else if (setting && op !== 'order') {
    const label = document.createElement('label')
    label.textContent = Array.isArray(setting) ? setting[0] : setting
    input = document.createElement(Array.isArray(setting) ? 'select' : 'input')
    if (Array.isArray(setting))
      for (const v of setting.slice(1)) input.add(new Option(v, v))
    else {
      input.value = 'Draft'
      input.maxLength = 50
      input.required = true
    }
    input.oninput = clear
    label.append(input)
    $('#settings').append(label)
  }
  const thumbs = browserThumbnails(op)
  dialog.addEventListener('close', thumbs.close, { once: true })
  function showOrder(focus = 0) {
    const target = $('#fields')
    const scroll = target.scrollTop
    target.className = 'pages'
    target.replaceChildren()
    thumbs.reset()
    const {start, end} = orderWindow(target, order.length, focus, showOrder)
    order.slice(start, end).forEach((n, j) => {
      const i = start + j
      const row = document.createElement('div')
      const title = document.createElement('span')
      title.textContent = multiple ? files[n].name : 'Page ' + (n + 1)
      row.append(thumbs.add(files[multiple ? n : 0], multiple ? 0 : n, op === 'images'), title)
      for (const [text, change] of [
        ['Up', -1],
        ['Down', 1],
        ['×', 0],
      ]) {
        const action = document.createElement('button')
        action.type = 'button'
        action.textContent = text
        action.setAttribute(
          'aria-label',
          (change ? 'Move ' + text : 'Remove') + ' ' + title.textContent,
        )
        action.disabled =
          order.length === 1 || i + change < 0 || i + change >= order.length
        action.onclick = () => {
          clear()
          order.splice(i, 1)
          if (change) order.splice(i + change, 0, n)
          showOrder(i + change)
        }
        row.append(action)
      }
      target.append(row)
    })
    target.scrollTop = scroll
    go.disabled = order.length < (rule.minimum || 1)
    if (go.disabled) statusLine.textContent = 'Select another PDF to merge.'
  }
  function formInputs(doc) {
    const edits = []
    for (const field of doc.getForm().getFields()) {
      if (field.isReadOnly()) continue
      const box = document.createElement('input')
      const key = field.getName()
      const label = document.createElement('label')
      label.textContent = key
      if (field instanceof PDFLib.PDFTextField) {
        box.value = field.getText() || ''
        if (field.getMaxLength()) box.maxLength = field.getMaxLength()
        edits.push((form) => form.getTextField(key).setText(box.value))
      } else if (field instanceof PDFLib.PDFCheckBox) {
        box.type = 'checkbox'
        box.checked = field.isChecked()
        edits.push((form) =>
          box.checked
            ? form.getCheckBox(key).check()
            : form.getCheckBox(key).uncheck(),
        )
      } else continue
      label.append(box)
      box.oninput = clear
      $('#fields').append(label)
    }
    if (!edits.length)
      throw Error('No supported text fields or checkboxes were found.')
    apply = (form) => edits.forEach((fn) => fn(form))
  }
  async function load(incoming, replace = false) {
    if (!incoming.length) return
    clear()
    const id = revision
    go.disabled = true
    $('#fields').replaceChildren()
    files =
      multiple && !replace
        ? order.map((i) => files[i]).concat(incoming)
        : incoming
    order = files.map((_, i) => i)
    $('#files').textContent = multiple ? '' : files[0].name
    try {
      if (files.reduce((a, f) => a + f.size, 0) > 90 * 1024 * 1024)
        throw Error('Use a smaller selection (90 MB limit).')
      if (multiple) {
        showOrder()
        return
      }
      if (mark) mark.load(files[0])
      if (op === 'order' || op === 'forms') {
        const doc = await readPDF(files[0])
        if (id !== revision) return
        if (op === 'order') {
          order = doc.getPageIndices()
          showOrder()
        } else formInputs(doc)
      }
      go.disabled = false
    } catch (e) {
      if (id === revision) statusLine.textContent = message(e)
    }
  }
  pick.onchange = () => {
    load([...pick.files])
    pick.value = ''
  }
  sampleBtn.onclick = async () => {
    const id = revision
    const examples = []
    for (const names of multiple ? [atlas, journal] : [atlas]) {
      const doc = await sample(names, op === 'forms' || op === 'flatten')
      examples.push(
        new File(
          [await doc.save()],
          names === atlas ? 'Atlas.pdf' : 'Journal.pdf',
          { type: 'application/pdf' },
        ),
      )
    }
    if (id === revision) load(examples, true)
  }
  $('form').onsubmit = async (e) => {
    e.preventDefault()
    clear()
    const id = revision
    go.disabled = true
    const progress = (t) => {
      if (id === revision) statusLine.textContent = t
    }
    progress('Working on this device…')
    try {
      const file = await produce(
        op,
        files,
        order.slice(),
        input?.value.trim(),
        apply,
        progress,
        mark?.settings(),
      )
      if (revision !== id) return
      url = URL.createObjectURL(file)
      const ext = file.name.split('.').pop().toUpperCase()
      progress('Ready · ' + (file.size / 1024).toFixed(1) + ' KB')
      if (ext === 'PDF') {
        const view = document.createElement('a')
        view.href = url
        view.className = 'view'
        view.textContent = 'Open PDF'
        view.target = '_blank'
        view.rel = 'noopener'
        $('#output').append(view)
      }
      const save = document.createElement('a')
      save.href = url
      save.textContent = 'Save ' + ext
      save.download = file.name
      $('#output').append(save)
      if (navigator.canShare?.({ files: [file] })) {
        const share = document.createElement('button')
        share.type = 'button'
        share.textContent = 'Share'
        share.onclick = () => navigator.share({ files: [file] }).catch(() => {})
        $('#output').append(share)
      }
      $('#output').scrollIntoView({ block: 'nearest' })
    } catch (err) {
      progress(message(err))
    } finally {
      if (dialog.open && files.length)
        go.disabled = order.length < (rule.minimum || 1)
    }
  }
  dialog.showModal()
}

const notices = document.createElement('a')
notices.href = 'licenses.txt'
notices.textContent = 'Open-source licenses'
notices.target = '_blank'
notices.rel = 'noopener'
addCredit().append(document.createElement('br'), notices)

// Browsers without a native install prompt keep the platform instructions.
const install = document.querySelector('#install')
if (navigator.standalone) install.hidden = true
window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault()
  install.querySelector('summary').onclick = async click => {
    click.preventDefault()
    click.currentTarget.onclick = null
    try {
      await event.prompt()
      if ((await event.userChoice).outcome === 'accepted') install.hidden = true
    } catch {
      install.open = true
    }
  }
})
window.addEventListener('appinstalled', () => { install.hidden = true })
