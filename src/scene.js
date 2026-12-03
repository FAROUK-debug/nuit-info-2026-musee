import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshSurfaceSampler } from 'three/addons/math/MeshSurfaceSampler.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Realistic gallery (blender/build_gallery.py, light baked on the GPU). Keep in sync with that script:
// 22 m long on X, walls at z = ±4, 4.5 m high, five picture bays per long wall, doorway in the far wall (x = 11).
const BAYS = [-7.2, -3.6, 0, 3.6, 7.2];
const HALF_W = 4, PIC_Y = 1.65;
const DISPLAY = "'Fraunces Variable', Georgia, serif", BODY = "'Atkinson Hyperlegible', system-ui, sans-serif";

const ROOM_COLORS = {
  hall: 0xf2b544, '2006-2015': 0x6fc3df, '2016-2025': 0xb48cf2,
  '2026-2035': 0x7fd99a, '2036-2046': 0xf28c6f, temporaire: 0xf2e46f,
};
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

// The canvas is decoration (aria-hidden): every action here also exists as a DOM button in main.js.
export function createMuseum3D(canvas, onPick) {
  if (!window.WebGL2RenderingContext) throw new Error('WebGL2 indisponible');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x12161c);
  const fog = new THREE.Fog(0x12161c, 10, 26);
  let envMap = null; // built on first solid room only: the light look never pays for it
  scene.add(new THREE.HemisphereLight(0xfff4e0, 0x202630, 0.6));

  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);
  camera.position.set(0, 1.6, 0);
  const lookAt = new THREE.Vector3(0, 1.4, -5);
  camera.lookAt(lookAt);

  let room = null; // THREE.Group of the current room
  let views = [];  // camera position + target per stop
  let picks = [];  // meshes that can be clicked
  const R = 7;     // rotunda radius

  // ---- render on demand (saves battery, nothing moves unless asked) ----
  let queued = false, tween = null;
  let anims = []; // per-frame callbacks (t from 0 to 1), used by restore()
  function render() {
    queued = false;
    const now = performance.now();
    anims = anims.filter((a) => {
      const t = Math.min(1, (now - a.start) / a.ms);
      a.step(t);
      return t < 1;
    });
    if (anims.length) requestRender();
    if (tween) {
      const t = Math.min(1, (performance.now() - tween.start) / 700);
      const k = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2; // ease-in-out
      camera.position.lerpVectors(tween.fromPos, tween.toPos, k);
      lookAt.lerpVectors(tween.fromLook, tween.toLook, k);
      if (t === 1) tween = null; else requestRender();
    }
    camera.lookAt(lookAt);
    renderer.render(scene, camera);
  }
  function requestRender() { if (!queued) { queued = true; requestAnimationFrame(render); } }

  function fit() {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // On a wide screen the room list covers the left: centre the view in the free space on its right
    const hud = document.querySelector('.hud')?.getBoundingClientRect().right ?? 0;
    if (hud && w > hud * 1.6) camera.setViewOffset(w, h, -hud / 2, 0, w, h);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
    requestRender();
  }
  new ResizeObserver(fit).observe(canvas);

  function dispose(obj) {
    obj.traverse((o) => {
      o.geometry?.dispose();
      [].concat(o.material || []).forEach((m) => { m.map?.dispose(); m.dispose(); });
    });
  }

  function showRoom(roomId, stops, look = '3d') {
    if (room) { if (gallery) room.remove(gallery); scene.remove(room); dispose(room); }
    const points = look === 'points';
    const real = !points && !galleryFailed;
    if (!points && !envMap) {
      // Env map so metal materials reflect something instead of rendering black
      const pmrem = new THREE.PMREMGenerator(renderer);
      envMap = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
      pmrem.dispose();
    }
    scene.environment = points ? null : envMap;
    scene.environmentIntensity = 0.6;
    renderer.setPixelRatio(points ? 1 : Math.min(devicePixelRatio, 2));
    scene.fog = real ? null : fog;
    room = new THREE.Group();
    views = []; picks = []; memories = []; anims = []; walkable = [];
    const accent = ROOM_COLORS[roomId] ?? 0xf2b544;
    if (real) buildGallery(roomId, stops, look, accent);
    else buildRotunda(stops, accent, points);
    scene.add(room);
    fit(); // the room list was just redrawn: its width sets the view offset
  }

  // ---- Realistic look: the baked gallery, framed pictures, wall labels ----
  let gallery = null, galleryLoad = null, galleryFailed = false, walkable = [];
  function loadGallery() {
    galleryLoad ??= new GLTFLoader().loadAsync('assets/3d/galerie.glb').then(({ scene: g }) => {
      g.traverse((o) => {
        if (!o.isMesh) return;
        // The light is already in the texture: show it as is, no lighting to compute
        o.material = new THREE.MeshBasicMaterial({ map: o.material.map });
      });
      // Daylight strips in the ceiling, where the baked area lights are
      for (const z of [-1.5, 1.5]) {
        const strip = new THREE.Mesh(new THREE.PlaneGeometry(21.5, 0.96), new THREE.MeshBasicMaterial({ color: 0xfff8ee, toneMapped: false }));
        strip.rotation.x = Math.PI / 2; strip.position.set(0, 4.78, z);
        g.add(strip);
      }
      gallery = g;
      return g;
    });
    return galleryLoad;
  }

  function buildGallery(roomId, stops, look, accent) {
    const r = room;
    // Room colour: walls lightly painted, like the rooms of a real museum
    loadGallery().then((g) => {
      if (room !== r) return;
      g.getObjectByName('Walls').material.color.set(0xffffff).lerp(new THREE.Color(accent), 0.22);
      walkable = [g.getObjectByName('Floor')];
      r.add(g);
      requestRender();
    }).catch((err) => {
      console.warn('Galerie 3D indisponible, rotonde à la place :', err);
      galleryFailed = true;
      if (room === r) showRoom(roomId, stops, look);
    });
    r.add(new THREE.HemisphereLight(0xfff4e0, 0x3a2a1c, 0.8)); // frames are real 3D: a little light for them
    r.add(roomTitle(accent));
    stops.forEach((s, i) => {
      const bay = slot(i);
      const item = s.kind === 'exhibit' ? framedPicture(s.exhibit) : framedDoor(s, accent);
      item.position.copy(bay.pos);
      item.rotation.y = bay.rotY;
      item.traverse((o) => { if (o.isMesh) { o.userData.i = i; picks.push(o); } });
      r.add(item);
      views.push(bay.view);
    });
    jump({ pos: new THREE.Vector3(-10, 1.65, 0), look: new THREE.Vector3(0, 1.5, 0) }); // from the entrance, the whole room
  }

  // Stops alternate left and right as the visitor walks in; 11th and 12th go beside the far doorway.
  // shortcut: more than 12 stops in one room overlap, add bays in build_gallery.py if a room ever needs it.
  function slot(i) {
    if (i < 10) {
      const x = BAYS[Math.floor(i / 2)], side = i % 2 ? 1 : -1;
      const z = side * (HALF_W - 0.03);
      return { pos: new THREE.Vector3(x, PIC_Y, z), rotY: side > 0 ? Math.PI : 0,
        view: { pos: new THREE.Vector3(x - side * 0.45, 1.6, side * 0.3), look: new THREE.Vector3(x - side * 0.45, 1.5, z) } }; // picture and its label both in view
    }
    const z = i === 10 ? -2.6 : 2.6;
    return { pos: new THREE.Vector3(10.97, PIC_Y, z), rotY: -Math.PI / 2,
      view: { pos: new THREE.Vector3(7.8, 1.6, z), look: new THREE.Vector3(11, 1.55, z) } };
  }

  // Text drawn on a canvas, redrawn once the museum's fonts are ready
  function textTexture(w, h, draw) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
    const paint = () => { draw(c.getContext('2d'), w, h); tex.needsUpdate = true; requestRender(); };
    paint();
    document.fonts?.ready.then(paint);
    return tex;
  }
  function wrap(ctx, text, maxW) {
    const lines = [];
    for (const word of String(text).split(' ')) {
      const last = lines.at(-1);
      if (last && ctx.measureText(`${last} ${word}`).width <= maxW) lines[lines.length - 1] = `${last} ${word}`;
      else lines.push(word);
    }
    return lines;
  }

  const FRAME = new THREE.MeshStandardMaterial({ color: 0x2b1d14, roughness: 0.45, metalness: 0.1 });
  const MAT_BOARD = new THREE.MeshStandardMaterial({ color: 0xf3efe6, roughness: 0.95 });
  function frame(g, w, h) {
    const border = 0.07, depth = 0.05;
    const parts = [
      [w + 2 * border, border, 0, (h + border) / 2], [w + 2 * border, border, 0, -(h + border) / 2],
      [border, h, -(w + border) / 2, 0], [border, h, (w + border) / 2, 0],
    ];
    for (const [bw, bh, x, y] of parts) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, depth), FRAME);
      m.position.set(x, y, depth / 2);
      g.add(m);
    }
    const board = new THREE.Mesh(new THREE.PlaneGeometry(w, h), MAT_BOARD);
    board.position.z = 0.012;
    g.add(board);
  }

  function framedPicture(e) {
    const g = new THREE.Group();
    frame(g, 1.86, 1.44);
    let face;
    if (e.image) {
      const tex = new THREE.TextureLoader().load(e.image, requestRender);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
      face = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false });
    } else {
      face = new THREE.MeshBasicMaterial({ color: 0x9aa4b0 });
    }
    const pic = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.2), face);
    pic.position.z = 0.015;
    g.add(pic);
    g.add(label(e));
    return g;
  }

  // Wall label beside the frame, at reading height, like a real cartel
  function label(e) {
    const tex = textTexture(800, 450, (ctx, w, h) => {
      ctx.fillStyle = '#faf7f0'; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#111';
      ctx.font = `700 64px ${DISPLAY}`;
      const lines = wrap(ctx, e.title, w - 80).slice(0, 3);
      lines.forEach((l, k) => ctx.fillText(l, 40, 92 + k * 74));
      ctx.font = `700 44px ${BODY}`; ctx.fillStyle = '#333';
      ctx.fillText(`${e.year}${e.fiction ? ' · Anticipation' : ''}`, 40, 120 + lines.length * 74);
      if (e.origine === 'visiteur') { ctx.font = `400 34px ${BODY}`; ctx.fillText('Proposé par un visiteur', 40, 170 + lines.length * 74); }
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.315), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
    m.position.set(1.36, -0.3, 0.01);
    return m;
  }

  // Hall: each room or défi is a lit doorway panel in a frame
  function framedDoor(s, accent) {
    const g = new THREE.Group();
    frame(g, 1.86, 1.44);
    const color = s.kind === 'room' ? accent : 0x6fc3df;
    const open = s.kind === 'room' || s.href;
    const tex = textTexture(1024, 768, (ctx, w, h) => {
      const c = new THREE.Color(color).multiplyScalar(open ? 1 : 0.35).getStyle();
      const grad = ctx.createLinearGradient(0, 0, 0, h);
      grad.addColorStop(0, '#11151b'); grad.addColorStop(1, c);
      ctx.fillStyle = grad; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#f5f1e8'; ctx.textAlign = 'center';
      ctx.font = `600 84px ${DISPLAY}`;
      const lines = wrap(ctx, s.label, w - 120).slice(0, 3);
      lines.forEach((l, k) => ctx.fillText(l, w / 2, h / 2 - (lines.length - 1) * 48 + k * 96));
      ctx.font = `400 46px ${BODY}`; ctx.globalAlpha = 0.85;
      ctx.fillText(String(s.sub ?? ''), w / 2, h - 90);
    });
    const pic = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.2), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
    pic.position.z = 0.015;
    g.add(pic);
    return g;
  }

  // Room name above the far doorway
  function roomTitle(accent) {
    const title = document.querySelector('#room-title')?.textContent || ''; // main.js draws the HUD before the room
    const tex = textTexture(2048, 320, (ctx, w, h) => {
      ctx.clearRect(0, 0, w, h);
      ctx.textAlign = 'center';
      ctx.fillStyle = '#1d232c';
      ctx.font = `600 170px ${DISPLAY}`;
      ctx.fillText(title, w / 2, 190, w - 80);
      ctx.fillStyle = new THREE.Color(accent).getStyle(); // a line of the room colour under the name
      ctx.fillRect(w / 2 - 220, 250, 440, 14);
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 0.81), new THREE.MeshBasicMaterial({ map: tex, transparent: true }));
    m.position.set(10.97, 3.85, 0);
    m.rotation.y = -Math.PI / 2;
    return m;
  }

  // ---- Light look (and fallback): the rotunda ----
  function buildRotunda(stops, accent, points) {

    const floor = new THREE.Mesh(new THREE.CircleGeometry(R + 2, 48), new THREE.MeshStandardMaterial({ color: 0x1d232c, roughness: 0.9 }));
    floor.rotation.x = -Math.PI / 2;
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(R + 2, R + 2, 6, 48, 1, true), new THREE.MeshStandardMaterial({ color: 0x262d38, side: THREE.BackSide, roughness: 1 }));
    wall.position.y = 3;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R + 1.98, 0.04, 8, 96), new THREE.MeshBasicMaterial({ color: accent }));
    ring.rotation.x = Math.PI / 2; ring.position.y = 3.2;
    const light = new THREE.PointLight(accent, 30, 20); light.position.set(0, 5, 0);
    room.add(floor, wall, ring, light);

    const n = Math.max(stops.length, 1);
    stops.forEach((s, i) => {
      const a = -Math.PI / 2 + ((i - (n - 1) / 2) * Math.min(Math.PI * 1.6 / n, 0.45)); // arc in front of the visitor
      const pos = new THREE.Vector3(Math.cos(a) * R, 0, Math.sin(a) * R);
      const item = s.kind === 'exhibit' ? exhibitMesh(s.exhibit, accent) : doorMesh(s, accent);
      item.position.copy(pos);
      item.lookAt(0, 0, 0);
      item.traverse((o) => { if (o.isMesh) { o.userData.i = i; picks.push(o); } });
      room.add(item);
      views.push({ pos: pos.clone().multiplyScalar(0.2).setY(1.6), look: pos.clone().setY(1.4) });
    });
    if (points) toPoints(room);
    jump({ pos: new THREE.Vector3(0, 1.8, 5.5), look: new THREE.Vector3(0, 1.5, -R) }); // the whole arc of the room
  }

  // Light look: every surface becomes a cloud of dots (one cheap draw per object, no lighting)
  function toPoints(group) {
    const meshes = [];
    // Pictures stay real images (one cheap textured quad each): the visitor must see them; the rest becomes dots
    group.traverse((o) => o.isMesh && !o.material.map && meshes.push(o));
    for (const m of meshes) {
      const sampler = new MeshSurfaceSampler(m).build();
      const area = sampler.distribution.at(-1) * m.scale.x * m.scale.y; // rough surface in m², the 900 minimum covers stretched objects
      const n = Math.round(Math.min(6000, Math.max(900, area * 60)));
      const pos = new Float32Array(n * 3), p = new THREE.Vector3();
      for (let k = 0; k < n; k++) { sampler.sample(p); p.toArray(pos, k * 3); }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const src = m.material;
      const glow = src.emissive?.getHex() && src.emissiveIntensity > 0.3; // lit door panels keep their glow colour
      const color = (glow ? src.emissive : src.color).clone();
      const dots = new THREE.Points(geo, new THREE.PointsMaterial({ color, size: 0.06, toneMapped: false }));
      dots.position.copy(m.position); dots.rotation.copy(m.rotation); dots.scale.copy(m.scale);
      dots.userData = m.userData;
      m.parent.add(dots);
      m.visible = false; // kept (and still clickable) so the memory can come back
      memories.push({ dots, mesh: m, i: m.userData.i });
    }
  }

  // "The memory comes back": an exhibit's dots scatter, gather onto its shape, then the solid object reappears.
  let memories = [];
  function restore(i) { // returns how long the animation lasts, in ms (0 = nothing to wait for)
    let ms = 0;
    for (const mem of memories.filter((x) => x.i === i && !x.done)) {
      mem.done = true;
      const { dots, mesh } = mem;
      const mat = mesh.material; // no env map in the light look: less metal, a soft glow so it stays readable
      if (mat.metalness > 0.4) mat.metalness = 0.4;
      if (mat.emissive && !mat.emissive.getHex()) { mat.emissive.copy(mat.color); mat.emissiveIntensity = 0.25; }
      const finish = () => { dots.visible = false; mesh.visible = true; };
      if (reduceMotion.matches) { finish(); continue; }
      const attr = dots.geometry.attributes.position;
      const target = attr.array.slice();
      const start = target.map((v) => v + (Math.random() - 0.5) * 2.4);
      ms = 900;
      anims.push({ start: performance.now(), ms, step: (t) => {
        const k = 1 - (1 - t) ** 3; // ease-out
        for (let j = 0; j < target.length; j++) attr.array[j] = start[j] + (target[j] - start[j]) * k;
        attr.needsUpdate = true;
        if (t === 1) finish();
      } });
    }
    requestRender();
    return ms;
  }

  function exhibitMesh(e, accent) {
    const g = new THREE.Group();
    const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.5, 1, 24), new THREE.MeshStandardMaterial({ color: 0xe9e2d4, roughness: 0.6 }));
    pedestal.position.y = 0.5;
    g.add(pedestal);
    if (e.image) {
      const tex = new THREE.TextureLoader().load(e.image, requestRender);
      tex.colorSpace = THREE.SRGBColorSpace;
      const pic = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 1.5), new THREE.MeshBasicMaterial({ map: tex }));
      pic.position.y = 2.05;
      g.add(pic);
    } else {
      const gem = new THREE.Mesh(new THREE.IcosahedronGeometry(0.35, 0), new THREE.MeshStandardMaterial({ color: accent, metalness: 1, roughness: 0.25, flatShading: true }));
      gem.position.y = 1.45;
      g.add(gem);
    }
    return g;
  }

  function doorMesh(s, accent) {
    const g = new THREE.Group();
    const frame = new THREE.Mesh(new THREE.BoxGeometry(1.7, 2.9, 0.2), new THREE.MeshStandardMaterial({ color: 0xe9e2d4, roughness: 0.5 }));
    frame.position.y = 1.45;
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 2.5), new THREE.MeshStandardMaterial({
      color: s.kind === 'room' ? accent : 0x6fc3df, emissive: s.kind === 'room' ? accent : 0x6fc3df,
      emissiveIntensity: s.href ? 0.6 : 0.08,
    }));
    panel.position.set(0, 1.35, 0.11);
    g.add(frame, panel);
    return g;
  }

  function jump(v) { camera.position.copy(v.pos); lookAt.copy(v.look); }

  function goTo(i) { if (views[i]) goView(views[i]); }
  function goView(v) {
    if (reduceMotion.matches) jump(v);
    else tween = { start: performance.now(), fromPos: camera.position.clone(), toPos: v.pos, fromLook: lookAt.clone(), toLook: v.look };
    requestRender();
  }

  // ---- Mouse/touch (extras: everything is also reachable from the DOM list) ----
  // Click a picture = same as its DOM button. In the gallery: drag to look around, click the floor to walk there.
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  ray.params.Points.threshold = 0.15;
  const marker = new THREE.Mesh(new THREE.RingGeometry(0.2, 0.25, 48), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7, depthWrite: false }));
  marker.rotation.x = -Math.PI / 2; marker.visible = false;
  scene.add(marker);
  function cast(ev, objs) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    return ray.intersectObjects(objs)[0];
  }
  let drag = null;
  canvas.addEventListener('pointerdown', (ev) => { drag = { x: ev.clientX, y: ev.clientY, moved: 0 }; });
  addEventListener('pointerup', () => { setTimeout(() => (drag = null)); });
  canvas.addEventListener('pointermove', (ev) => {
    if (drag && walkable.length) {
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      drag.moved += Math.abs(dx) + Math.abs(dy);
      drag.x = ev.clientX; drag.y = ev.clientY;
      if (drag.moved > 4) {
        tween = null;
        const dir = lookAt.clone().sub(camera.position);
        const yaw = Math.atan2(dir.x, dir.z) - dx * 0.005;
        const pitch = THREE.MathUtils.clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) + dy * 0.004, -0.6, 0.6);
        lookAt.copy(camera.position).add(new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(4));
        marker.visible = false;
        requestRender();
        return;
      }
    }
    if (ev.pointerType !== 'mouse' || !walkable.length) return;
    const hit = !cast(ev, picks) && cast(ev, walkable);
    marker.visible = !!hit;
    if (hit) marker.position.set(hit.point.x, 0.01, hit.point.z);
    requestRender();
  });
  canvas.addEventListener('pointerleave', () => { if (marker.visible) { marker.visible = false; requestRender(); } });
  canvas.addEventListener('click', (ev) => {
    if (drag?.moved > 4) return;
    const hit = cast(ev, picks);
    if (hit) return onPick(hit.object.userData.i);
    const floor = walkable.length && cast(ev, walkable);
    if (!floor) return;
    const to = new THREE.Vector3(THREE.MathUtils.clamp(floor.point.x, -10.4, 10.4), 1.6, THREE.MathUtils.clamp(floor.point.z, -3.3, 3.3));
    const look = lookAt.clone().add(to).sub(camera.position); // keep looking the same way
    goView({ pos: to, look });
  });

  return { showRoom, goTo, restore };
}
