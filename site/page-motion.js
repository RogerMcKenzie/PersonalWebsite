// Only the contents of the LCD participate. The navigation and camera stay live.
export function createPageMotion(display,reducedMotion){
 const running=new Set();
 let current=display.firstElementChild;
 let outgoing=null;
 let resumePage=null;
 let pendingDocument=null;
 let flyingPhoto=null;
 const motion={enter:200,exit:160,photo:250,stagger:30,move:'cubic-bezier(.4,0,.2,1)'};

 function animate(element,id,frames,duration,delay=0,easing='cubic-bezier(.22,1,.36,1)'){
  const animation=element.animate(frames,{
   id,duration,delay,easing,fill:'backwards'
  });
  running.add(animation);
  animation.onfinish=animation.oncancel=()=>running.delete(animation);
  return animation;
 }

 function retire(page){
  if(page===resumePage){
   // A hidden, connected iframe keeps the document loaded for return visits.
   page.hidden=true;
   page.classList.remove('is-leaving');
  }else page.remove();
 }

 function cancel(){
  pendingDocument?.abort();
  pendingDocument=null;
  for(const animation of running)animation.cancel();
  running.clear();
  flyingPhoto?.remove();
  flyingPhoto=null;
  if(outgoing)retire(outgoing);
  outgoing=null;
 }
 reducedMotion.addEventListener('change',cancel);

 // Keep the travelling photograph inside the projected LCD. A uniform scale
 // preserves its proportions while the clip reveals the rest of the frame.
 function connectPhoto(old,page){
  const opening=!!page.querySelector('.lcd-photo-zoom');
  const stage=(opening?page:old).querySelector('.lcd-photo-zoom');
  if(!stage||stage.hasAttribute('data-zoomed'))return false;
  const thumb=(opening?old:page).querySelector('[data-photo="'+stage.dataset.viewing+'"] img');
  const full=stage.querySelector('img');
  if(!thumb||!full)return false;
  const source=opening?thumb:full;
  if(!source.naturalWidth)return false;
  const frame=display.getBoundingClientRect(), tile=thumb.getBoundingClientRect(), area=stage.getBoundingClientRect();
  if(!frame.width||!tile.width||tile.top<frame.top||tile.bottom>frame.bottom)return false;
  const zoom=frame.width/display.offsetWidth;
  const fit=Math.min(area.width/source.naturalWidth,area.height/source.naturalHeight);
  const w=source.naturalWidth*fit,h=source.naturalHeight*fit;
  const ratio=Math.max(tile.width/w,tile.height/h);
  const dx=(tile.left+tile.width/2-area.left-area.width/2)/zoom;
  const dy=(tile.top+tile.height/2-area.top-area.height/2)/zoom;
  const cropX=Math.max(0,50*(1-tile.width/(w*ratio)));
  const cropY=Math.max(0,50*(1-tile.height/(h*ratio)));
  const ghost=source.cloneNode();
  ghost.alt='';ghost.className='photo-flight';
  ghost.setAttribute('aria-hidden','true');
  Object.assign(ghost.style,{
   width:w/zoom+'px',height:h/zoom+'px',
   left:(area.left-frame.left+(area.width-w)/2)/zoom+'px',
   top:(area.top-frame.top+(area.height-h)/2)/zoom+'px'
  });
  display.append(ghost);
  flyingPhoto=ghost;
  const frames=[0,.5,1].map(t=>({
   transform:'translate('+(dx*(1-t))+'px,'+(dy*(1-t)-Math.sin(t*Math.PI)*12)+'px) scale('+(ratio+(1-ratio)*t)+')',
   clipPath:'inset('+(cropY*(1-t))+'% '+(cropX*(1-t))+'%)'
  }));
  const duration=opening?motion.photo:motion.enter;
  const slide=animate(ghost,'shared-photo',opening?frames:frames.reverse(),duration,0,motion.move);
  slide.addEventListener('finish',()=>{ghost.remove();if(flyingPhoto===ghost)flyingPhoto=null;});
  animate(full,'photo-surface',[{opacity:0},{opacity:0}],duration);
  return true;
 }

 function replace(section,html,crossfade=false){
  cancel();
  const old=current;
  const scroll=display.scrollTop;
  if(section==='resume'&&resumePage){
   current=resumePage;
   current.hidden=false;
   current.inert=false;
  }else{
   current=document.createElement('div');
   current.className='view';
   current.innerHTML=html;
   display.prepend(current);
   if(section==='resume')resumePage=current;
  }
  if(old===current)return;
  const shared=section==='photos'&&!reducedMotion.matches&&connectPhoto(old,current);
  if((crossfade||shared)&&!reducedMotion.matches){
   old.inert=true;
   old.classList.add('is-leaving');
   old.scrollTop=scroll;
   outgoing=old;
   const fade=animate(old,'lcd-crossfade',[{opacity:1},{opacity:0}],motion.exit);
   fade.addEventListener('finish',()=>{
    if(outgoing!==old)return;
    retire(old);
    outgoing=null;
   });
  }else retire(old);
  display.scrollTop=0;
 }

 function enter(section){
  if(reducedMotion.matches)return;
  const page=current;
  if(section==='projects'){
   const project=page.querySelector('.project-detail,details[open] .mobile-project-detail');
   if(!project)return;
   animate(project.querySelector('.project-photo'),'project-shutter',[
    {clipPath:'inset(50% 0 50% 0)'},{clipPath:'inset(0% 0 0% 0)'}
   ],295,30);
   animate(project.querySelector('.project-copy'),'project-copy',[{opacity:0},{opacity:1}],220,83);
  }else if(section==='photos'){
   const grid=page.querySelector('.lcd-thumbs');
   if(!grid)return;
   // Keep the buttons fixed for keyboard focus and the thumbnail-to-viewer transition.
   grid.querySelectorAll('[data-content-index]').forEach((tile,index)=>{
    const delay=16+Math.min(index,5)*motion.stagger;
    animate(tile.querySelector('img'),'gallery-image',[
     {opacity:0,transform:'scale(1.055)',clipPath:'inset(2.61%)'},
     {opacity:1,transform:'scale(1)',clipPath:'inset(0%)'}
    ],202,delay);
    const play=tile.querySelector('.lcd-play-badge');
    if(play)animate(play,'gallery-play',[{opacity:0},{opacity:1}],202,delay);
   });
   animate(page.querySelector('.lcd-index-cap'),'gallery-caption',[{opacity:0},{opacity:1}],200,140);
  }else if(section==='resume'){
   const viewer=page.querySelector('.resume-viewer');
   // Keep the actions and loading message visible. The iframe owns its scaling transform.
   const reveal=()=>animate(viewer,'resume-reveal',[
    {clipPath:'inset(0 0 100% 0)',transform:'translateY(-16px)'},
    {clipPath:'inset(0 0 0% 0)',transform:'translateY(0)'}
   ],300,35);
   if(viewer.hasAttribute('data-loading')){
    pendingDocument=new AbortController();
    viewer.querySelector('iframe').addEventListener('load',reveal,{once:true,signal:pendingDocument.signal});
   }else reveal();
  }
 }
 return {replace,enter,cancel,get current(){return current;}};
}
