(()=>{
 const root=document.documentElement
 function compact(){
   if(scrollY>70) root.classList.add('scrolled')
   else if(scrollY<12) root.classList.remove('scrolled')
 }
 compact()
 addEventListener('scroll',compact,{passive:true})
 const wait=document.createElement('div')
 wait.id='wait-glass'
 wait.setAttribute('role','status')
 wait.textContent='Loading…'
 let timer,timeout
 function clear(){clearTimeout(timer);clearTimeout(timeout);wait.remove()}
 function pending(){
   clear()
   timer=setTimeout(()=>document.body.append(wait),450)
   timeout=setTimeout(clear,8000)
 }
 addEventListener('pageshow',clear)
 addEventListener('pagehide',clear)
 addEventListener('submit',event=>{
   if(!event.defaultPrevented && !event.target.target) pending()
 })
 addEventListener('click',event=>{
   const link=event.target.closest('a[href]')
   if(!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || link.target || link.hasAttribute('download')) return
   if(link.origin===location.origin && link.pathname!==location.pathname && !/export|download|certificate|\.pdf|\.csv|\.xlsx/i.test(link.href)) pending()
 })
 if(window.gsap && window.ScrollTrigger){
   gsap.matchMedia().add('(prefers-reduced-motion: no-preference)',()=>{
     gsap.utils.toArray('.portal-tile,.answers,.launch').forEach(tile=>{
       gsap.from(tile,{y:28,scale:.97,opacity:0,duration:.65,ease:'back.out(1.35)',scrollTrigger:{trigger:tile,start:'top 98%',once:true}})
     })
   })
 }
})()
