// Roger's childhood bedroom, downloaded only when a visitor asks for it (camera3d.js).
// Its light is baked into the model (scripts/build-room.py), so nothing here lights it.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const MODEL_URL = 'assets/room/bedroom.glb?v=bedroom-1';
// The visitor circles this point, held inside the walls. Metres; the window wall is at -Z.
// build-room.py drops surfaces these positions cannot see: change visitor_eyes() there too.
const CENTRE = new THREE.Vector3(1.8, 1.27, -1.76);
const RADIUS = 1.75;
const INSIDE = new THREE.Box3(new THREE.Vector3(.35, 0, -3.25), new THREE.Vector3(3.1, 2.4, -.12));
const PITCH = [.1, .49];

export async function openRoom(desktop) {
  const { scene } = await new GLTFLoader().loadAsync(MODEL_URL);
  if (!desktop.matches) return;
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setClearColor(0xffebcb);      // warm sky behind the blinds
  const canvas = renderer.domElement;
  const view = new THREE.PerspectiveCamera(58, 1, .05, 10);
  const orbit = new THREE.Spherical(RADIUS, Math.PI / 2 - .25, .53);   // shows the TV, desk and bed

  const dialog = document.createElement('dialog');
  dialog.className = 'room';
  dialog.setAttribute('aria-label', 'My childhood bedroom');
  dialog.innerHTML = '<button type="button" class="room-close">Back to the camera</button>';
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', 'A 3D bedroom with a desk between two windows, a bookshelf, a twin bed, a dresser and a TV. Drag or use the arrow keys to look around.');
  dialog.prepend(canvas);
  document.body.append(dialog);

  function draw() {
    view.position.setFromSpherical(orbit).add(CENTRE).clamp(INSIDE.min, INSIDE.max);
    view.lookAt(CENTRE);
    renderer.render(scene, view);
  }
  function look(turn, tilt) {
    orbit.theta += turn;
    orbit.phi = THREE.MathUtils.clamp(orbit.phi + tilt, Math.PI / 2 - PITCH[1], Math.PI / 2 - PITCH[0]);
    draw();
  }
  function resize() {
    // Same drawing-buffer cap as the camera (camera3d.js).
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2, Math.sqrt(6e6 / (innerWidth * innerHeight))));
    renderer.setSize(innerWidth, innerHeight);
    view.aspect = innerWidth / innerHeight;
    view.updateProjectionMatrix();
    draw();
  }

  const events = new AbortController();
  const { signal } = events;
  let closing = false;
  async function close() {
    if (closing) return;
    closing = true;
    await dialog.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, easing: 'ease-out', fill: 'forwards' }).finished;
    dialog.close();
  }
  dialog.querySelector('button').addEventListener('click', close);
  dialog.addEventListener('cancel', e => { e.preventDefault(); close(); });
  dialog.addEventListener('close', () => {
    events.abort();
    dialog.remove();
    scene.traverse(node => { node.geometry?.dispose(); node.material?.map?.dispose(); node.material?.dispose(); });
    renderer.dispose();
    renderer.forceContextLoss();
  });
  desktop.addEventListener('change', () => dialog.close(), { signal });
  canvas.addEventListener('webglcontextlost', () => dialog.close(), { signal });
  window.addEventListener('resize', resize, { signal });

  canvas.addEventListener('pointerdown', e => { if (e.button === 0) canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', e => {
    if (canvas.hasPointerCapture(e.pointerId)) look(e.movementX / innerWidth * Math.PI, e.movementY / innerHeight);
  });
  dialog.addEventListener('keydown', e => {
    e.stopPropagation();      // the page's own arrow keys change section
    const step = { ArrowLeft: [.12, 0], ArrowRight: [-.12, 0], ArrowUp: [0, .06], ArrowDown: [0, -.06] }[e.key];
    if (!step) return;
    e.preventDefault();
    look(...step);
  });

  resize();
  dialog.showModal();
  dialog.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: 'ease-out' });
}
