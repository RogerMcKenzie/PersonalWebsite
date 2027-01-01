import { sections, sectionIds, sectionAliases, normaliseSection, browsingLabel } from './sections.js?v=content-names-20261117-1';
import { activeCard, memoryCards, insertMemoryCard, contentTabs, contentItems, selectedContentIndex, contactIconsHTML, photos, videos, lists, menuPreviews, slideshowView, indexCaption, viewHTML } from './portfolio-views.js?v=portfolio-20270101';
import { createCardSwap } from './sd-card-swap.js?v=rooms-18';
import { createPhotoZoom } from './photo-zoom.js?v=4';
import { createMobilePhotoViewer } from './mobile-photo-viewer.js?v=photo-playback-1';
import { watchTours } from './project-tours.js?v=1';
import { createPageMotion } from './page-motion.js?v=project-playback-1';

const views=sectionIds;
const homeTitle=document.title;
// Keep the static fallback useful without JavaScript; hydrate live labels from one registry.
document.querySelectorAll('[data-view]').forEach(button=>{
 const label=button.querySelector('.control-label')||button;
 label.textContent=sections[button.dataset.view];
});
// Hide duplicate lettering only when the visible model/poster supplies the printed ink.
const cameraBody=document.querySelector('.camera');
const cameraPoster=cameraBody.querySelector('.camera-shell');
const cameraDesktop=matchMedia('(min-width:1001px)');
function updatePrintedControls(){
 const posterReady=cameraPoster.complete&&cameraPoster.naturalWidth>0;
 const modelReady=cameraDesktop.matches&&cameraBody.classList.contains('camera-3d-ready');
 const printed=modelReady?cameraBody.classList.contains('camera-printed-model'):posterReady;
 cameraBody.classList.toggle('camera-ink',printed);
}
cameraPoster.addEventListener('load',updatePrintedControls);
cameraPoster.addEventListener('error',updatePrintedControls);
cameraDesktop.addEventListener('change',updatePrintedControls);
new MutationObserver(updatePrintedControls).observe(cameraBody,{attributes:true,attributeFilter:['class']});
updatePrintedControls();

const availableCards=memoryCards.filter(card=>card.photos.length||card.videos.length);
try {
 const stored=sessionStorage.getItem('portfolio.sd-card');
 if(availableCards.some(card=>card.id===stored))insertMemoryCard(stored);
} catch {}
let current='home';
let photoIndex=0;
let photoMode='index';
let photoTab='all';
let allIndex=0;
let videoIndex=0;
const listIndex={projects:0};
let projectMenu=false;
const selectedProject=()=>lists.projects.items[listIndex.projects];
function projectRoute(){
 return !projectMenu&&selectedProject()?'projects/'+selectedProject().id:'projects';
}
function updateProjectLink(){
 if(current!=='projects')return;
 if(location.hash!=='#'+projectRoute())history.replaceState(history.state,'','#'+projectRoute());
 document.title=(projectMenu?sections.projects:selectedProject().name)+' | Roger McKenzie';
}
const lcd=document.getElementById('lcd');
const display=document.getElementById('display-content');
const cameraMenu=document.getElementById('camera-menu');
const menuToggle=document.getElementById('menu-toggle');
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
const pageMotion=createPageMotion(display,reducedMotion);
let shutterTimer;
let desktopZoom;
let desktopZoomLoad;
function bindDesktopZoom(){
 desktopZoom?.dispose();
 desktopZoomLoad?.abort();
 const stage=pageMotion.current.querySelector('.lcd-photo-zoom');
 desktopZoom=null;
 if(!stage)return;
 desktopZoom=createPhotoZoom({stage,button:stage});
 const image=stage.querySelector('img');
 if(image.complete)desktopZoom.setImage(image);
 else {
  desktopZoomLoad=new AbortController();
  const zoom=desktopZoom;
  image.addEventListener('load',()=>zoom.setImage(image),{once:true,signal:desktopZoomLoad.signal});
 }
}
const mobilePhotos=createMobilePhotoViewer({photos,reducedMotion,onStep:changePhoto,onClose:()=>setPhotoMode('index',{focus:true})});
const cardSwap=createCardSwap({
 camera:cameraBody,lcd,cards:availableCards,activeCard:()=>activeCard,reducedMotion,
 onInsert(id,{entering=false}={}){
  const before=location.hash;
  insertMemoryCard(id);
  try { sessionStorage.setItem('portfolio.sd-card',id); } catch {}
  photoIndex=0;videoIndex=0;allIndex=0;photoMode='index';photoTab=videos.length?'all':'photos';
  render('photos',{keepPhotoMode:true,focus:false});
  // Opening a room always gets its own entry, so Back leaves it for the page before.
  history[entering&&location.hash===before?'pushState':'replaceState'](photoHistory(),'',`#content/${photoTab}`);
 },
 onReturn(){ display.querySelector('[data-swap-sd]')?.focus({preventScroll:true}); }
});
const dialIndicator=document.getElementById('dial-indicator');
const dialAngles={home:0,projects:90,photos:180,resume:270,contact:0};
let indicatorAngle=0;
function setDialIndicator(degrees){
 // Take the short route across the 0/360 boundary; an interrupted turn starts
 // from the current visual angle through the browser's CSS transition.
 degrees+=Math.round((indicatorAngle-degrees)/360)*360;
 indicatorAngle=degrees;
 dialIndicator.style.setProperty('--angle',degrees+'deg');
}
const keyboardNavigation=()=>document.documentElement.dataset.navigation==='keyboard';
let resumeResizeObserver;
let menuOpener;
const viewState=()=>({photoIndex,photoMode:!cameraDesktop.matches&&photoMode==='show'?'index':photoMode,photoTab,allIndex,videoIndex,listIndex,projectMenu,mobile:!cameraDesktop.matches});

