const progress=document.getElementById('progress')
if(window.gsap && window.ScrollTrigger){
  gsap.registerPlugin(ScrollTrigger)
  gsap.matchMedia().add('(prefers-reduced-motion: no-preference)',()=>{
    gsap.from('.intro > *',{opacity:0,y:18,stagger:.09,duration:.7,ease:'power3.out'})
    gsap.from('.stack',{y:36,opacity:0,duration:.9,ease:'power3.out'})
    gsap.from('.verified',{delay:.65,scale:.85,opacity:0,ease:'back.out(1.6)'})
    gsap.to('.halo',{rotation:35,scale:1.12,ease:'none',scrollTrigger:{trigger:'.hero',start:'top top',end:'bottom top',scrub:.55}})
    gsap.to('.stack',{yPercent:10,rotation:4,ease:'none',scrollTrigger:{trigger:'.hero',start:'top top',end:'bottom top',scrub:.55}})
    gsap.utils.toArray('.tiles article').forEach(tile=>{
      gsap.from(tile,{y:32,opacity:0,duration:.7,ease:'power3.out',scrollTrigger:{trigger:tile,start:'top 97%',once:true}})
    })
    gsap.fromTo(progress,{scaleX:0},{scaleX:1,ease:'none',scrollTrigger:{start:0,end:'max',scrub:true}})
  })
}
