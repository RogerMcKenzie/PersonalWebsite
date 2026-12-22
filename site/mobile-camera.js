// Explore shares the desktop renderer while the portfolio stays in the portrait shell.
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
  header.innerHTML = `<button type="button" data-exit>${icon('M20 12H4m7 7-7-7 7-7')}Back to screen</button>`;
  const status = document.createElement('p');
  status.className = 'inspect-hint';
  status.setAttribute('role','status');
  stage.prepend(header);
  stage.append(status);
  const exit = header.querySelector('[data-exit]');
  const screen = camera.querySelector('.screen-bezel');
  const fingers = new Map();
  let model, opened = false, available = false, failed = false;
  let watcher, savedScroll = 0, tap, feedbackTimer;

  function sync() {
    stage.classList.toggle('inspect-live', opened && available);
    stage.classList.toggle('inspect-failed', opened && failed);
    status.textContent = failed ? '3D is unavailable on this device' :
      available ? 'Tap controls, drag to rotate or pinch to zoom' : 'Loading camera…';
  }

  function fit() {
    const width = screen.clientWidth;
    if (width) camera.style.setProperty('--inspect-scale',width/360);
  }
  function ready() {
    available = !!model;
    failed = !available;
    if (!opened) return;
    if (available) model.resetView();
    sync();
    model.resize();
  }
  function unavailable() {
    tap = null;
    clearTimeout(feedbackTimer);
    fingers.clear();
    failed = true;
    available = false;
    if (opened) sync();
  }
  function connect(api) {
    model = api;
    const live = camera.querySelector('.camera-extras-status');
    if (live) new MutationObserver(() => {
      if (opened && live.textContent) feedback(live.textContent.startsWith('Email address copied') ? 'Email copied' : live.textContent);
    }).observe(live, {childList:true});
    ready();
  }
  function close() {
    if (!opened) return;
    opened = false;
    watcher?.destroy();
    tap = null;
    clearTimeout(feedbackTimer);
    fingers.clear();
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
  function feedback(text) {
    clearTimeout(feedbackTimer);
    status.textContent = text;
    feedbackTimer = setTimeout(sync, 1800);
  }
  function activate(button) {
    if (!button) return;
    if (button.matches('.sd-see-underside')) {
      close();
      document.dispatchEvent(new Event('camera-underside'));
      return;
    }
    if (button.closest('.controls') || button.matches('.cx-shutter')) close();
    button.click();
    if (opened && button.matches('.cx-zoom, a')) feedback(button.getAttribute('aria-label'));
  }

  // Capture across the whole viewer, including the space around the model.
  stage.addEventListener('pointerdown', e => {
    if (!opened || !available || e.button !== 0 || header.contains(e.target) || fingers.size >= 2) return;
    e.preventDefault();
    tap = fingers.size ? null : e;
    stage.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId, e);
  });
  stage.addEventListener('pointermove', e => {
    const previous = fingers.get(e.pointerId);
    if (!previous) return;
    if (tap && Math.hypot(e.clientX-tap.clientX, e.clientY-tap.clientY) < 8) return;
    tap = null;
    fingers.set(e.pointerId, e);
    if (fingers.size === 1) {
      const scale = Math.PI / (camera.clientWidth || 1);
      model.rotate((e.clientX - previous.clientX) * scale * 1.6, (e.clientY - previous.clientY) * scale);
    } else {
      const [a,b] = fingers.values();
      const other = a === e ? b : a;
      const distance = p => Math.max(12, Math.hypot(p.clientX - other.clientX, p.clientY - other.clientY));
      model.zoom(distance(e) / distance(previous));
    }
  });
  for (const type of ['pointerup','pointercancel','lostpointercapture']) {
    stage.addEventListener(type, e => {
      if (!fingers.delete(e.pointerId)) return;
      const start = tap;
      tap = null;
      if (type === 'pointerup' && start && Math.hypot(e.clientX-start.clientX, e.clientY-start.clientY) < 8) {
        activate(model.controlAt(start.clientX, start.clientY));
      }
    });
  }
  stage.addEventListener('wheel', e => {
    if (!opened || !available) return;
    e.preventDefault();
    const scale = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1;
    model.zoom(Math.exp(-e.deltaY * scale * (e.ctrlKey ? .01 : .002)));
  }, { passive:false });
  document.addEventListener('keydown', e => {
    if (!opened || !available || e.metaKey || e.altKey || e.ctrlKey) return;
    const step = Math.PI / 12;
    switch (e.key) {
      case 'ArrowLeft': model.rotate(-step,0); break;
      case 'ArrowRight': model.rotate(step,0); break;
      case 'ArrowUp': model.rotate(0,-step); break;
      case 'ArrowDown': model.rotate(0,step); break;
      case '+': case '=': model.zoom(1.2); break;
      case '-': model.zoom(1 / 1.2); break;
      case '0': model.resetView(); break;
      default: return;
    }
    e.preventDefault();
  },true);
  return {get open(){return opened;},connect,ready,unavailable,fit};
}
