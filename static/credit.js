function addCredit() {
  const footer = document.createElement('footer')
  footer.className = 'credit'
  footer.innerHTML = `
    <button type="button" aria-controls="memo" aria-expanded="false">Made by el sujeto</button>
    <aside id="memo" lang="es" hidden>
      <div>Expediente 2319 <span>Pendiente</span></div>
      <p>Wazowski… no ordenaste tu papeleo anoche.</p>
      <p>Te estoy vigilando. <em>Siempre vigilando.</em></p>
      <small>— Roz</small>
    </aside>`
  const credit = footer.querySelector('button')
  const memo = footer.querySelector('aside')
  credit.onclick = () => {
    memo.hidden = !memo.hidden
    credit.setAttribute('aria-expanded', String(!memo.hidden))
    if (!memo.hidden) memo.scrollIntoView({block: 'nearest'})
  }
  document.querySelector('main').append(footer)
  return footer
}