// ---------------------------------------------------------------- navigation
const normalise=normaliseSection;
function updateNav(){
 const navOn=current!=='photos'||photoMode==='index';
 lcd.querySelector('.lcd-nav').inert=!cameraMenu.hidden;
 lcd.dataset.nav=navOn?'on':'off';
}
function iframeViewportRatio(host){
 // How many CSS px of iframe viewport one layout px gives inside this host.
 const probe=document.createElement('iframe');
 probe.style.cssText='position:absolute;left:0;top:0;width:100px;height:10px;border:0;visibility:hidden;pointer-events:none';
 probe.setAttribute('aria-hidden','true');probe.tabIndex=-1;
 host.append(probe);
 const inner=probe.contentWindow?.innerWidth;
 probe.remove();
 return inner>0?inner/100:1;
}
function observeResumeFrame(frame){
 const viewer=frame.parentElement;
 const observer=new ResizeObserver(()=>{
  const width=viewer.clientWidth,height=viewer.clientHeight;
  if(!width||!height)return;
  const ratio=iframeViewportRatio(viewer);
  const frameWidth=1000/ratio,cropWidth=870/ratio,scale=width/cropWidth;
  frame.style.width=`${frameWidth}px`;
  frame.style.height=`${height/scale}px`;
  frame.style.transform=`scale(${scale}) translateX(${-(frameWidth-cropWidth)/2}px)`;
 });
 observer.observe(viewer);
 return observer;
}
function applyView(view,{focus=false,hash=true,instant=false}={}){
 clearTimeout(shutterTimer);
 mobilePhotos.close({animate:false,restoreFocus:false});
 const changed=current!==normalise(view);
 view=normalise(view);
 const entering=changed&&!instant&&!wheelDrag?.turning&&
  (view!=='photos'||photoMode==='index');
 tours?.destroy();
 tours=null;
 current=view;
 setMenuOpen(false);
 document.body.dataset.cameraView=view;
 pageMotion.replace(view,viewHTML(view,viewState()),entering);
 bindDesktopZoom();
 updateNav();
 const resumeFrame=pageMotion.current.querySelector('.resume-frame');
 if(resumeFrame&&!resumeResizeObserver){
  // Google's preview centres an ~820px page once its viewport is wide enough, and pins it
  // left (cutting the right side) when it is not. Browsers differ in how a zoomed parent
  // changes an iframe's own viewport, so measure that, give the preview a 1000px viewport,
  // and crop to the page plus a small margin.
  const viewer=resumeFrame.parentElement;
  resumeResizeObserver=observeResumeFrame(resumeFrame);
  const resumeLoadingTimer=setTimeout(()=>{
   const loading=viewer.querySelector('.resume-loading');
   if(loading&&!loading.hidden)loading.textContent='Preview taking a while? Open the résumé above';
  },10000);
  resumeFrame.addEventListener('load',()=>{
   clearTimeout(resumeLoadingTimer);
   viewer.removeAttribute('data-loading');
   resumeFrame.previousElementSibling.hidden=true;
  },{once:true});
 }
 document.querySelectorAll('.dial-item,.dial-center,.lcd-nav [data-view]').forEach(b=>{
  if(b.dataset.view===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
 });
 if(!wheelDrag?.turning)setDialIndicator(dialAngles[view]);
 updateBrowseLabels();
 const route=view==='photos'?`content/${photoTab}`:view==='projects'?projectRoute():view;
 if(hash&&location.hash!==`#${route}`)history.pushState(photoHistory(),'',`#${route}`);
 document.title=view==='home'?homeTitle:`Roger McKenzie | ${sections[view]}`;
 if(view==='projects'){updateProjectLink();watchProject();}
 if(focus)display.focus({preventScroll:true});
 if(changed&&!cameraDesktop.matches&&!wheelDrag?.turning)window.scrollTo({top:0,behavior:'instant'});
 watchImages();
 if(view==='photos'&&photoMode==='show'&&!cameraDesktop.matches)mobilePhotos.open(photoIndex);
 const photoGrid=view==='photos'&&photoMode==='index';
 cardSwap.sync(photoGrid);
 if(entering)pageMotion.enter(view);
}
function render(view,options={}){
 const [section,filter]=view.split('/');
 const alias=Object.hasOwn(sectionAliases,location.hash.slice(1));
 view=normalise(section);
 if(view!=='photos')cardSwap.reset();
 if(view==='projects'){
  const id=filter==='resume-matcher'?'rolesahead':filter;
  const index=lists.projects.items.findIndex(item=>item.id===id);
  projectMenu=index<0;
  if(!projectMenu||current!=='projects')listIndex.projects=index;
 }

 // Retain legacy section bookmarks; media routes include their selected filter.
 if(alias&&view!=='photos'&&normalise(location.hash.slice(1))===view)history.replaceState(history.state,'',`#${view}`);
 if(view==='photos'&&!options.keepPhotoMode){
  photoMode='index';photoTab=contentTabs.includes(filter)?filter:'all';
 }
 if(view==='photos'&&!videos.length&&photoTab==='videos'){
  insertMemoryCard('all');
  try { sessionStorage.setItem('portfolio.sd-card','all'); } catch {}
  photoIndex=0;videoIndex=0;allIndex=0;
 }
 applyView(view,options);
}
function step(direction){
 if(!cameraMenu.hidden){selectMenu(menuIndex+direction,{focus:true});return;}
 if(current==='photos'&&photoMode==='show'){changePhoto(direction);return;}
 if(current==='photos'&&photoMode==='play'){changeVideo(direction);return;}
 if(current==='photos'){selectThumbnail(selectedContentIndex(viewState())+direction,{focus:true});return;}
 if(current==='projects'){stepProject(direction);return;}
 render(views[(views.indexOf(current)+direction+views.length)%views.length],{focus:true});
}

// ---------------------------------------------------------------- menu
const menuButtons=[...cameraMenu.querySelectorAll('[data-view]')];
const menuPreviewImage=document.getElementById('menu-preview-image');
const menuPreviewText=document.getElementById('menu-preview-text');
const menuPreviewSocials=document.getElementById('menu-preview-socials');
const menuPreviewPanel=document.getElementById('menu-preview-panel');
const menuPreviewOpen=cameraMenu.querySelector('[data-open-preview]');
menuButtons.forEach(button=>button.setAttribute('aria-controls','menu-preview-panel'));
menuPreviewSocials.innerHTML=contactIconsHTML;
const menuResume=document.getElementById('menu-preview-resume');
const menuResumeFrame=menuResume.querySelector('iframe');
const menuResumeLoading=menuResume.querySelector('.resume-loading');
let menuResumeObserver,menuResumeTimer;
menuResumeFrame.addEventListener('load',()=>{
 if(!menuResumeFrame.hasAttribute('src'))return;
 clearTimeout(menuResumeTimer);
 menuResume.removeAttribute('data-loading');
 menuResumeLoading.hidden=true;
});
function clearMenuResume(){
 menuResumeObserver?.disconnect();menuResumeObserver=null;
 clearTimeout(menuResumeTimer);
 menuResumeFrame.removeAttribute('src');
}
let menuIndex=0;
function selectMenu(index,{focus=false}={}){
 menuIndex=(index+menuButtons.length)%menuButtons.length;
 menuButtons.forEach((b,i)=>b.setAttribute('aria-current',String(i===menuIndex)));
 const previewView=menuButtons[menuIndex].dataset.view;
 const preview=menuPreviews[previewView];
 cameraMenu.dataset.preview=previewView;
 menuPreviewPanel.setAttribute('aria-hidden',String(cameraDesktop.matches));
 menuPreviewOpen.hidden=cameraDesktop.matches;
 menuPreviewOpen.textContent=`Open ${sections[previewView]}`;
 menuPreviewImage.hidden=!preview.img;
 if(preview.img)menuPreviewImage.src=preview.img;
 menuResume.hidden=!preview.document;
 if(preview.document){
  if(!menuResumeFrame.hasAttribute('src')){
   menuResume.setAttribute('data-loading','');
   menuResumeLoading.hidden=false;menuResumeLoading.textContent='Loading résumé';
   menuResumeFrame.src=preview.document;
   menuResumeTimer=setTimeout(()=>{menuResumeLoading.textContent='Select Résumé to open the full document';},10000);
  }
  menuResumeObserver??=observeResumeFrame(menuResumeFrame);
 }
 menuPreviewSocials.hidden=previewView!=='contact';
 menuPreviewText.hidden=!preview.text;
 menuPreviewText.textContent=preview.text;
 if(previewView==='contact'&&!cameraDesktop.matches){
  const split=preview.text.indexOf('@')+1;
  menuPreviewText.replaceChildren(document.createTextNode(preview.text.slice(0,split)),document.createElement('wbr'),document.createTextNode(preview.text.slice(split)));
 }
 if(focus)menuButtons[menuIndex].focus({preventScroll:true});
}
function updateBrowseLabels(){
 const browsing=cameraMenu.hidden?browsingLabel(current,photoMode==='show'?'photos':photoMode==='play'?'videos':photoTab):'menu item';
 document.getElementById('previous').setAttribute('aria-label',`Previous ${browsing}`);
 document.getElementById('next').setAttribute('aria-label',`Next ${browsing}`);
}
function setMenuOpen(open,{focus=false}={}){
 if(!open)clearMenuResume();
 if(open){
  const trigger=menuToggle.getBoundingClientRect(), panel=lcd.getBoundingClientRect();
  const origin=(start,size,offset,length)=>Math.max(0,Math.min(100,100*(start+size/2-offset)/length));
  cameraMenu.style.transformOrigin=origin(trigger.left,trigger.width,panel.left,panel.width)+'% '+origin(trigger.top,trigger.height,panel.top,panel.height)+'%';
  pageMotion.cancel();
  clearTimeout(shutterTimer);
  menuOpener=document.activeElement;
  const at=menuButtons.findIndex(b=>b.dataset.view===current);
  selectMenu(at<0?0:at);
 }
 cameraMenu.hidden=!open;
 if(open)cameraMenu.scrollTop=0;
 updateBrowseLabels();
 display.inert=open;
 tours?.sync();
 menuToggle.setAttribute('aria-expanded',String(open));
 updateNav();
 if(open&&focus)menuButtons[menuIndex].focus({preventScroll:true});
 if(!open&&focus)(menuOpener?.isConnected?menuOpener:menuToggle).focus({preventScroll:true});
}
menuToggle.addEventListener('click',()=>setMenuOpen(cameraMenu.hidden,{focus:true}));
menuButtons.forEach((button,i)=>{
 button.addEventListener('pointerenter',()=>selectMenu(i));
 button.addEventListener('focus',()=>selectMenu(i));
});
cameraMenu.addEventListener('keydown',e=>{
 if(e.key!=='ArrowDown'&&e.key!=='ArrowUp')return;
 e.preventDefault();selectMenu(menuIndex+(e.key==='ArrowDown'?1:-1),{focus:true});
});

// ---------------------------------------------------------------- projects
// The selected project is independent of the LCD's picker.
let tours;
function watchProject(){
 tours=watchTours(pageMotion.current.querySelector('.showcase'),reducedMotion);
 const art=pageMotion.current.querySelector('.project-art');
 if(!art)return;
 const img=art.querySelector('img');
 const ready=()=>{
  art.querySelector('span').hidden=true;
 };
 const fail=()=>{img.hidden=true;art.querySelector('span').textContent='Image unavailable';};
 if(img.complete){if(img.naturalWidth)ready();else fail();}
 else {img.onload=ready;img.onerror=fail;}
}

function showProject(action){
 const page=pageMotion.current;
 const old=page.querySelector('.showcase');
 if(!old)return;
 pageMotion.cancel();
 page.querySelector('.project-out')?.remove();
 tours?.destroy();
 old.inert=true;
 old.classList.add('project-out');
 page.insertAdjacentHTML('afterbegin',viewHTML('projects',viewState()));
 const next=page.firstElementChild;
 const focus=projectMenu?'[data-pick][aria-current=true]':`[data-project-action="${action}"]`;
 const control=next.querySelector(focus);
 control?.focus({preventScroll:true});
 if(projectMenu)control?.scrollIntoView({block:'nearest',container:'nearest'});
 updateProjectLink();
 watchProject();
 const image=next.querySelector('.project-art');
 let started=false;
 const finish=()=>{
  if(started)return;
  started=true;
  if(!old.isConnected||!next.isConnected||next.inert)return;
  if(reducedMotion.matches){old.remove();return;}
  const duration=projectMenu?195:160;
  old.animate([{opacity:1},{opacity:0}],{duration,easing:'ease-out'}).finished.then(()=>old.remove(),()=>old.remove());
 };
 if(image&&!image.querySelector('img').complete){
  const timer=setTimeout(finish,300);
  image.querySelector('img').decode().catch(()=>{}).then(()=>{clearTimeout(timer);finish();});
 }else finish();
}
function stepProject(direction){
 const count=lists.projects.items.length;
 if(projectMenu){
  const options=[...pageMotion.current.querySelectorAll('.picker:not(.project-out) [data-pick]')];
  const index=options.indexOf(document.activeElement);
  const start=index<0?(direction>0?-1:0):index;
  options[(start+count+direction)%count]?.focus();
  return;
 }
 listIndex.projects=(listIndex.projects+direction+count)%count;
 showProject(direction>0?'next':'prev');
}
function projectCommand(action){
 if(action==='prev'||action==='next')return stepProject(action==='next'?1:-1);
 if(action==='list'){
  if(history.state?.fromProjectGrid){history.back();return;}
  projectMenu=true;
 }
 showProject(action);
}
display.addEventListener('pointerdown',pageMotion.cancel);
display.addEventListener('click',e=>{
 const target=e.target.closest('[data-project-action],[data-pick]');
 if(!target||current!=='projects'||target.closest('.project-out'))return;
 if(target.hasAttribute('data-pick')){
  listIndex.projects=Number(target.dataset.pick);
  projectMenu=false;
  history.pushState({...history.state,fromProjectGrid:true},'','#'+projectRoute());
  showProject('list');
 }else projectCommand(target.dataset.projectAction);
});
let projectDrag;
display.addEventListener('pointerdown',e=>{
 if(e.isPrimary&&e.button===0&&e.target.closest('.project-stage')&&!e.target.closest('a')){
  projectDrag={x:e.clientX,y:e.clientY,id:e.pointerId};
 }
});
display.addEventListener('pointercancel',()=>projectDrag=null);
display.addEventListener('pointerup',e=>{
 if(!projectDrag||projectDrag.id!==e.pointerId)return;
 const dx=e.clientX-projectDrag.x,dy=e.clientY-projectDrag.y;
 projectDrag=null;
 if(current==='projects'&&!projectMenu&&Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)*1.4)stepProject(dx<0?1:-1);
});
display.addEventListener('keydown',e=>{
 if(current==='projects'&&projectMenu&&['Home','End'].includes(e.key)){
  e.preventDefault();
  const options=pageMotion.current.querySelectorAll('.picker:not(.project-out) [data-pick]');
  options[e.key==='Home'?0:options.length-1]?.focus();
 }
 if(current==='projects'&&projectMenu&&['ArrowUp','ArrowDown'].includes(e.key)){
  e.preventDefault();
  const grid=pageMotion.current.querySelector('.picker:not(.project-out) .project-options');
  const columns=Number(getComputedStyle(grid).getPropertyValue('--columns'));
  const index=Number(e.target.dataset.pick);
  const next=index+(e.key==='ArrowDown'?columns:-columns);
  if(Number.isNaN(index))grid.firstElementChild.focus();
  else if(next<0)return;
  else if(next<grid.childElementCount)grid.children[next].focus();
  else if(index<grid.childElementCount-grid.childElementCount%columns)grid.lastElementChild.focus();
 }
});
display.addEventListener('pointermove',e=>{
 const thumb=e.target.closest('[data-photo],[data-video]');
 if(thumb&&e.pointerType!=='touch')selectThumbnail(Number(thumb.dataset.contentIndex));
});
display.addEventListener('focusin',e=>{
 const thumb=e.target.closest('[data-photo],[data-video]');
 if(thumb)selectThumbnail(Number(thumb.dataset.contentIndex));
});
display.addEventListener('keydown',e=>{
 const tab=e.target.closest('[data-photo-tab]');
 if(tab&&['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){
  e.preventDefault();
  const index=contentTabs.indexOf(tab.dataset.photoTab);
  setPhotoTab(contentTabs[e.key==='Home'?0:e.key==='End'?contentTabs.length-1:(index+(e.key==='ArrowRight'?1:contentTabs.length-1))%contentTabs.length]);
  return;
 }
});

// ---------------------------------------------------------------- photos
function changePhoto(direction){
 if(!photos.length)return;
 if(mobilePhotos.isOpen){
  const next=Math.max(0,Math.min(photos.length-1,photoIndex+direction));
  if(next===photoIndex)return;
  photoIndex=next;
  selectThumbnail(photoTab==='all'?videos.length+photoIndex:photoIndex);
  mobilePhotos.update(photoIndex,direction);
  history.replaceState(photoHistory(),'',location.href);
  return;
 }
 photoIndex=(photoIndex+direction+photos.length)%photos.length;
 if(photoTab==='all')allIndex=videos.length+photoIndex;
 const viewerFocused=document.activeElement?.classList.contains('lcd-show-img');
 const focusedStep=document.activeElement?.dataset.photoStep;
 pageMotion.replace('photos',slideshowView(viewState()),true);
 bindDesktopZoom();
 watchImages();
 history.replaceState(photoHistory(),'',location.href);
 if(viewerFocused)display.querySelector('.lcd-show-img')?.focus({preventScroll:true});
 else if(focusedStep)display.querySelector(`[data-photo-step="${focusedStep}"]`)?.focus({preventScroll:true});
 if(!reducedMotion.matches&&!keyboardNavigation()){
  display.querySelector('.lcd-show-img img').animate([{opacity:.5},{opacity:1}],{duration:180,easing:'ease-out'});
 }
}
function selectThumbnail(index,{focus=false}={}){
 const grid=display.querySelector('.lcd-thumbs');
 if(!grid)return;
 const items=contentItems(viewState()),count=items.length;
 if(!count)return;
 const next=(index+count)%count,entry=items[next];
 if(photoTab==='all')allIndex=next;
 if(entry.type==='video')videoIndex=entry.index;else photoIndex=entry.index;
 grid.querySelectorAll('[data-content-index]').forEach((b,i)=>b.setAttribute('aria-current',String(i===next)));
 display.querySelector('.lcd-index-cap').innerHTML=indexCaption(viewState());
 if(focus){
  const target=grid.querySelector(`[data-content-index="${next}"]`);
  target?.focus({preventScroll:true});
  target?.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});
 }
}
function changeVideo(direction){
 if(videos.length<2)return;
 videoIndex=(videoIndex+direction+videos.length)%videos.length;
 if(photoTab==='all')allIndex=videoIndex;
 render('photos',{keepPhotoMode:true});
 history.replaceState(photoHistory(),'',location.href);
}
function setPhotoTab(tab){
 if(!contentTabs.includes(tab))return;
 photoTab=tab;photoMode='index';
 render('photos',{keepPhotoMode:true});
 history.replaceState(photoHistory(),'',location.href);
 display.querySelector(`[data-photo-tab="${tab}"]`)?.focus({preventScroll:true});
}
function setPhotoMode(mode,{focus=false}={}){
 if(mode==='index'&&history.state?.photoDetail){history.back();return;}
 const wasIndex=photoMode==='index';
 if(wasIndex&&mode!=='index')history.replaceState(photoHistory(),'',location.href);
 photoMode=mode;
 if(!cameraDesktop.matches&&mode==='show'){
  mobilePhotos.open(photoIndex,{origin:display.querySelector(`[data-photo="${photoIndex}"]`)});
  if(wasIndex)history.pushState({...photoHistory(),photoDetail:true},'',location.href);
  return;
 }
 render('photos',{keepPhotoMode:true,focus:false});
 if(wasIndex&&mode!=='index')history.pushState({...photoHistory(),photoDetail:true},'',location.href);
 if(focus){
  const target=mode==='index'?display.querySelector(`[data-content-index="${selectedContentIndex(viewState())}"]`):display.querySelector(mode==='play'?'.lcd-all':'.lcd-show-img');
  target?.focus({preventScroll:true});
  if(mode==='index')target?.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});
 }
}
function photoHistory(){return {cardId:activeCard.id,photoMode,photoTab,photoIndex,videoIndex,allIndex,photoDetail:photoMode!=='index'&&current==='photos'};}
function watchImages(){
 pageMotion.current.querySelectorAll('.lcd-show-img img,.lcd-live .lcd-feed,.lcd-thumbs img').forEach(img=>{
  const host=img.parentElement;
  const finish=()=>{host.removeAttribute('data-image-loading');host.classList.remove('image-failed');};
  const fail=()=>{finish();host.classList.add('image-failed');};
  if(img.complete){if(img.naturalWidth)finish();else fail();return;}
  host.setAttribute('data-image-loading','');
  img.addEventListener('load',finish,{once:true});
  img.addEventListener('error',fail,{once:true});
 });
}
let lastPhotoScroll=0;
document.addEventListener('wheel',e=>{
 if(!cameraDesktop.matches)return;
 if(current!=='photos'||photoMode!=='show'||e.ctrlKey||!e.target.closest('.lcd-show-img'))return;
 if(desktopZoom?.zoomed){e.preventDefault();return;}
 const delta=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY;
 if(Math.abs(delta)<8)return;
 e.preventDefault();
 const now=performance.now();
 if(now-lastPhotoScroll<260)return;
 lastPhotoScroll=now;changePhoto(delta>0?1:-1);
},{passive:false});
let photoGesture=null;
document.addEventListener('pointerdown',e=>{
 const viewer=e.target.closest('.lcd-show-img');
 if(!viewer||e.button!==0||desktopZoom?.zoomed)return;
 photoGesture={x:e.clientX,y:e.clientY,pointerId:e.pointerId};
});
document.addEventListener('pointerup',e=>{
 if(!photoGesture||e.pointerId!==photoGesture.pointerId)return;
 const dx=e.clientX-photoGesture.x,dy=e.clientY-photoGesture.y;
 photoGesture=null;
 if(current==='photos'&&photoMode==='show'&&Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)*1.3)changePhoto(dx<0?1:-1);
});
document.addEventListener('pointercancel',()=>{photoGesture=null;});

