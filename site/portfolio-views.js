export const photoThumb=src=>src.replace('photography/','photography/thumbs/').replace(/\.jpg$/,'.webp');
import { extraMemoryCards } from './sd-cards.js?v=rooms-2';
import { socialIcons } from './social-icons.js?v=contact-socials-20261117-1';
import { sections } from './sections.js?v=content-names-20261117-1';

const EMAIL='roger@rogermckz.dev';
const YOUTUBE='https://www.youtube.com/@RogerMcKenzie1';
const RESUME='https://docs.google.com/document/d/15JX0X1Reny-b6ptbkC4ADLikTLXrJYg3';
const svg=d=>`<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const ICON={
 copy:svg('<rect x="9" y="9" width="11" height="12" rx="2"/><path d="M15 6V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1"/>'),
 check:svg('<path d="m4 12 5 5L20 6"/>'),
 out:svg('<path d="M7 17 17 7M9 7h8v8"/>'),
 left:svg('<path d="m15 6-6 6 6 6"/>'),
 right:svg('<path d="m9 6 6 6-6 6"/>'),
 pause:svg('<path d="M8 5v14M16 5v14"/>'),
 play:svg('<path d="M7 5v14l12-7z"/>'),
 grid:svg('<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/><rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>'),
 photo:svg('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 17 5-5 4 4 3-3 4 4"/>'),
 video:svg('<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3"/>'),
 mail:svg('<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="m4 7 8 6 8-6"/>'),
 expand:svg('<path d="m6 9 6 6 6-6"/>'),
 download:svg('<path d="M12 4v12M6 11l6 6 6-6M5 20h14"/>')
};
const external='target="_blank" rel="noopener noreferrer"';
const contactProfiles=[{"id":"linkedin","label":"LinkedIn","url":"https://www.linkedin.com/in/rogermckenzie/"},{"id":"youtube","label":"YouTube","url":"https://www.youtube.com/@RogerMcKenzie1"},{"id":"instagram","label":"Instagram","url":"https://www.instagram.com/rogermckz/"},{"id":"tiktok","label":"TikTok","url":"https://www.tiktok.com/@rogermckz"}];
const contactIconsHTML=contactProfiles.map(profile=>socialIcons[profile.id]).join('');
const contactSocialLinks=`<div class="lcd-links contact-social-links">${contactProfiles.map(profile=>`<a href="${profile.url}" ${external}>${socialIcons[profile.id]}<span>${profile.label}</span></a>`).join('')}</div>`;

const photos=[
 {src:'assets/photography/sunset-cathedral.jpg',alt:'Orange sunset over a cathedral silhouette and city rooftops',title:'Cathedral sunset',location:'Washington, DC',year:'2026'},
 {src:'assets/photography/terrace-lights.jpg',alt:'Rooftop terrace with string lights over a city at night',title:'Terrace lights',location:'',year:'2026'},
 {src:'assets/photography/caesars-palace.jpg',alt:'Caesars Palace entrance at golden hour with crowds on the Las Vegas Strip',title:'Caesars Palace',location:'Las Vegas, NV',year:'2026'},
 {src:'assets/photography/north-beach-night.jpg',alt:'North Beach street scene at night with neon signs and city lights',title:'North Beach nights',location:'San Francisco, CA',year:'2026'}
];
// Add a video with its YouTube id; 'vertical' is for Shorts. The grid fills the last slot
// with a link to the channel while there are fewer than four.
const videos=[
 {id:'hrOAiSEx3Ww',title:'AfroTech 2025',location:'Houston, TX',year:'2025',vertical:true}
];
const memoryCards=[
 {id:'all',name:'Portfolio',photos:[...photos],videos:[...videos]},
 ...extraMemoryCards
];
let activeCard=memoryCards[0];
function insertMemoryCard(id){
 const card=memoryCards.find(item=>item.id===id);
 if(!card)return;
 activeCard=card;
 photos.splice(0,photos.length,...card.photos);
 videos.splice(0,videos.length,...card.videos);
}
const lists={
 projects:{label:sections.projects,items:[
  {
    "id": "studio-stack",
    "tour": "studio-stack",
    "name": "Studio Stack",
    "img": "assets/projects/studio-stack-m.webp?v=tour",
    "alt": "Studio Stack product tour showing equipment booking and QR checkout",
    "text": "I built the booking backend for UF production crews to reserve gear.",
    "url": "https://main.dxs0q7vrz4oko.amplifyapp.com/about/product-tour/",
    "cta": "See the app",
    "screenshot": "assets/projects/studio-stack-d.webp?v=tour"
  },
  {
    "id": "nerve",
    "tour": "nerve-ui",
    "name": "NerveUI",
    "img": "assets/projects/nerve-ui-m.webp",
    "alt": "NerveUI component library and design tokens",
    "text": "I built a React library where you can try components and copy the code.",
    "url": "https://rogermckenzie.github.io/Nerve/",
    "screenshot": "assets/projects/nerve-ui-d.webp",
    "cta": "Open UI Kit"
  },
  {
    "id": "synapse",
    "tour": "copy-cabinet",
    "name": "Copy Cabinet",
    "img": "assets/projects/copy-cabinet-m.webp",
    "alt": "Copy Cabinet prompt library by department",
    "text": "I built a prompt library that teams can search, fill in and reuse.",
    "url": "https://rogermckenzie.github.io/CopyCabinet/",
    "screenshot": "assets/projects/copy-cabinet-d.webp",
    "cta": "Open app"
  },
  {
    "id": "home-server",
    "name": "Home Server",
    "img": "assets/home-server.webp",
    "alt": "My open OptiPlex with the fan lifted above the motherboard",
    "text": "I rebuilt a Dell server with memory and drives from a broken laptop.",
    "url": "https://github.com/RogerMcKenzie/home-server",
    "cta": "See the build"
  },
  {
    "id": "rolesahead",
    "tour": "rolesahead-v3",
    "name": "RolesAhead",
    "img": "assets/projects/rolesahead-m.webp?v=3",
    "alt": "RolesAhead batch review with application stages and résumé scores",
    "text": "I built a tracker to review applications in batches and follow each one through interviews.",
    "screenshot": "assets/projects/rolesahead-d.webp?v=3"
  },
  {
    "id": "shorts-studio",
    "tour": "shorts-studio-v3",
    "name": "Shorts Studio",
    "img": "assets/projects/shorts-studio-m.webp?v=3",
    "alt": "Shorts Studio showing Kevin in Who Stole Your Height?",
    "text": "I built a studio where I can review a Short, read its script and flag scenes for edits.",
    "screenshot": "assets/projects/shorts-studio-d.webp?v=3"
  },
  {
    "id": "jennas-recipes",
    "tour": "jennas-recipes",
    "name": "Jenna’s Recipes",
    "img": "assets/projects/jennas-recipes-m.webp",
    "alt": "Jenna’s Recipes homepage and recipe search",
    "text": "I built a recipe finder that suggests meals from what’s in your kitchen.",
    "url": "https://jennarecipes.vercel.app",
    "cta": "Try the app",
    "screenshot": "assets/projects/jennas-recipes-d.webp"
  }
]}
};
const menuPreviews={
 projects:{img:lists.projects.items[0].img,text:''},
 photos:{img:'assets/photography/thumbs/sunset-cathedral.webp',text:''},
 resume:{document:`${RESUME}/preview`,text:''},
 contact:{img:'assets/profile-1080.webp',text:EMAIL}
};

function homeView(){
 return `<div class="lcd-live" data-image-loading><img class="lcd-feed" src="assets/profile.jpg" srcset="assets/profile-1080.webp 1080w, assets/profile.jpg 1512w" sizes="(max-width:1000px) 360px, 100vw" alt="Roger McKenzie" width="1512" height="1375" fetchpriority="high"><span class="lcd-status lcd-shadow" aria-hidden="true"><span class="lcd-rec"></span><span class="lcd-batt"><b></b></span></span><div class="lcd-focus" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
  <div class="lcd-who lcd-shadow"><h1>Roger McKenzie</h1><p>Software engineering, TypeScript&nbsp;&amp;&nbsp;photography</p></div></div>`;
}

function tourSource(item,size){
 return item.tour?` data-tour="assets/projects/tours/${item.tour}-${size}.mp4"`:'';
}

function projectView({listIndex,mobile,projectMenu=false}){
 const items=lists.projects.items,index=listIndex.projects,item=items[index];
 const heading='<h1 class="lcd-sr">Projects</h1>';
 if(projectMenu)return `<section class="showcase picker">${heading}
  <div class="project-options" aria-label="All projects">${items.map((p,i)=>`
   <button data-pick="${i}" aria-current="${i===index}">
    <span class="project-thumb"${tourSource(p,'thumb')}>
     <img data-work="${p.id}" src="${p.screenshot||p.img}" alt="" draggable="false">
    </span>
    <span>${p.name}${i===index?ICON.check:''}</span>
   </button>`).join('')}
  </div></section>`;
 const src=mobile?item.img:item.screenshot||item.img;
 return `<section class="showcase ${!mobile&&!item.screenshot?'project-split':''}" data-work="${item.id}">
  ${heading}
  <div class="project-stage">
   <div class="project-art"${tourSource(item,mobile?'m':'d')}>
    <span>Loading image</span>
    <img src="${src}" alt="${item.alt}" draggable="false" fetchpriority="high">
   </div>
   <div class="project-caption">
    <h2>${item.name}</h2>
    <p>${item.text}</p>
    ${item.url?`<a class="lcd-cta" href="${item.url}" ${external}>${item.cta}${ICON.out}</a>`:''}
   </div>
  </div>
  <div class="project-actions">
   <button data-project-action="list">${ICON.grid}All projects</button>
   ${item.tour?`<button data-tour-toggle hidden aria-label="Pause walkthrough">${ICON.pause}${ICON.play}</button>`:''}
   <button data-project-action="prev" aria-label="Previous project">${ICON.left}</button>
   <button data-project-action="next" aria-label="Next project">${ICON.right}</button>
  </div>
  <span class="lcd-sr" role="status">${item.name}, ${index+1} of ${items.length}</span>
 </section>`;
}
function photoPlace(p){return [p.location,p.year].filter(Boolean).join('<br>');}
function slideshowView({photoIndex,photoTab}){
 const p=photos[photoIndex],n=photoIndex+1;
 const place=[p.location,p.year].filter(Boolean).join(', ');
 return `<div class="lcd-show lcd-photo-playback">
  <button type="button" class="lcd-show-img lcd-photo-zoom" data-viewing="${photoIndex}" aria-label="Zoom in on ${p.alt}" aria-disabled="true"><img src="${p.src}" alt="${p.alt}" width="${p.width??1574}" height="${p.height??2200}" draggable="false"></button>
  <footer class="lcd-photo-controls">
   <div class="lcd-photo-caption"><h1>${p.title}</h1>${place?`<p class="lcd-place">${place}</p>`:''}</div>
   <div class="lcd-photo-actions">
    <button class="lcd-all" data-photo-mode="index">${ICON.grid}${photoTab==='all'?'Back to content':'All photos'}</button>
    <button class="lcd-arrow" data-photo-step="-1" aria-label="Previous photograph">${ICON.left}</button>
    <span class="lcd-photo-count">${n} / ${photos.length}</span>
    <button class="lcd-arrow" data-photo-step="1" aria-label="Next photograph">${ICON.right}</button>
   </div>
  </footer>
 </div>`;
}
const contentTabs=Object.freeze(['all','videos','photos']);
function contentItems({photoTab}){
 const movieItems=videos.map((item,index)=>({type:'video',index,item}));
 const photoItems=photos.map((item,index)=>({type:'photo',index,item}));
 return photoTab==='videos'?movieItems:photoTab==='photos'?photoItems:[...movieItems,...photoItems];
}
function selectedContentIndex({photoTab,allIndex=0,videoIndex,photoIndex}){
 return photoTab==='all'?allIndex:photoTab==='videos'?videoIndex:photoIndex;
}
function indexCaption(state){
 const items=contentItems(state),index=selectedContentIndex(state),p=items[index]?.item;
 if(!p)return '';
 const place=[p.location,p.year&&!p.title.includes(p.year)?p.year:''].filter(Boolean).join(', ');
 return `<span>${p.title}</span><span class="lcd-dim">${place}</span><span class="lcd-dim">${index+1} / ${items.length}</span>`;
}
const videoThumb=v=>`https://i.ytimg.com/vi/${v.id}/${v.vertical?'oardefault':'maxresdefault'}.jpg`;
function thumbsHTML(state){
 if(!photos.length&&!videos.length)return '<p class="lcd-empty-media">This card is empty</p>';
 if(state.photoTab==='photos'&&!photos.length)return '<p class="lcd-empty-media">No photos on this card</p>';
 if(state.photoTab==='videos'&&!videos.length)return '<p class="lcd-empty-media">No videos on this card</p>';
 const tiles=contentItems(state).map(({type,index,item},i)=>{
  const movie=type==='video',src=movie?videoThumb(item):photoThumb(item.src);
  return `<button${movie?' class="lcd-video-tile"':''} data-${type}="${index}" data-content-index="${i}" aria-current="${i===selectedContentIndex(state)}" aria-label="${movie?'Play':'View'} ${item.title}"><img src="${src}"${item.fullThumbnail?' class="lcd-thumb-full"':''} alt="" width="214" height="143" loading="lazy" draggable="false">${movie?`<span class="lcd-play-badge">${ICON.play}</span>`:''}</button>`;
 });
 if(state.photoTab==='videos'&&videos.length<4)tiles.push(`<a class="lcd-channel-tile" href="${YOUTUBE}" ${external}><span>More on YouTube</span>${ICON.out}</a>`);
 return tiles.join('');
}
function indexView(state){
 const {photoTab}=state,labels={all:'All',videos:'Videos',photos:'Photos'};
 const items=contentItems(state);
 const archive=activeCard.id!=='all'&&items.length;
 const gridClass=photoTab==='all'&&videos.length===1&&photos.length===4?' is-portfolio':archive?(items.length>4?' is-many':items.length<3?' is-short':''):'';
 const filters=videos.length&&photos.length;
 const tabs=filters?`<div class="lcd-tabs lcd-narrow" role="tablist" aria-label="Content type">${contentTabs.map(tab=>`<button id="content-tab-${tab}" role="tab" data-photo-tab="${tab}" aria-controls="content-panel" aria-selected="${photoTab===tab}" tabindex="${photoTab===tab?'0':'-1'}" class="${photoTab===tab?'is-on':''}">${labels[tab]}</button>`).join('')}</div>`:
  `<h2 class="collection-title" id="collection-title">${videos.length?'Videos':'Photos'}</h2>`;
 const panel=filters?`role="tabpanel" aria-labelledby="content-tab-${photoTab}"`:'role="region" aria-labelledby="collection-title"';
 return `<div class="lcd-page lcd-index" data-content-filter="${photoTab}"><h1 class="lcd-sr">${sections.photos}</h1>
  ${tabs}
  <button type="button" class="lcd-sd-swap" data-swap-sd aria-expanded="false" aria-controls="sd-lcd-choices" aria-label="${activeCard.name}, switch SD card collection" title="Switch collection"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h8l4 4v14H5V5l2-2Z"/><path d="M9 6v4m3-4v4m3-3v3"/></svg><span>${activeCard.name}</span>${ICON.expand}</button>
  <div id="content-panel" class="lcd-thumbs${gridClass}" ${panel}>${thumbsHTML(state)}</div>
  <div class="lcd-index-cap" aria-live="polite">${indexCaption(state)}</div></div>`;
}
function resumeView(){
 const doc=`<div class="lcd-doc resume-viewer" data-loading>
  <span class="resume-loading" role="status">Loading résumé</span>
  <iframe class="resume-frame" src="${RESUME}/preview" title="Roger McKenzie’s résumé" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
 </div>`;
 const actions=`<a class="lcd-plain" aria-label="Open résumé in Google Docs" href="${RESUME}/edit" ${external}>Open<span class="document-name"> résumé</span>${ICON.out}</a>
  <a class="lcd-cta" href="${RESUME}/export?format=pdf">Download PDF${ICON.download}</a>`;
 return `<section class="lcd-resume">
  <div class="lcd-resume-top"><h1>${sections.resume}</h1>${actions}</div>
  ${doc}
 </section>`;
}
function contactView(){
 return `<section class="lcd-contact">
  <h1>Get in touch</h1>
  <p>Email me about <a href="/contact">internships, software or photography</a>.</p>
  <div class="contact-email">
   <a class="lcd-cta" href="mailto:${EMAIL}">${ICON.mail}${EMAIL}</a>
   <button type="button" data-copy-email="${EMAIL}" aria-label="Copy email address" title="Copy email address">${ICON.copy}${ICON.check}</button>
  </div>
  <span class="copy-status" role="status"></span>
  ${contactSocialLinks}
 </section>`;
}
function videoView({videoIndex,photoTab}){
 const v=videos[videoIndex],n=videoIndex+1,many=videos.length>1;
 return `<div class="lcd-show lcd-movie"><div class="lcd-show-img${v.vertical?' is-vertical':''}"><button class="lcd-poster" data-play-video aria-label="Play ${v.title}"><img src="${videoThumb(v)}" alt="" draggable="false"><span class="lcd-play-badge is-large">${ICON.play}</span></button></div><div class="lcd-show-side is-left lcd-narrow"><h1>${v.title}</h1><span class="lcd-place">${photoPlace(v)}</span></div><div class="lcd-show-side is-right lcd-narrow">${many?`<span>${n} / ${videos.length}</span>`:''}<a class="lcd-all lcd-watch" href="https://www.youtube.com/watch?v=${v.id}" ${external}>Watch on YouTube${ICON.out}</a><button class="lcd-all" data-photo-mode="index">${ICON.grid}${photoTab==='all'?'Back to content':'All videos'}</button></div>${many?`<button class="lcd-arrow is-prev" data-video-step="-1" aria-label="Previous video">${ICON.left}</button><button class="lcd-arrow is-next" data-video-step="1" aria-label="Next video">${ICON.right}</button>`:''}</div>`;
}
function viewHTML(view,state){
 const {photoMode}=state;
 if(view==='home')return homeView(state);
 if(view==='projects')return projectView(state);
 if(view==='photos')return photoMode==='index'?indexView(state):photoMode==='play'?videoView(state):slideshowView(state);
 if(view==='resume')return resumeView();
 return contactView();
}


export { activeCard, memoryCards, insertMemoryCard, contentTabs, contentItems, selectedContentIndex, contactProfiles, contactIconsHTML, photos, videos, lists, menuPreviews, slideshowView, indexCaption, viewHTML };
