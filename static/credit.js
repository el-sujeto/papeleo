function addCredit() {
  const footer = document.createElement('footer')
  footer.className = 'credit'
  const credit = document.createElement('button')
  credit.type = 'button'
  credit.setAttribute('aria-live', 'polite')
  function showLine(revealed) {
    credit.lang = revealed ? 'es' : 'en'
    credit.textContent = revealed ? 'no ordenaste tu papeleo anoche.' : 'Made by el sujeto'
  }
  showLine(false)
  credit.onclick = () => showLine(credit.lang !== 'es')
  footer.append(credit)
  document.querySelector('main').append(footer)
  return footer
}