// ---------------------------------------------------------------- hardware wheel
// The physical wheel steps through the four printed sections. Inside the menu it moves the
// selection instead. Dragging preserves a simple click until a real turn starts.
const sectionWheel=document.querySelector('.dial');
const wheelSections=['contact','projects','photos','resume'];
let wheelScroll=0,wheelScrollAt=0,wheelChangedAt=-Infinity;
function stepWheel(direction){
 if(!cameraMenu.hidden){selectMenu(menuIndex+direction,{focus:true});return;}
 const index=wheelSections.indexOf(current);
 const next=index<0?(direction>0?0:wheelSections.length-1)
  :(index+direction+wheelSections.length)%wheelSections.length;
 render(wheelSections[next]);
}
sectionWheel.addEventListener('wheel',e=>{
 if(e.ctrlKey)return;
 const delta=Math.abs(e.deltaY)>Math.abs(e.deltaX)?e.deltaY:e.deltaX;
 if(!delta)return;
 e.preventDefault();
 const now=performance.now();
 if(now-wheelScrollAt>160||Math.sign(delta)!==Math.sign(wheelScroll))wheelScroll=0;
 wheelScrollAt=now;
 wheelScroll+=delta*(e.deltaMode===1?16:e.deltaMode===2?200:1);
 if(Math.abs(wheelScroll)>=36&&now-wheelChangedAt>=220){
  stepWheel(Math.sign(wheelScroll));wheelScroll=0;wheelChangedAt=now;
 }
},{passive:false});
sectionWheel.addEventListener('keydown',e=>{
 if(!['ArrowUp','ArrowDown'].includes(e.key)||e.altKey||e.ctrlKey||e.metaKey)return;
 e.preventDefault();stepWheel(e.key==='ArrowDown'?1:-1);
});
// Dragging turns the wheel 1:1 with the pointer (camera3d.js draws it from 'camera-wheel'
// events). The section under the red segment opens as soon as the segment reaches it.
const WHEEL_ANGLE={contact:0,projects:-Math.PI/2,photos:Math.PI,resume:Math.PI/2};
let dialAngle=0;
function nearAngle(angle,reference){return angle+Math.round((reference-angle)/(2*Math.PI))*2*Math.PI;}
function sendWheel(angle,active){
 setDialIndicator(active?-angle*180/Math.PI:dialAngles[current]);
 document.dispatchEvent(new CustomEvent('camera-wheel',{detail:{angle,active}}));
}
let wheelDrag=null,wheelSuppressClick=false;
function wheelPoint(e){
 if(cameraBody.classList.contains('camera-embedded')){
  const rect=cameraBody.getBoundingClientRect();
  const local=new DOMPoint(e.clientX-rect.left,e.clientY-rect.top)
   .matrixTransform(new DOMMatrix(getComputedStyle(sectionWheel).transform).inverse());
  return {x:local.x-sectionWheel.offsetWidth/2,y:local.y-sectionWheel.offsetHeight/2};
 }
 const rect=sectionWheel.getBoundingClientRect();
 const x=e.clientX-rect.left-rect.width/2,y=e.clientY-rect.top-rect.height/2;
 return cameraDesktop.matches||widePhone.matches?{x,y}:{x:y,y:-x};
}
const widePhone=matchMedia('(max-width:1000px) and (orientation:landscape)');
sectionWheel.addEventListener('pointerdown',e=>{
 if(e.button!==0||e.target.closest('.dial-center'))return;
 const p=wheelPoint(e);
 if(Math.hypot(p.x,p.y)<sectionWheel.offsetWidth*.23)return;
 pageMotion.cancel();
 clearTimeout(shutterTimer);
 wheelSuppressClick=false;
 const base=nearAngle(WHEEL_ANGLE[current]??0,dialAngle);
 wheelDrag={id:e.pointerId,startView:current,angle:Math.atan2(p.y,p.x),travel:0,menuTravel:0,base,dial:base,x:e.clientX,y:e.clientY,turning:false};
});
sectionWheel.addEventListener('pointermove',e=>{
 if(!wheelDrag||e.pointerId!==wheelDrag.id)return;
 if(!wheelDrag.turning&&Math.hypot(e.clientX-wheelDrag.x,e.clientY-wheelDrag.y)<8)return;
 if(!wheelDrag.turning){
  wheelDrag.turning=true;wheelSuppressClick=true;
  sectionWheel.setPointerCapture(e.pointerId);sectionWheel.classList.add('is-turning');
 }
 const p=wheelPoint(e),angle=Math.atan2(p.y,p.x);
 const delta=Math.atan2(Math.sin(angle-wheelDrag.angle),Math.cos(angle-wheelDrag.angle));
 wheelDrag.angle=angle;wheelDrag.travel+=delta;
 e.preventDefault();
 if(!cameraMenu.hidden){
  // In the menu the wheel steps the selection, one item per 60° of turn.
  wheelDrag.menuTravel+=delta;
  const turn=Math.PI/3;
  while(Math.abs(wheelDrag.menuTravel)>=turn){
   const direction=Math.sign(wheelDrag.menuTravel);stepWheel(direction);wheelDrag.menuTravel-=direction*turn;
  }
  return;
 }
 // Clockwise on screen is a negative wheel angle (see WHEEL_ANGLE).
 wheelDrag.dial=wheelDrag.base-wheelDrag.travel;
 sendWheel(wheelDrag.dial,true);
 const section=wheelSections[((Math.round(-wheelDrag.dial/(Math.PI/2))%4)+4)%4];
 if(section!==current)render(section);
});
function endWheelDrag(e){
 if(!wheelDrag||e.pointerId!==wheelDrag.id)return;
 const {turning:turned,startView}=wheelDrag;
 if(turned){dialAngle=wheelDrag.dial;sendWheel(wheelDrag.dial,false);}
 wheelDrag=null;sectionWheel.classList.remove('is-turning');
 if(turned&&e.type==='pointerup'&&cameraMenu.hidden&&current!==startView){
  if(!cameraDesktop.matches)window.scrollTo({top:0,behavior:'instant'});
  pageMotion.enter(current);
 }
 if(turned)setTimeout(()=>{wheelSuppressClick=false;},0);
}
document.addEventListener('pointerup',endWheelDrag);
document.addEventListener('pointercancel',e=>{endWheelDrag(e);wheelSuppressClick=false;});
// Touch first captures the label under the finger. Transferring capture to the
// ring releases that label and bubbles a loss event before the drag is finished.
sectionWheel.addEventListener('lostpointercapture',e=>{
 if(e.target===sectionWheel)endWheelDrag(e);
});
sectionWheel.addEventListener('click',e=>{
 if(wheelSuppressClick){e.preventDefault();e.stopImmediatePropagation();wheelSuppressClick=false;}
},true);
// A click on the ring between the printed sections picks the nearest one, so the whole wheel works.
sectionWheel.addEventListener('click',e=>{
 if(e.detail===0||e.target.closest('.dial-item,.dial-center')||!cameraMenu.hidden)return;
 const p=wheelPoint(e);
 if(Math.hypot(p.x,p.y)<sectionWheel.offsetWidth*.16)return;
 const quarter=((Math.round(Math.atan2(p.y,p.x)/(Math.PI/2))%4)+4)%4;
 render(['projects','photos','resume','contact'][quarter],{focus:true});
});
// The centre button confirms the menu selection while the menu is open.
document.querySelector('.dial-center').addEventListener('click',e=>{
 if(cameraMenu.hidden)return;
 e.preventDefault();e.stopImmediatePropagation();
 render(menuButtons[menuIndex].dataset.view,{focus:true});
},true);

