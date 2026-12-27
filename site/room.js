// Roger's rooms, seen from the middle. Downloaded only when a visitor picks an SD card that has one
// (sd-card-swap.js). Their light is baked into the models (scripts/build-room.py, build-current-room.py).
import { bindMotion } from './room-motion.js?v=1';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Where the visitor stands and which way they first face. Metres; the window wall is at -Z.
// The build scripts leave out what cannot be seen from here: change STAND there too.
export const ROOMS = {
  childhood: {
    url: 'assets/room/bedroom.glb?v=bedroom-9', sky: 0xffebcb, stand: [1.7, 1.5, -1.6], turn: .42,
    alt: 'My childhood bedroom in 3D: a desk between two windows, a bookshelf, a twin bed, a dresser and a TV.',
  },
  college: {
    url: 'assets/room/current.glb?v=current-13', sky: 0xffebcb, stand: [1.45, 1.5, -1.75], turn: .3,
    mirror: .035,       // x of the closet doors, halfway between the two sliding panels
    alt: 'My current room in 3D: a desk under the window, a bed, mirrored closet doors, a dresser, backpacks and posters.',
  },
};
const FOV = [36, 74];             // widens as the camera is lowered
const TILT = [-1, .7];

const clamp = THREE.MathUtils.clamp;
const ease = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2;

