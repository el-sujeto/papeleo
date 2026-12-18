function addCredit() {
  const footer = document.createElement('footer')
  footer.className = 'credit'
  footer.innerHTML = `
    <button type="button" aria-controls="memo" aria-expanded="false">Made by el sujeto</button>
    <aside id="memo" lang="es" hidden>
      <div>Expediente 0042 <span>Pendiente</span></div>
      <p>Tu papeleo de anoche acaba de pedir vacaciones.</p>
      <p>Lleva más tiempo aquí <em>que tú.</em></p>
      <small>— Dirección de Archivo</small>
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