// ---------------------------------------------------------------- clicks and keys
display.addEventListener('click',async event=>{
 const button=event.target.closest('[data-copy-email]');
 if(!button)return;
 const status=display.querySelector('.copy-status');
 try {
  await navigator.clipboard.writeText(button.dataset.copyEmail);
  if(!button.isConnected)return;
  button.classList.add('copied');
  status.textContent='Email copied';
  if(!reducedMotion.matches)button.animate([{scale:1},{scale:1.08},{scale:1}],{duration:220,easing:'ease-out'});
 }catch{
  if(!button.isConnected)return;
  const range=document.createRange();
  range.selectNodeContents(button.previousElementSibling);
  const selection=window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  status.textContent='Address selected for copying';
 }
 clearTimeout(button.confirmation);
 button.confirmation=setTimeout(()=>{
  button.classList.remove('copied');
  status.textContent='';
 },2000);
});
document.addEventListener('pointerdown',()=>{document.documentElement.dataset.navigation='pointer';},{passive:true});
document.addEventListener('keydown',()=>{document.documentElement.dataset.navigation='keyboard';},true);
document.addEventListener('click',e=>{
 if(e.target.closest('[data-swap-sd]')){cardSwap.open();return;}
 const target=e.target.closest('[data-play-video],[data-view],[data-open-preview],[data-close-menu],[data-photo],[data-video],[data-photo-tab],[data-photo-mode],[data-photo-step],[data-video-step]');
 if(!target)return;
 if(target.matches('a[data-view]')){
  if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
 }
 if(target.hasAttribute('data-play-video')){
  // Load YouTube only on request. If the owner has embedding turned off, YouTube's own
  // message offers "Watch on YouTube".
  const v=videos[videoIndex];
  target.outerHTML=`<iframe src="https://www.youtube-nocookie.com/embed/${v.id}?autoplay=1&rel=0&playsinline=1" title="${v.title}" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>`;
 }
 else if(target.hasAttribute('data-open-preview'))render(menuButtons[menuIndex].dataset.view,{focus:true});
 else if(!cameraDesktop.matches&&menuButtons.includes(target))selectMenu(menuButtons.indexOf(target),{focus:true});
 else if(target.hasAttribute('data-close-menu'))setMenuOpen(false,{focus:true});
 else if(target.dataset.view==='photos'&&current==='photos'&&photoMode!=='index')setPhotoMode('index',{focus:true});
 else if(target.dataset.view)render(target.dataset.view,{focus:true});
 else if(target.dataset.photo){photoIndex=Number(target.dataset.photo);setPhotoMode('show',{focus:true});}
 else if(target.dataset.video){videoIndex=Number(target.dataset.video);setPhotoMode('play',{focus:true});}
 else if(target.dataset.photoTab)setPhotoTab(target.dataset.photoTab);
 else if(target.dataset.videoStep)changeVideo(Number(target.dataset.videoStep));
 else if(target.dataset.photoMode)setPhotoMode(target.dataset.photoMode,{focus:true});
 else if(target.dataset.photoStep)changePhoto(Number(target.dataset.photoStep));

});
// The shutter flash leads to one page change, directly to the Photos filter.
document.addEventListener('camera-inspect',()=>{
 cardSwap.reset();
 cardSwap.warm('manual');
 setMenuOpen(false);
 pageMotion.cancel();
 clearTimeout(shutterTimer);
});
document.addEventListener('camera-underside',()=>{
 if(current!=='photos'||photoMode!=='index')render('photos',{instant:true});
 window.scrollTo({top:0,behavior:'instant'});
 cardSwap.underside();
});
document.addEventListener('camera-shutter',()=>{
 clearTimeout(shutterTimer);
 shutterTimer=setTimeout(()=>render('photos/photos',{focus:true}),reducedMotion.matches?0:140);
});
// Playback opens the Videos tab of Content (YouTube itself is on the 3D camera's record button).
document.querySelector('.hardware-playback')?.addEventListener('click',()=>setPhotoTab('videos'));
document.getElementById('previous').addEventListener('click',()=>step(-1));
document.getElementById('next').addEventListener('click',()=>step(1));
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||cardSwap.isOpen||document.documentElement.classList.contains('camera-inspection'))return;
 if(e.key==='Escape'&&!cameraMenu.hidden){e.preventDefault();setMenuOpen(false,{focus:true});return;}
 if(e.key==='Escape'&&current==='projects'&&!projectMenu){
  e.preventDefault();projectCommand('list');return;
 }
 if(e.key==='Escape'&&current==='photos'&&photoMode!=='index'){e.preventDefault();setPhotoMode('index',{focus:true});return;}
 if(e.altKey||e.ctrlKey||e.metaKey||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();step(e.key==='ArrowRight'?1:-1);}
});

