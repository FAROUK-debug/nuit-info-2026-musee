import * as THREE from 'three';

// The 360° visit: each stop of a room is one Blender panorama (equirectangular) on the inside of a sphere.
// Drag to look around; the visitor moves between stops with buttons (never free walking: phones first).
// Hotspots (artworks, the door) are real DOM buttons placed over the picture each frame, so they work
// with a keyboard, a screen reader and a finger the same way.
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

export function createPano(canvas, layer) {
  if (!window.WebGL2RenderingContext && !window.WebGLRenderingContext) throw new Error('WebGL indisponible');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(75, 1, 0.1, 100);
  const loader = new THREE.TextureLoader();
  const cache = new Map(); // url → Promise<Texture>

  // Two spheres: the one shown and the one fading in. rotation.y = π/2 puts the panorama's centre
  // (Blender camera looking down -Y) on three.js +Z, where the hotspot positions point.
  const geo = new THREE.SphereGeometry(50, 64, 32);
  geo.scale(-1, 1, 1);
  const make = () => {
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ transparent: true, opacity: 1, depthWrite: false }));
    m.rotation.y = Math.PI / 2;
    scene.add(m);
    return m;
  };
  const front = make(), back = make();
  back.renderOrder = 1;
  back.visible = false; // only shown while a new stop fades in (it starts white, without a picture)

  let lon = 0, lat = 0, fov = 75;  // lon 0 = facing into the room (+Z)
  let spots = [];                  // { el, dir: Vector3 }
  let anim = null, queued = false;

  function load(url) {
    if (!cache.has(url)) cache.set(url, new Promise((ok, ko) => loader.load(url, (t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; // 2560 px panoramas: mipmaps cost memory on phones
      ok(t);
    }, undefined, ko)));
    return cache.get(url);
  }

  function frame() {
    queued = false;
    const now = performance.now();
    if (anim) {
      const t = Math.min(1, (now - anim.start) / anim.ms);
      anim.step(t);
      if (t === 1) { const done = anim.done; anim = null; done?.(); } else request();
    }
    lat = Math.max(-80, Math.min(80, lat));
    camera.fov = fov; camera.updateProjectionMatrix();
    const phi = THREE.MathUtils.degToRad(90 - lat), theta = THREE.MathUtils.degToRad(lon);
    camera.lookAt(Math.sin(phi) * Math.sin(theta), Math.cos(phi), Math.sin(phi) * Math.cos(theta));
    renderer.render(scene, camera);
    place();
  }
  const request = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };

  // Hotspots follow the picture; hidden (and out of the tab order) when behind the visitor
  const v = new THREE.Vector3();
  function place() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    for (const s of spots) {
      v.copy(s.dir).project(camera);
      const behind = v.z > 1 || Math.abs(v.x) > 0.92 || Math.abs(v.y) > 0.9; // off screen: hidden, out of the tab order
      s.el.hidden = behind;
      if (!behind) s.el.style.transform = `translate(${((v.x + 1) / 2) * w}px, ${((1 - v.y) / 2) * h}px) translate(-50%, -50%)`;
    }
  }

  new ResizeObserver(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    fov = w < h ? 82 : 72; // portrait phone: a bit wider so the room still reads
    request();
  }).observe(canvas);

  // ---- look around: drag (mouse, finger), arrows when the canvas has focus ----
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, lon, lat, moved: 0 }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const k = fov / canvas.clientHeight;
    lon = drag.lon - (e.clientX - drag.x) * k;
    lat = drag.lat + (e.clientY - drag.y) * k;
    drag.moved = Math.hypot(e.clientX - drag.x, e.clientY - drag.y);
    request();
  });
  canvas.addEventListener('pointerup', () => { drag = null; });
  canvas.addEventListener('pointercancel', () => { drag = null; });

  function turn(deg) { animateLook(lon + deg, lat); }
  function animateLook(toLon, toLat, ms = 450) {
    if (reduceMotion.matches) { lon = toLon; lat = toLat; return request(); }
    const a = { lon, lat };
    anim = { start: performance.now(), ms, step: (t) => {
      const k = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
      lon = a.lon + (toLon - a.lon) * k; lat = a.lat + (toLat - a.lat) * k;
    } };
    request();
  }
  // Face a direction (hotspot) — used when an artwork is chosen from the list or by Tab
  function face(dir) {
    const toLon = THREE.MathUtils.radToDeg(Math.atan2(dir.x, dir.z));
    const toLat = THREE.MathUtils.radToDeg(Math.asin(dir.y / dir.length()));
    let d = ((toLon - lon) % 360 + 540) % 360 - 180; // shortest way round
    animateLook(lon + d, toLat * 0.6);
  }

  // ---- show a stop: the new panorama fades in while the view moves forward a little ----
  async function show(url, hotspots, { from = null, keepLook = true } = {}) {
    const tex = await load(url);
    const setSpots = () => {
      layer.replaceChildren(...hotspots.map((h) => h.el));
      spots = hotspots;
      request();
    };
    if (!front.material.map || reduceMotion.matches) {
      front.material.map = tex; front.material.needsUpdate = true;
      if (!keepLook) { lon = 0; lat = 0; }
      return setSpots();
    }
    back.material.map = tex; back.material.opacity = 0; back.material.needsUpdate = true; back.visible = true;
    layer.replaceChildren();
    const f0 = fov;
    await new Promise((done) => {
      anim = { start: performance.now(), ms: 650, done, step: (t) => {
        back.material.opacity = t;
        fov = f0 - Math.sin(t * Math.PI) * 14; // a step forward, then back to normal
      } };
      request();
    });
    fov = f0;
    front.material.map = tex; front.material.needsUpdate = true;
    back.material.opacity = 0; back.visible = false;
    setSpots();
  }

  return { show, preload: load, turn, face, request, setLayer: (l) => { layer = l; spots = []; }, get lon() { return lon; } };
}
