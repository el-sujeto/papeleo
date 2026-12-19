const $=s=>document.querySelector(s)
const categories=['All tools','Organize','Optimize','Convert','Edit','Security']
const dpi=['Resolution (DPI)','300','150','600']
const tools=[
['merge',1,'Merge PDF','Combine multiple PDFs into one document.','M24 24l8 8 8-8M32 32V15M24 41h16'],
['split',1,'Split PDF','Save each page as a separate PDF in a ZIP.','M20 30h4m6 0h4m6 0h4M32 22V12m-5 5 5-5 5 5M32 38v10m-5-5 5 5 5-5'],
['compress',2,'Compress PDF','Reduce file size with control over image quality.','M20 18l9 9m-9 0h9v-9M44 42l-9-9m9 0h-9v9',['Compression','Lossless','Smaller • resample images']],
['order',1,'Organize PDF','Reorder, extract or remove pages by number.','M21 21h7v7h-7zM36 21h7v7h-7zM21 36h7v7h-7zM36 36h7v7h-7z','Page order, e.g. 3,1-2,5'],
['word',3,'PDF to Word','Create an editable DOCX or preserve the page as an image.','W',['Output','Editable','Appearance • page images']],
['office',3,'Word to PDF','Convert a DOCX using local LibreOffice.','W'],
['png',3,'PDF to PNG','Export crisp, lossless images of your pages.','M19 41l10-13 6 8 5-6 6 11ZM40 21a3 3 0 1 1-6 0 3 3 0 1 1 6 0',dpi],
['forms',4,'Fill PDF forms','Edit text, checkboxes and choices in interactive forms.','M22 20h19M22 27h10M22 40l2-7 16-16 5 5-16 16Z'],
['images',3,'Images to PDF','Turn PNG or JPEG files into a single PDF.','M19 41l10-13 6 8 5-6 6 11ZM40 21a3 3 0 1 1-6 0 3 3 0 1 1 6 0'],
['rotate',1,'Rotate PDF','Turn every page clockwise.','M21 27a12 12 0 1 1 2 12M21 17v10h10',['Degrees clockwise','90','180','270']],
['ocr',2,'OCR PDF','Make English scans searchable with Tesseract.','M20 25v-6h6M38 19h6v6M20 35v6h6M44 35v6h-6M18 30h28'],
['protect',5,'Protect PDF','Add a password with AES-256 encryption.','M22 28h20v15H22ZM26 28v-5a6 6 0 0 1 12 0v5M32 34v4','New password'],
['unlock',5,'Unlock PDF','Remove encryption using your password.','M22 28h20v15H22ZM26 28v-5a6 6 0 0 1 12 0M32 34v4','Current password'],
['jpg',3,'PDF to JPG','Save pages as high-quality JPEG images.','J',dpi],
['text',3,'Extract text','Save selectable text as a UTF-8 file.','T'],
['watermark',4,'Watermark PDF','Stamp a translucent label on every page.','A','Watermark text'],
['number',4,'Page numbers','Number pages at the bottom center.','#'],
['flatten',4,'Flatten PDF','Make form fields and annotations permanent.','M20 25l12-7 12 7-12 7zM20 32l12 7 12-7M20 38l12 7 12-7'],
['clean',5,'Clear metadata','Remove document properties and XMP metadata.','M21 26h22M25 26l2 17h10l2-17M29 22h6']
]
function art(tool){
 const color=['#ff916a','#c7adff','#84dbbd','#ffda75','#91bdff','#91bdff','#ffaecc','#c7adff'][tools.indexOf(tool)%8]
 const mark=tool[4]
 return `<svg width="64" height="62" viewBox="0 0 64 62" fill="none" stroke="#252624" stroke-linejoin="round" stroke-linecap="round" stroke-width="2.2" aria-hidden="true">
 <rect x="9" y="9" width="38" height="46" rx="5" transform="rotate(-13 28 32)" fill="${color}"/>
 <path d="M17 5H41L53 17V49Q53 54 48 54H17Q12 54 12 49V10Q12 5 17 5Z" fill="white"/>
 <path d="M41 5V17H53Z" fill="${color}"/>
 ${mark.length===1?`<text x="32" y="40" font-weight="bold" font-size="24" text-anchor="middle" fill="#222" stroke="none">${mark}</text>`:`<path d="${mark}" stroke-width="2.6"/>`}
 </svg>`
}
let category=0
function render(){
 $('nav').replaceChildren()
 categories.forEach((name,i)=>{
  const button=document.createElement('button')
  button.textContent=name
  if(i===category)button.className='active'
  button.onclick=()=>{category=i;render()}
  $('nav').append(button)
 })
 $('#grid').replaceChildren()
 for(const tool of tools){
  if(category&&category!==tool[1])continue
  if(!tool.slice(2,4).join(' ').toLowerCase().includes($('#query').value.trim().toLowerCase()))continue
  const card=document.createElement('button')
  card.className='card'
  card.innerHTML=art(tool)+'<b>'+tool[2]+'</b><span class="hint">'+tool[3]+'</span>'
  card.onclick=()=>openTool(tool)
  $('#grid').append(card)
 }
 if(!$('#grid').children.length)$('#grid').textContent='No matching tools in this category.'
}
$('#query').oninput=render
document.onkeydown=e=>{
 if(e.key==='/'&&!$('dialog').open&&e.target!==$('#query')){e.preventDefault();$('#query').focus()}
}
render()
const dialog=$('dialog'),pick=$('#pick'),go=$('#go'),statusLine=$('[role=status]')
$('#close').onclick=()=>dialog.close()
let generation=0
dialog.onclose=()=>{generation++;pick.value='';$('#fields').replaceChildren();$('#settings').replaceChildren();$('#files').replaceChildren();pick.onchange=$('#drop').ondrop=$('form').onsubmit=null}
function control(title,choices){
 const label=document.createElement('label')
 label.textContent=title
 const input=document.createElement(choices?'select':'input')
 if(choices)choices.forEach(v=>input.add(new Option(v,v)))
 label.append(input)
 return {label,input}
}
async function request(op,files,value,fields,page){
 const body=new FormData()
 files.forEach(file=>body.append('file',file))
 body.append('value',value||'')
 body.append('fields',JSON.stringify(fields))
 if(page!==undefined)body.append("page",String(page))
 const response=await fetch('/run/'+op,{method:'POST',headers:{'X-Local':'1'},body})
 if(!response.ok)throw Error(response.status===413?'The file limit is 200 MB per job.':await response.text())
 return response
}
function openTool(tool){
 const [op,,name,desc,,setting]=tool
 let files=[],fields={},option,mark
 $('#art').innerHTML=art(tool)
 $('h2').textContent=name
 $('#desc').textContent=desc
 statusLine.textContent=''
 pick.multiple=!!PaperworkCore.tools[op].multiple
 pick.accept=op==='office'?'.docx':op==='images'?'.jpg,.jpeg,.png':'.pdf'
 $('#drop').firstChild.nodeValue='Choose '+pick.accept+' or drop here'
 go.textContent=name+' ↓'
 go.disabled=true
 if(op==='watermark'){
  mark=watermarkEditor({
   host:$('#settings'),changed:()=>{statusLine.textContent=''},
   renderPage:async(file,page,text,style)=>(await request(op,[file],text,style,page)).json()
  })
  option=mark.input
 }else if(setting){
  const choices=Array.isArray(setting)
  const {input,label}=control(choices?setting[0]:setting,choices?setting.slice(1):null)
  option=input
  input.required=true
  if(tool[1]===5)input.type='password'
  $('#settings').append(label)
 }
 const thumbs=thumbnailList(async(file,page)=>{
  const response=await request('preview',[file],op==='order'?12:1,{},page)
  return (await response.json()).previews.map(src=>'data:image/png;base64,'+src)
 })
 dialog.addEventListener('close',thumbs.close,{once:true})
 function list(focus=0){
  const target=$('#files'), scroll=target.scrollTop
  target.replaceChildren()
  thumbs.reset()
  const {start,end}=orderWindow(target,files.length,focus,list)
  files.slice(start,end).forEach((file,j)=>{
   const i=j+start
   const row=document.createElement('div'),title=document.createElement('span')
   row.className='row'
   title.textContent=file.name
   if(pick.multiple)row.append(thumbs.add(file,0,op==='images'))
   row.append(title)
   if(pick.multiple)for(const [symbol,delta] of [['↑',-1],['↓',1],['×',0]]){
    const button=document.createElement('button')
    button.type='button'
    button.textContent=symbol
    button.setAttribute('aria-label',(delta===0?'Remove':delta===1?'Move later':'Move earlier')+' '+file.name)
    button.disabled=!files[i+delta]
    button.onclick=()=>{
     const [item]=files.splice(i,1)
     if(delta)files.splice(i+delta,0,item)
     list(i+delta)
    }
    row.append(button)
   }
   $('#files').append(row)
  })
  target.scrollTop=scroll
  go.disabled=files.length<(PaperworkCore.tools[op].minimum||1)
 }
 async function choose(incoming){
  if(!incoming.length)return
  const id=++generation
  files=pick.multiple?files.concat([...incoming]):[incoming[0]]
  list()
  statusLine.textContent=''
  if(mark)mark.load(files[0])
  if(!['forms','order'].includes(op))return
  fields={}
  $('#fields').replaceChildren()
  go.disabled=true
  try{
   const info=await (op==='order'?await request('preview',files,12,{},0):await request('inspect',files)).json()
   if(id!==generation)return
   if(op==='order'){
    option.value='1-'+info.count
    thumbs.seed(files[0],info.previews.map(src=>'data:image/png;base64,'+src))
    pageEditor(files[0],info.count,option,thumbs)
   }
   else{
    if(!info.fields.length)throw Error('No supported interactive fields found.')
    for(const f of info.fields){
     const {input,label}=control('Page '+f.page+' · '+f.name,f.choices?.length?['',...f.choices]:null)
     if(f.check){input.type='checkbox';input.checked=f.value===f.on}
     else input.value=f.value||''
     input.oninput=()=>fields[f.id]=f.check?(input.checked?f.on:'Off'):input.value
     $('#fields').append(label)
    }
   }
   go.disabled=false
  }catch(e){if(id===generation)statusLine.textContent=e.message}
 }
 pick.onchange=()=>{choose(pick.files);pick.value=''}
 $('#drop').ondragover=e=>e.preventDefault()
 $('#drop').ondrop=e=>{e.preventDefault();choose(e.dataTransfer.files)}
 $('form').onsubmit=async e=>{
  e.preventDefault()
  const id=generation
  go.disabled=true
  statusLine.textContent='Processing locally…'
  try{
   const response=await request(op,files,mark?option.value.trim():option?.value,mark?mark.settings():fields)
   const blob=await response.blob()
   if(id!==generation)return
   const a=document.createElement('a')
   a.href=URL.createObjectURL(blob)
   a.download=op+'.'+response.headers.get('Content-Disposition').split('.').pop()
   a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),60000)
   statusLine.textContent='Download ready · '+(blob.size/1024).toFixed(1)+' KB'
  }catch(e){if(id===generation)statusLine.textContent=e.message}
  finally{if(id===generation)go.disabled=false}
 }
 dialog.showModal()
}

