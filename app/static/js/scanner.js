const gate=one('#gate'),eid=Number(gate.dataset.id),panel=one('#result')
let busy=false,audioContext
async function updateCount(){
  try{
    const d=await (await fetch('/api/count/'+eid)).json()
    one('#counter').textContent=d.inside+' / '+d.total+' checked in'
  }catch{one('#counter').textContent='Count unavailable'}
}
updateCount()
setInterval(updateCount,10000)
function soundReady(){
  if(window.AudioContext){
    audioContext??=new AudioContext()
    audioContext.resume()
  }
}
async function check(token){
  if(busy)return
  busy=true
  let d
  try{
    const response=await fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':one('meta[name=csrf]').content},body:JSON.stringify({event_id:eid,token})})
    d=await response.json()
  }catch{d={status:'invalid',message:'Unable to confirm. Check connection and sign-in.'}}
  panel.className=d.status
  one('#result h1').textContent=d.message
  one('#result p').textContent=[d.student_name,d.time].filter(Boolean).join(' · ')
  panel.hidden=false
  one('#result button').focus()
  updateCount()
  if(audioContext){
    const tone=audioContext.createOscillator()
    tone.frequency.value=d.status==='success'?880:240
    tone.connect(audioContext.destination)
    tone.start()
    tone.stop(audioContext.currentTime+.13)
  }
}
one('#result button').onclick=()=>{panel.hidden=true;setTimeout(()=>busy=false,750)}
all('[data-token]').forEach(b=>b.onclick=()=>{soundReady();check(b.dataset.token)})
let reader
async function stopVideo(){
  if(reader?.isScanning) await reader.stop()
  one('#camera').textContent='Start camera'
}
one('#camera').onclick=async()=>{
  soundReady()
  try{
    if(reader?.isScanning){await stopVideo();return}
    reader??=new Html5Qrcode('reader')
    await reader.start({facingMode:'environment'},{fps:8},check)
    one('#camera').textContent='Stop camera'
    one('#hint').textContent='Hold the QR in view'
  }catch{one('#hint').textContent='Camera unavailable. Try a saved image or manual entry.'}
}
async function scanPicture(file){
  if(!file || busy)return
  try{
    await stopVideo()
    reader??=new Html5Qrcode('reader')
    const token=await reader.scanFile(file,true)
    one('#hint').textContent=''
    await check(token)
  }catch{one('#hint').textContent='Could not read this QR. Try the original PNG or manual entry.'}
}
one('#qr-file').onchange=async e=>{
  soundReady()
  await scanPicture(e.target.files[0])
  e.target.value=''
}