// ---------------------------------------------------------------- LCD scale
// Desktop lays the screen out at 620 × 465 and zooms it to the projected LCD size.
const screenElement=lcd.parentElement;
function fitLCD(){
 if(!cameraDesktop.matches){lcd.style.removeProperty('zoom');lcd.style.removeProperty('--sd-hit-size');lcd.style.removeProperty('--reading-size');return;}
 const width=screenElement.clientWidth;
 if(width){
  const scale=width/620;
  lcd.style.zoom=String(scale);
  lcd.style.setProperty('--reading-size',Math.max(16,Math.ceil(14/scale))+'px');
  lcd.style.setProperty('--sd-hit-size',`${Math.max(44,Math.ceil(44/scale))}px`);
 }
}
new ResizeObserver(fitLCD).observe(screenElement);
cameraDesktop.addEventListener('change',()=>{fitLCD();render(current==='projects'?projectRoute():current,{hash:false,instant:true,keepPhotoMode:true});});
fitLCD();

function hashView(){
 const route=location.hash.slice(1);
 return ['photos','outside'].includes(route)?'content/photos':route||'home';
}
window.addEventListener('popstate',e=>{
 if(current==='projects'&&!projectMenu&&hashView()==='projects'&&cameraMenu.hidden){
  projectMenu=true;
  showProject('list');
  return;
 }
 cardSwap.reset();
 if(availableCards.some(card=>card.id===e.state?.cardId)&&activeCard.id!==e.state.cardId){
  insertMemoryCard(e.state.cardId);
  try { sessionStorage.setItem('portfolio.sd-card',activeCard.id); } catch {}
 }
 const state=e.state?.cardId===activeCard.id?e.state:null;
 const leavingPhoto=cameraDesktop.matches&&current==='photos'&&photoMode==='show'&&state?.photoMode==='index'&&normalise(hashView().split('/')[0])==='photos';
 if(leavingPhoto){
  photoMode='index';
  photoTab=state.photoTab;
  allIndex=photoTab==='all'?videos.length+photoIndex:allIndex;
  render(hashView(),{hash:false,keepPhotoMode:true});
  selectThumbnail(photoTab==='all'?allIndex:photoIndex,{focus:true});
  history.replaceState(photoHistory(),'',location.href);
  return;
 }
 const closeMobilePhoto=mobilePhotos.isOpen&&!cameraDesktop.matches&&normalise(location.hash.slice(1).split('/')[0])==='photos'&&(state?.photoMode||'index')==='index'&&['photos','all'].includes(state?.photoTab||'all');
 if(closeMobilePhoto){
  photoMode='index';photoTab=state?.photoTab||'all';
  allIndex=photoTab==='all'?videos.length+photoIndex:allIndex;
  mobilePhotos.close();
  selectThumbnail(photoTab==='all'?videos.length+photoIndex:photoIndex);
  history.replaceState(photoHistory(),'',location.href);
  return;
 }
 photoMode=state?.photoMode||'index';
 const filter=state?.photoTab||hashView().split('/')[1];
 photoTab=contentTabs.includes(filter)?filter:'all';
 allIndex=state?.allIndex||0;
 photoIndex=state?.photoIndex||0;videoIndex=state?.videoIndex||0;
 render(hashView(),{hash:false,keepPhotoMode:true,focus:true});
 if(current==='photos'&&photoMode==='index')selectThumbnail(selectedContentIndex(viewState()),{focus:true});
});
render(hashView(),{hash:false,instant:true});
history.replaceState(photoHistory(),'',location.href);
document.documentElement.classList.add('js');
