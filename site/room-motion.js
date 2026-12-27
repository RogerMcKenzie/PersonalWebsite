// Project the rear camera (-Z) through the device's intrinsic Z-X-Y rotations.
// Rolling the screen between portrait and landscape leaves this direction unchanged.
const rad = Math.PI / 180;
export function direction({ alpha, beta, gamma }) {
  if (!Number.isFinite(alpha) || !Number.isFinite(beta) || !Number.isFinite(gamma)) return;
  const forward = Math.sin(beta * rad) * Math.cos(gamma * rad);
  const left = Math.sin(gamma * rad);
  const horizontal = Math.hypot(forward, left);
  if (horizontal < .08) return; // heading is undefined when pointed straight up or down
  return {
    yaw: alpha * rad + Math.atan2(left, forward),
    pitch: Math.atan2(-Math.cos(beta * rad) * Math.cos(gamma * rad), horizontal),
  };
}

// Call during the room selection gesture, before waiting for the viewer or model.
export function requestMotion() {
  const sensor = window.DeviceOrientationEvent;
  if (!window.isSecureContext || !sensor || !navigator.maxTouchPoints) return;
  try {
    return sensor.requestPermission ? sensor.requestPermission().catch(() => 'unavailable') : Promise.resolve('granted');
  } catch {
    return Promise.resolve('unavailable');
  }
}

export function bindMotion(controls, turn, signal, permission) {
  if (!permission) return;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'room-motion';
  button.textContent = 'Gyro';
  button.setAttribute('aria-label', 'Gyro look');
  button.setAttribute('aria-pressed', 'false');
  const note = document.createElement('span');
  note.className = 'room-motion-note';
  note.setAttribute('role', 'status');
  controls.append(button, note);

  let session, last, timeout, dismiss;
  function stop(message = '') {
    session?.abort();
    session = last = undefined;
    clearTimeout(timeout);
    clearTimeout(dismiss);
    button.setAttribute('aria-pressed', 'false');
    button.textContent = 'Gyro';
    note.textContent = message;
    if (message) dismiss = setTimeout(() => { note.textContent = ''; }, 3500);
  }
  function sample(event) {
    // A stationary phone may send just one reading during the entrance.
    if (timeout && [event.alpha, event.beta, event.gamma].every(Number.isFinite)) {
      clearTimeout(timeout);
      timeout = undefined;
      button.setAttribute('aria-pressed', 'true');
      button.textContent = 'Gyro on';
    }
    if (document.hidden || !controls.closest('.room.is-open')) { last = undefined; return; }
    const next = direction(event);
    if (!next) { last = undefined; return; }
    // Relative motion keeps the starting view and any manual adjustments intact.
    if (last) {
      const yaw = next.yaw - last.yaw;
      turn(Math.atan2(Math.sin(yaw), Math.cos(yaw)), next.pitch - last.pitch);
    }
    last = next;
  }
  async function start(access) {
    stop();
    session = new AbortController();
    const pending = session.signal;
    button.textContent = 'Gyro…';
    const result = await access;
    if (pending.aborted) return;
    if (result === 'denied') { stop('Motion access denied. Drag to look around.'); return; }
    const unavailable = () => stop('Motion unavailable. Drag to look around.');
    if (result !== 'granted') { unavailable(); return; }
    window.addEventListener('deviceorientation', sample, { signal: pending });
    timeout = setTimeout(unavailable, 4000);
  }
  button.addEventListener('click', () => {
    if (session) stop();
    else start(requestMotion());
  }, { signal });
  start(permission);
  document.addEventListener('visibilitychange', () => { last = undefined; }, { signal });
  signal.addEventListener('abort', () => { stop(); button.remove(); note.remove(); }, { once: true });
}
