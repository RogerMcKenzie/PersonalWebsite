// Each LCD view owns at most one decoder. Grid clips load only after a short dwell.
export function watchTours(view,reducedMotion){
 if(!view.querySelector('[data-tour]')||navigator.connection?.saveData)return;
 const events=new AbortController();
 const options={signal:events.signal};
 const toggle=view.querySelector('[data-tour-toggle]');
 const detail=view.querySelector('.project-art');
 let target=detail;
 let video,timer,paused=false,visible=false;

 function setPaused(value){
  paused=value;
  toggle.setAttribute('aria-label',paused?'Play walkthrough':'Pause walkthrough');
  toggle.classList.toggle('paused',paused);
 }

 function release(){
  clearTimeout(timer);
  if(!video)return;
  video.pause();
  video.remove();
  video.removeAttribute('src');
  video.load();
  video=null;
  if(toggle){toggle.hidden=true;setPaused(false);}
 }
 function start(){
  const clip=document.createElement('video');
  video=clip;
  clip.muted=clip.defaultMuted=true;
  clip.loop=clip.playsInline=true;
  clip.disablePictureInPicture=true;
  clip.setAttribute('aria-hidden','true');
  clip.addEventListener('playing',()=>{
   if(video!==clip)return;
   clip.classList.add('playing');
   if(toggle)toggle.hidden=false;
  },{once:true});
  clip.addEventListener('error',()=>{if(video===clip)release();},{once:true});
  clip.src=target.dataset.tour;
  target.append(clip);
 }
 function sync(){
  if(events.signal.aborted)return;
  clearTimeout(timer);
  if(!target||reducedMotion.matches){release();return;}
  if(!visible||paused||document.hidden||view.closest('[inert]')){
   video?.pause();
   return;
  }
  if(video&&!video.paused)return;
  if(!video)start();
  const clip=video;
  clip.play().catch(error=>{
   if(video===clip&&error.name!=='AbortError')release();
  });
 }
 function select(next){
  if(next===target)return;
  release();
  target=next;
  if(target)timer=setTimeout(sync,160);
 }

 if(detail){
  toggle.addEventListener('click',()=>{
   setPaused(!paused);
   sync();
  },options);
 }else{
  for(const button of view.querySelectorAll('[data-pick]')){
   const thumb=button.querySelector('[data-tour]');
   button.addEventListener('pointerenter',e=>{if(e.pointerType!=='touch')select(thumb);},options);
   button.addEventListener('pointerleave',()=>{if(target===thumb)select(null);},options);
   button.addEventListener('focus',()=>{if(button.matches(':focus-visible'))select(thumb);},options);
   button.addEventListener('blur',()=>{if(target===thumb)select(null);},options);
   if(button.matches(':focus-visible'))select(thumb);
  }
 }
 const observer=new IntersectionObserver(([entry])=>{
  visible=entry.isIntersecting;
  sync();
 });
 observer.observe(detail||view);
 // The 3D camera can turn its LCD away without moving it out of the viewport.
 const screen=view.closest('.screen-bezel');
 const facing=new MutationObserver(sync);
 if(screen)facing.observe(screen,{attributes:true,attributeFilter:['inert']});
 document.addEventListener('visibilitychange',sync,options);
 reducedMotion.addEventListener('change',sync,options);
 return {sync,destroy(){
  events.abort();
  observer.disconnect();
  facing.disconnect();
  release();
 }};
}
