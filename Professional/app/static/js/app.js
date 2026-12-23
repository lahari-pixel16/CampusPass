const one = s=>document.querySelector(s), all = s=>[...document.querySelectorAll(s)]
const root=document.documentElement
if(one('#poster')){
  const input=one('#poster'), preview=one('#poster-preview'), initial=preview.getAttribute('src')
  input.onchange=()=>{
    if(preview.src.startsWith('blob:')) URL.revokeObjectURL(preview.src)
    const file=input.files[0]
    input.setCustomValidity(file && file.size>=10485760?'Choose a file below 10 MB.':'')
    preview.hidden=!file&&!initial
    if(!preview.hidden)preview.src=file?URL.createObjectURL(file):initial
  }
}
setTimeout(()=>all('.notice').forEach(n=>n.remove()),4500)
function filterRows(){
  const q=one('.search').value.toLowerCase(), category=one('#filter')?.value
  const rows=all('tbody tr,article[data-category]')
  for(const row of rows) row.hidden=!row.textContent.toLowerCase().includes(q) || Boolean(category && row.dataset.category!==category)
  if(one('#empty')) one('#empty').hidden=rows.some(r=>!r.hidden)
}
all('.search,#filter').forEach(el=>el.oninput=filterRows)
all('.sort').forEach((b,i)=>{
  let dir=1
  b.onclick=()=>{
    const value=r=>r.cells[i]?.textContent.trim()||''
    all('tbody tr').sort((a,b)=>dir*value(a).localeCompare(value(b),undefined,{numeric:true})).forEach(r=>one('tbody').append(r))
    dir*=-1
  }
})
if(one('#menu'))one('#menu').onclick=()=>{
 const open=document.body.classList.toggle('rail-open')
 one('#menu').setAttribute('aria-expanded',String(open))
}
const charts={}
function chartTheme(){
  if(!window.Chart)return
  const style=getComputedStyle(root)
  Chart.defaults.color=style.getPropertyValue('--muted').trim()
  Chart.defaults.borderColor=style.getPropertyValue('--line').trim()
  for(const chart of Object.values(charts))chart.update('none')
}
window.addEventListener('campus-theme',chartTheme)
async function refresh(){
  const data=await (await fetch(one('.stats').dataset.url)).json()
  all('.stats strong').forEach((el,i)=>el.textContent=data.values[i])
  data.attendance=data.values[0]?{'Checked in':data.values[1],'Not yet arrived':data.values[0]-data.values[1]}:{}
  for(const id of ['times','attendance','categories']){
    const entries=Object.entries(data[id]).sort()
    const canvas=one('#'+id)
    if(!canvas)continue
    const summary=entries.map(([key,n])=>key+' ('+n+')').join(' · ')
    canvas.setAttribute('aria-label',summary)
    if(!window.Chart || !entries.length){
      canvas.parentElement.dataset.empty=summary||'No activity yet'
      continue
    }
    delete canvas.parentElement.dataset.empty
    charts[id]?.destroy()
    charts[id]=new Chart(canvas,{type:id==='times'?'bar':id==='attendance'?'pie':'doughnut',
      data:{labels:entries.map(x=>x[0]),datasets:[{label:'Count',data:entries.map(x=>x[1]),backgroundColor:['#3484ff','#42c4af','#b594fc','#f5a94e']}]},
      options:{maintainAspectRatio:false,animation:false,plugins:{legend:{display:id!=='times',position:'bottom'}}}})
  }
}
if(one('.stats[data-url]')) window.addEventListener('load',()=>{chartTheme();refresh();setInterval(refresh,10000)})
if('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js')
window.addEventListener('pageshow',event=>{if(event.persisted) location.reload()})
