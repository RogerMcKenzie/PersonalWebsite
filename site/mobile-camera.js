import { EMAIL, PORTS, YOUTUBE } from './camera-extras.js?v=touch-2';

// The regular phone layout stays upright. Explore reuses the same live model as
// desktop, with the small physical switches laid out as separate touch targets.
export function createMobileCamera(camera, desktop, load) {
  const stage = camera.closest('.stage');
  const icon = path => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;
  const launch = document.createElement('button');
  launch.type = 'button';
  launch.className = 'mobile-explore';
  launch.setAttribute('aria-label', 'Explore the camera');
  launch.innerHTML = icon('M8 7 4 11l4 4M4 11h11a4 4 0 0 1 0 8h-3M7 4h7a8 8 0 0 1 8 8') + 'Explore';
  camera.append(launch);

  const header = document.createElement('div');
  header.className = 'inspect-header';
  header.innerHTML = `<button type="button" data-exit>${icon('M20 12H4m7 7-7-7 7-7')}Back to screen</button>
    <button type="button" data-reset>Reset</button>`;
  const panel = document.createElement('div');
  panel.className = 'inspect-panel';
  panel.innerHTML = `
    <div class="inspect-orbit">
      <button type="button" data-turn>${icon('M5 7v6h6M5 12a8 8 0 1 1 2 6')}Turn</button>
      <button type="button" data-tilt>${icon('M12 20V4M5 11l7-7 7 7')}Tilt</button>
      <button type="button" data-out aria-label="Zoom out">${icon('M5 12h14')}</button>
      <button type="button" data-in aria-label="Zoom in">${icon('M5 12h14M12 5v14')}</button>
    </div>
    <div class="inspect-faces">
      <button type="button" data-face="top">Top controls</button>
      <button type="button" data-face="side">Side ports</button>
      <button type="button" data-underside>SD card</button>
    </div>
    <div class="inspect-tools" data-group="top">
      <button type="button" data-shutter>Shutter</button>
      <a href="${YOUTUBE}" target="_blank" rel="noopener noreferrer">YouTube</a>
      <button type="button" data-copy>Copy email</button>
      <button type="button" data-power>Power off</button>
    </div>
    <div class="inspect-tools" data-group="side" hidden>
      <button type="button" data-flip>Flip screen</button>
      <button type="button" data-door="mic">Mic port</button>
      <button type="button" data-door="main">Ports</button>
      <div class="inspect-links">${PORTS.map(p=>`<a href="${p.href}" data-link="${p.door}" ${p.external?'target="_blank" rel="noopener noreferrer"':''}>${p.label}</a>`).join('')}</div>
    </div>
    <p role="status"></p>`;
  stage.prepend(header);
  stage.append(panel);
  const find = name => panel.querySelector('[data-'+name+']');
  const exit = header.querySelector('[data-exit]');
  const reset = header.querySelector('[data-reset]');
  const status = panel.querySelector('[role="status"]');
  const screen = camera.querySelector('.screen-bezel');
  const links = panel.querySelectorAll('[data-link]');
  const doors = panel.querySelectorAll('[data-door]');
  const turn = find('turn'), tilt = find('tilt'), power = find('power'), flip = find('flip');
  let model, opened = false, available = false, failed = false;
  let face = 'top', watcher, savedScroll = 0, copyTimer;

  function sync() {
    const extras = model?.extras;
    const off = available && camera.classList.contains('camera-off');
    stage.classList.toggle('inspect-live', opened && available);
    stage.classList.toggle('inspect-failed', opened && failed);
    reset.hidden = !available;
    panel.querySelector('.inspect-orbit').hidden = !available;
    panel.querySelectorAll('[data-face]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.face===face)));
    panel.querySelectorAll('[data-group]').forEach(el=>el.hidden = el.dataset.group!==face);
    tilt.setAttribute('aria-pressed',model?.tiltButton.getAttribute('aria-pressed') || 'false');
    power.hidden = flip.hidden = !available;
    power.textContent = off ? 'Power on' : 'Power off';
    find('shutter').disabled = find('copy').disabled = off;
    panel.querySelector('[data-group=top] a').hidden = off;
    flip.textContent = camera.classList.contains('screen-flipped') ? 'Fold screen' : 'Flip screen';
    for (const button of doors) {
      const key = button.dataset.door;
      const target = key==='mic' ? extras?.doorMic : extras?.doorMain;
      const open = !available || target?.getAttribute('aria-expanded')==='true';
      button.hidden = !available;
      button.setAttribute('aria-expanded',String(open));
      button.textContent = (open?'Close ':'Open ')+(key==='mic'?'mic port':'ports');
      for (const link of links) if (link.dataset.link===key) link.hidden = !open;
    }
    status.textContent = failed ? '3D is unavailable on this device' : !available ? 'Loading camera…' : '';
  }

  function fit() {
    const width = screen.clientWidth;
    if (width) camera.style.setProperty('--inspect-scale',width/360);
  }
  function ready() {
    available = !!model?.extras;
    failed = !available;
    if (!opened) return;
    if (available) model.showFace(face);
    sync();
    model.resize();
  }
  function unavailable() {
    failed = true;
    available = false;
    if (opened) sync();
  }
  function connect(api) {
    model = api;
    if (api.extras) {
      api.extras.holdZoom(find('out'),-1,'lever');
      api.extras.holdZoom(find('in'),1,'lever');
    }
    ready();
  }
  function close() {
    if (!opened) return;
    opened = false;
    watcher?.destroy();
    clearTimeout(copyTimer);
    model?.readingPose();
    screen.removeAttribute('aria-hidden');
    screen.querySelector('.lcd').inert = false;
    stage.classList.remove('inspecting','inspect-live','inspect-failed');
    document.documentElement.classList.remove('camera-inspection');
    camera.style.removeProperty('--inspect-scale');
    model?.resize();
    window.scrollTo({top:savedScroll,behavior:'instant'});
    if (!desktop.matches) launch.focus({preventScroll:true});
  }
  function open() {
    if (desktop.matches || opened) return;
    document.dispatchEvent(new Event('camera-inspect'));
    savedScroll = scrollY;
    opened = true;
    face = 'top';
    document.documentElement.classList.add('camera-inspection');
    stage.classList.add('inspecting');
    // Keep touch dragging on the body, but leave the small projected LCD out of the tab order.
    screen.setAttribute('aria-hidden','true');
    screen.querySelector('.lcd').inert = true;
    sync();
    exit.focus({preventScroll:true});
    if (window.CloseWatcher) {
      watcher = new CloseWatcher();
      watcher.addEventListener('close',close);
    }
    if (available) ready();
    else load();
  }
  launch.addEventListener('click',open);
  exit.addEventListener('click',close);
  desktop.addEventListener('change',close);
  window.addEventListener('popstate',close);
  document.addEventListener('keydown',event=>{
    if (!opened || event.key!=='Escape') return;
    event.preventDefault();
    close();
  },true);
  reset.addEventListener('click',()=>{model.homeButton.click(); sync();});
  turn.addEventListener('click',()=>{model.turnButton.click(); sync();});
  tilt.addEventListener('click',()=>{model.tiltButton.click(); sync();});
  for (const b of panel.querySelectorAll('[data-face]')) b.addEventListener('click',()=>{
    face = b.dataset.face;
    if (available) model.showFace(face);
    sync();
  });
  power.addEventListener('click',()=>{model.extras.power.click(); sync();});
  flip.addEventListener('click',()=>{model.extras.flipRear.click(); sync();});
  for (const button of doors) button.addEventListener('click',()=>{
    model.showFace('side');
    (button.dataset.door==='mic' ? model.extras.doorMic : model.extras.doorMain).click();
    sync();
  });
  find('copy').addEventListener('click',async()=>{
    clearTimeout(copyTimer);
    try {
      await navigator.clipboard.writeText(EMAIL);
      status.textContent = 'Email copied';
      copyTimer = setTimeout(sync,2000);
    } catch { status.textContent = EMAIL; }
  });
  panel.querySelector('[data-group=top] a').addEventListener('click',()=>model?.extras?.record());
  find('shutter').addEventListener('click',()=>{
    close();
    if (available) model.extras.shutter.click();
    else document.dispatchEvent(new Event('camera-shutter'));
  });
  find('underside').addEventListener('click',()=>{
    close();
    document.dispatchEvent(new Event('camera-underside'));
  });
  return {get open(){return opened;},connect,ready,unavailable,fit};
}