function pageEditor(file,count,option,thumbs){
 const grid=document.createElement('div')
 grid.className='pages'
 $('#fields').append(grid)
 function redraw(focus=0){
  const scroll=grid.scrollTop
  grid.replaceChildren()
  thumbs.reset()
  let order
  try{
   order=PaperworkCore.parseRange(option.value,count).map(p=>p.index+1)
  }catch{return}
  const {start,end}=orderWindow(grid,order.length,focus,redraw)
  function change(from,to){
   const [page]=order.splice(from,1)
   if(to!==null)order.splice(to,0,page)
   option.value=order.join(',')
   redraw(to??from)
  }
  order.slice(start,end).forEach((page,j)=>{
   const i=j+start
   const tile=document.createElement('div')
   const img=thumbs.add(file,page-1)
   tile.append(img,'Page '+page,document.createElement('br'))
   tile.draggable=true
   tile.ondragstart=e=>e.dataTransfer.setData('application/x-page',String(i))
   tile.ondragover=e=>e.preventDefault()
   tile.ondrop=e=>{
    e.preventDefault()
    const source=e.dataTransfer.getData('application/x-page')
    if(source!=='')change(Number(source),i)
   }
   for(const [text,position,title] of [['←',i-1,'Move earlier'],['×',null,'Remove'],['→',i+1,'Move later']]){
    const button=document.createElement('button')
    button.type='button'
    button.textContent=text
    button.title=title
    button.disabled=order.length===1||(position!==null&&(position<0||position>=order.length))
    button.onclick=()=>change(i,position)
    tile.append(button)
   }
   grid.append(tile)
  })
  grid.scrollTop=scroll
 }
 option.oninput=()=>redraw()
 redraw()
}