// The room is drawn behind the camera. `fly(1)` lowers the camera out of the way and `fly(0)` brings
// it back; both start from wherever it is, so either can interrupt the other.
export function createRoomView({ camera, motion, controls, reducedMotion, onLost }) {
  const loader = new GLTFLoader();
  const scenes = {};
  const events = new AbortController();
  const { signal } = events;
  const behind = document.querySelectorAll('main, .skip');
  const look = new THREE.Euler(0, 0, 0, 'YXZ');
  const view = new THREE.PerspectiveCamera(FOV[1], 1, .05, 12);
  let renderer, canvas, element, current;
  const phone = matchMedia('(max-width:1000px)');
  let lowered = 0, flight = 0, pendingDraw = 0;

  function dispose(scene) {
    scene.traverse(node => { node.geometry?.dispose(); node.material?.map?.dispose(); node.material?.dispose(); });
  }
  async function load(name) {
    if (scenes[name]) return;
    // Fail through the room picker's retry path if WebGL is unavailable.
    if (!renderer) {
      renderer = new THREE.WebGLRenderer({ antialias: true, stencil: true });
      renderer.autoClear = false;
    }
    const { scene } = await loader.loadAsync(ROOMS[name].url);
    if (signal.aborted) { dispose(scene); return; }
    const mirror = scene.getObjectByName('Mirror');
    if (mirror) {       // drawn last, so it marks only the glass that nothing stands in front of
      mirror.renderOrder = 1;
      mirror.material = new THREE.MeshBasicMaterial({ color: ROOMS[name].sky, side: THREE.DoubleSide,
        stencilWrite: true, stencilRef: 1, stencilZPass: THREE.ReplaceStencilOp });
    }
    scenes[name] = scene;
  }

  function draw() {
    const { stand, mirror, sky } = ROOMS[current];
    const scene = scenes[current];
    view.position.fromArray(stand);
    view.setRotationFromEuler(look);
    renderer.setClearColor(sky);
    renderer.clear();
    renderer.render(scene, view);
    if (mirror !== undefined) drawReflection(scene, mirror);
  }
  // The room again, flipped through the glass and kept to the pixels the mirror marked.
  function drawReflection(scene, plane) {
    const glass = scene.getObjectByName('Mirror');
    const materials = new Set();
    scene.traverse(node => { if (node.isMesh && node !== glass) materials.add(node.material); });
    const show = on => {
      glass.visible = !on;
      scene.scale.x = on ? -1 : 1;
      scene.position.x = on ? 2 * plane : 0;
      renderer.clippingPlanes = on ? [new THREE.Plane(new THREE.Vector3(-1, 0, 0), plane)] : [];
      for (const material of materials) Object.assign(material, { stencilWrite: on, stencilRef: 1, stencilFunc: THREE.EqualStencilFunc });
    };
    show(true);
    renderer.clearDepth();
    renderer.render(scene, view);
    show(false);
  }
  function place() {
    canvas.style.opacity = THREE.MathUtils.smoothstep(lowered, .05, .6);
    const fade = phone.matches || reducedMotion.matches;
    if (fade) {
      camera.style.transform = '';
      camera.style.opacity = 1 - lowered;
    } else {
      camera.style.transform = lowered ? `translateY(${lowered * 125}vh) scale(${1 - .1 * lowered})` : '';
      camera.style.opacity = lowered === 1 ? 0 : '';
    }
    view.fov = fade ? FOV[1] : THREE.MathUtils.lerp(...FOV, lowered);
    view.updateProjectionMatrix();
    draw();
  }
  function fly(target) {
    const from = lowered, start = performance.now(), id = ++flight;
    const duration = phone.matches || reducedMotion.matches ? 200 : target ? 1050 : 850;
    element.classList.remove('is-open');
    for (const part of behind) part.inert = !!target;
    return new Promise(resolve => {
      requestAnimationFrame(function step(now) {
        if (id !== flight) { resolve(false); return; }
        const progress = clamp((now - start) / duration, 0, 1);
        lowered = from + (target - from) * ease(progress);
        place();
        if (progress < 1) { requestAnimationFrame(step); return; }
        element.classList.toggle('is-open', !!target);
        resolve(true);
      });
    });
  }
  function resize() {
    // Keep the live mirror's second render pass within a phone-sized pixel budget.
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2, Math.sqrt((phone.matches ? 2e6 : 6e6) / (innerWidth * innerHeight))));
    renderer.setSize(innerWidth, innerHeight);
    view.aspect = innerWidth / innerHeight;
    place();
  }

  function build() {
    canvas = renderer.domElement;
    canvas.tabIndex = 0;
    canvas.setAttribute('role', 'img');
    element = document.createElement('section');
    element.className = 'room';
    element.setAttribute('aria-label', 'My rooms');
    element.append(canvas, controls);
    document.body.append(element);
    document.body.classList.add('in-room');
    canvas.addEventListener('webglcontextlost', onLost, { signal });
    window.addEventListener('resize', resize, { signal });
    bindMotion(controls, turn, signal, motion);
    canvas.addEventListener('wheel', e => {
      if (e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1;
      const speed = unit * THREE.MathUtils.degToRad(view.fov) / innerHeight;
      if (e.shiftKey && !e.deltaX) turn(-e.deltaY * speed, 0);
      else turn(-e.deltaX * speed, -e.deltaY * speed);
    }, { passive: false, signal });
    let drag;
    canvas.addEventListener('pointerdown', e => {
      if (e.button !== 0 || !e.isPrimary) return;
      canvas.setPointerCapture(e.pointerId);
      drag = e;
    }, { signal });
    canvas.addEventListener('lostpointercapture', () => { drag = undefined; }, { signal });
    canvas.addEventListener('pointermove', e => {
      if (drag?.pointerId !== e.pointerId || !canvas.hasPointerCapture(e.pointerId)) return;
      const speed = 1.6 * THREE.MathUtils.degToRad(view.fov) / innerHeight;
      turn((e.clientX - drag.clientX) * speed, (e.clientY - drag.clientY) * speed);
      drag = e;
    }, { signal });
    document.addEventListener('keydown', e => {
      const step = { ArrowLeft: [.12, 0], ArrowRight: [-.12, 0], ArrowUp: [0, .08], ArrowDown: [0, -.08] }[e.key];
      if (!step || !element.classList.contains('is-open') || e.altKey || e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      turn(...step);
    }, { signal });
  }
  function turn(yaw, pitch) {
    if (!element.classList.contains('is-open') || (!yaw && !pitch)) return;
    look.y += yaw;
    look.x = clamp(look.x + pitch, ...TILT);
    if (!pendingDraw) pendingDraw = requestAnimationFrame(() => {
      pendingDraw = 0;
      draw();
    });
  }
  function show(name) {
    current = name;
    look.set(-.14, ROOMS[name].turn, 0);
    if (!element) build();
    canvas.setAttribute('aria-label', `${ROOMS[name].alt} Drag, scroll or use the arrow keys to look around.`);
    resize();
  }
  function close() {
    flight++;
    cancelAnimationFrame(pendingDraw);
    events.abort();
    camera.style.transform = camera.style.opacity = '';
    for (const part of behind) part.inert = false;
    Object.values(scenes).forEach(dispose);
    if (!renderer) return;
    document.body.classList.remove('in-room');
    element?.remove();
    renderer.dispose();
    renderer.forceContextLoss();
  }
  return { load, show, fly, close, get lowered() { return lowered; } };
}
