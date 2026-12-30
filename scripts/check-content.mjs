// Check mixed-media identity, order, selection and project-only lists.
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import {photoThumb,memoryCards,activeCard,insertMemoryCard,contentItems,selectedContentIndex,photos,videos,lists,viewHTML,indexCaption} from '../site/portfolio-views.js';
const base={mobile:false,listIndex:{projects:0},photoMode:'index',photoTab:'all',allIndex:0,photoIndex:0,videoIndex:0};
const all=contentItems(base);
assert.equal(all.length,videos.length+photos.length);
assert.deepEqual(all.slice(0,videos.length).map(e=>e.item),videos);
assert.deepEqual(all.slice(videos.length).map(e=>e.item),photos);
for(const photoTab of ['all','videos','photos']){
 const state={...base,photoTab},items=contentItems(state);
 const html=viewHTML('photos',state);
 assert.deepEqual([...html.matchAll(/data-photo-tab="([^"]+)"/g)].map(m=>m[1]),['all','videos','photos']);
 assert.equal((html.match(/data-content-index=/g)||[]).length,items.length);
 assert.equal((html.match(/aria-current="true"/g)||[]).length,1);
 assert.match(html,new RegExp(`aria-labelledby="content-tab-${photoTab}"`));
}
for(let allIndex=0;allIndex<all.length;allIndex++){
 const state={...base,allIndex},entry=all[allIndex];
 assert.equal(selectedContentIndex(state),allIndex);
 assert.ok(indexCaption(state).includes(entry.item.title));
 assert.ok(indexCaption(state).includes(`${allIndex+1} / ${all.length}`));
 const html=viewHTML('photos',state);
 assert.match(html,new RegExp(`data-${entry.type}="${entry.index}" data-content-index="${allIndex}" aria-current="true"`));
}
assert.match(viewHTML('photos',{...base,photoMode:'show'}),/Back to content/);
assert.match(viewHTML('photos',{...base,photoMode:'play'}),/Back to content/);
for(const mobile of [false,true]){
 const html=viewHTML('projects',{...base,mobile,projectMenu:true});
 assert.doesNotMatch(html,/data-view="content\/videos"|>Content<|Watch videos/);
 assert.deepEqual(lists.projects.items.map(item=>item.name),['Studio Stack','NerveUI','Copy Cabinet','Home Server','RolesAhead','Shorts Studio','Jenna’s Recipes']);
 assert.equal((html.match(/<button data-pick=/g)||[]).length,lists.projects.items.length);
}
const picker=viewHTML('projects',{...base,projectMenu:true});
assert.doesNotMatch(picker,/<video/,'idle grid must not fetch videos');
const mobileProjects=index=>viewHTML('projects',{...base,mobile:true,listIndex:{projects:index}});
for(const [index,project] of lists.projects.items.entries()){
 assert.ok(mobileProjects(index).includes(`data-work="${project.id}"`));
 const html=viewHTML('projects',{...base,listIndex:{projects:index}});
 if(project.id==='home-server'){
  assert.doesNotMatch(html+mobileProjects(index),/data-tour/);
 }else{
  for(const [size,markup] of [['thumb',picker],['d',html],['m',mobileProjects(index)]]){
   const path=`assets/projects/tours/${project.tour}-${size}.mp4`;
   assert.ok(markup.includes(`data-tour="${path}"`),`wrong walkthrough for ${project.name} (${size})`);
   assert.ok(existsSync(new URL('../site/'+path,import.meta.url)),`missing ${path}`);
  }
  assert.match(html,/data-tour-toggle hidden/);
 }
 if(['rolesahead','shorts-studio'].includes(project.id)){
  assert.doesNotMatch(html+mobileProjects(index),/lcd-cta|Try the demo|href="undefined"/);
 }else{
  assert.match(project.url,/^https:\/\//);
  for(const view of [html,mobileProjects(index)]){
   assert.ok(view.includes('href="'+project.url+'"'));
   assert.ok(view.includes(project.cta));
  }
 }
 for(const src of [project.img,project.screenshot].filter(Boolean))assert.ok(existsSync(new URL("../site/"+src,import.meta.url)),`missing ${src}`);
}
for(const photo of memoryCards.flatMap(card=>card.photos)){
 for(const src of [photo.src,photoThumb(photo.src)])assert.ok(existsSync(new URL('../site/'+src,import.meta.url)),`missing ${src}`);
}
insertMemoryCard('high-school');
assert.equal(activeCard.id,'high-school');
assert.equal(contentItems(base).length,0);
assert.match(viewHTML('photos',base),/This card is empty/);
assert.match(viewHTML('photos',base),/High School, switch SD card collection/);
for(const [id,count] of [['childhood',2],['college',11]]){
 insertMemoryCard(id);
 assert.equal(activeCard.id,id);
 assert.equal(contentItems(base).length,count);
 assert.equal(videos.length,0);
 const gallery=viewHTML('photos',{...base,photoTab:'photos'});
 assert.equal((gallery.match(/class="lcd-thumb-full"/g)||[]).length,count);
}
insertMemoryCard('all');
assert.deepEqual(contentItems(base),all,'inserting the Portfolio card restores all original media');
console.log('PASS: mixed media order/identity, filters, captions, selection, return labels and project-only lists.');