// Only the double-click launcher exposes the desktop lifecycle endpoints.
async function desktopSession(){
 const headers={'X-Local':'1'}
 const ping=()=>fetch('/desktop',{headers})
 try{
  if(!(await ping()).ok)return
 }catch{return}
 const timer=setInterval(()=>ping().catch(()=>clearInterval(timer)),60000)
 const quit=document.createElement('button')
 quit.textContent='Quit'
 quit.setAttribute('aria-label','Quit Papeleo')
 quit.onclick=async()=>{
  try{
   if(!(await fetch('/quit',{method:'POST',headers})).ok)throw Error()
   clearInterval(timer)
   document.body.replaceChildren()
   const message=document.createElement('p')
   message.className='wrap'
   message.textContent='Papeleo has stopped. You can close this tab.'
   document.body.append(message)
  }catch{quit.textContent='Offline'}
 }
 $('.bar').append(quit)
}
desktopSession()


const credit=addCredit()
const updates=document.createElement('a')
updates.href='https://github.com/santiagoflores97/papeleo/releases/latest'
updates.target='_blank'
updates.rel='noopener noreferrer'
updates.textContent='v0.4.0 · Check for updates ↗'
const notices = document.createElement('a')
notices.href = '/licenses'
notices.textContent = 'Open-source licenses'
notices.target = '_blank'
notices.rel = 'noopener'
credit.append(document.createElement('br'), updates, notices)
