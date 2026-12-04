import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshSurfaceSampler } from 'three/addons/math/MeshSurfaceSampler.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';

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

  // Gallery look: soft corner shadows (GTAO, desktop only: too heavy for phones) + glow around the ceiling strips
  const phone = matchMedia('(pointer: coarse)').matches;
  // GTAO turns the frame black on a multisampled target, so desktop smooths edges with SMAA instead
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: phone ? 4 : 0 }));
  composer.addPass(new RenderPass(scene, camera));
  const ao = phone ? null : new GTAOPass(scene, camera, 1, 1);
  if (ao) { ao.blendIntensity = 0.8; ao.updateGtaoMaterial({ radius: 0.5, distanceFallOff: 1, thickness: 1 }); composer.addPass(ao); }
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(1, 1), 0.25, 0.4, 2.5));
  composer.addPass(new OutputPass());
  if (!phone) composer.addPass(new SMAAPass());
  let post = false; // on in the photo-real gallery, off for the rotunda / light look
  const lookAt = new THREE.Vector3(0, 1.4, -5);
  camera.lookAt(lookAt);

  let room = null; // THREE.Group of the current room
  let views = [];  // camera position + target per stop
  let picks = [];  // meshes that can be clicked
  const R = 7;     // rotunda radius

  // ---- render on demand (saves battery, nothing moves unless asked) ----
  let queued = false, tween = null;
  let anims = []; // per-frame callbacks (t from 0 to 1), used by restore()
  let loops = []; // callbacks run every frame while the room shows (bouncing arrows, glowing doors)
  let doors = []; // { x, i }: walking up to x (|z| < 1.2) goes through the door of stop i
  function render() {
    queued = false;
    const now = performance.now();
    anims = anims.filter((a) => {
      const t = Math.min(1, (now - a.start) / a.ms);
      a.step(t);
      return t < 1;
    });
    if (anims.length) requestRender();
    if (loops.length) { loops.forEach((f) => f(now / 1000)); requestRender(); }
    if (held.size && walkable.length) walkStep(now); else lastStep = 0;
    if (tween) {
      const t = Math.min(1, (performance.now() - tween.start) / 700);
      const k = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2; // ease-in-out
      camera.position.lerpVectors(tween.fromPos, tween.toPos, k);
      lookAt.lerpVectors(tween.fromLook, tween.toLook, k);
      if (t === 1) tween = null; else requestRender();
    }
    camera.lookAt(lookAt);
    if (post) composer.render(); else renderer.render(scene, camera);
    doorCheck();
  }
  function requestRender() { if (!queued) { queued = true; requestAnimationFrame(render); } }

  function fit() {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h);
    camera.aspect = w / h;
    // Phone held upright: widen the view so the room still fits across (as wide as a 1.2 screen, capped at 80°)
    camera.fov = Math.min(80, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(27.5)) * Math.max(1, 1.2 / camera.aspect))));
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
      // Then swap in a real 360° photo of a sculpture gallery (Poly Haven, CC0) for the reflections; never shown as background
      new HDRLoader().load('assets/env/sculpture_exhibition_1k.hdr', (hdr) => {
        envMap = pmrem.fromEquirectangular(hdr).texture; hdr.dispose(); pmrem.dispose();
        if (scene.environment) { scene.environment = envMap; requestRender(); }
      }, undefined, () => pmrem.dispose());
    }
    scene.environment = points ? null : envMap;
    scene.environmentIntensity = 0.6;
    renderer.setPixelRatio(points ? 1 : Math.min(devicePixelRatio, 2));
    scene.fog = real ? null : fog;
    post = real;
    room = new THREE.Group();
    views = []; picks = []; memories = []; anims = []; walkable = []; loops = []; doors = [];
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
      // Floor, walls and ceiling wear photographed textures (Poly Haven scans, CC0), lit live;
      // the benches keep their baked look.
      g.traverse((o) => {
        if (!o.isMesh) return;
        if (SURFACES.includes(o.name)) boxUV(o.geometry);
        else o.material = new THREE.MeshBasicMaterial({ map: o.material.map });
      });
      RectAreaLightUniformsLib.init();
      for (const z of [-1.5, 1.5]) { // the two daylight slots in the ceiling, as real soft lights
        const l = new THREE.RectAreaLight(0xfff3e4, 5, 21, 0.96);
        l.position.set(0, 4.45, z); l.lookAt(0, 0, z); g.add(l);
      }
      // Real scanned objects: plants either side of each door, a marble bust on a plinth mid-room
      const add = (url, x, z, ry = 0, y = 0) => new GLTFLoader().loadAsync(url).then(({ scene: m }) => {
        m.position.set(x, y, z); m.rotation.y = ry; g.add(m); requestRender();
      }).catch(() => {});
      for (const [x, z] of [[10.45, -1.85], [10.45, 1.85], [-10.5, -3.45], [-10.5, 3.45]]) add('assets/models/potted_plant_02/potted_plant_02_2k.gltf', x, z);
      const plinth = new THREE.Mesh(new THREE.BoxGeometry(0.5, 1.05, 0.5), new THREE.MeshStandardMaterial({ color: 0xeeeae2, roughness: 0.4 }));
      plinth.position.set(-1.8, 0.525, 0); g.add(plinth);
      add('assets/models/marble_bust_01/marble_bust_01_2k.gltf', -1.8, 0, -Math.PI / 2, 1.05);
      // Daylight strips in the ceiling, where the baked area lights are
      for (const z of [-1.5, 1.5]) {
        const strip = new THREE.Mesh(new THREE.PlaneGeometry(21.5, 0.96), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xfff8ee).multiplyScalar(3) }));
        strip.rotation.x = Math.PI / 2; strip.position.set(0, 4.78, z);
        g.add(strip);
      }
      gallery = g;
      return g;
    });
    return galleryLoad;
  }

  // ---- Photographed surfaces: the hall in cream marble and warm plaster, the rooms in oak parquet and white stucco ----
  const SURFACES = ['Floor', 'Walls', 'Ceiling', 'Corridor'];
  // UVs in metres from each face's direction (the model's own UVs were made for the old bake)
  function boxUV(geo) {
    const p = geo.attributes.position, n = geo.attributes.normal, uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) {
      const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
      const [u, v] = ay >= ax && ay >= az ? [p.getX(i), p.getZ(i)] : ax >= az ? [p.getZ(i), p.getY(i)] : [p.getX(i), p.getY(i)];
      uv[i * 2] = u; uv[i * 2 + 1] = v;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }
  const texLoader = new THREE.TextureLoader(), texCache = {};
  function scanned(name, metres, opts = {}) { // a material from a photographed texture set
    const t = (kind, color) => {
      const tex = texCache[name + kind] ??= texLoader.load(`assets/tex/${name}_${kind}.jpg`, requestRender);
      tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(1 / metres, 1 / metres);
      tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
      if (color) tex.colorSpace = THREE.SRGBColorSpace;
      return tex;
    };
    return new THREE.MeshStandardMaterial({ map: t('Diffuse', true), normalMap: t('nor_gl'), roughnessMap: t('Rough'), ...opts });
  }
  let looks = null;
  function surfaceLook(roomId, accent) {
    looks ??= {
      hall: { Floor: scanned('marble_01', 3, { envMapIntensity: 0.8 }), Walls: scanned('beige_wall_001', 3), Ceiling: scanned('white_stucco', 3, { emissive: 0xfff4e6, emissiveIntensity: 0.55 }) },
      room: { Floor: scanned('herringbone_parquet', 2.2, { envMapIntensity: 0.5 }), Walls: scanned('white_stucco', 2.5), Ceiling: scanned('white_stucco', 3, { emissive: 0xfff4e6, emissiveIntensity: 0.55 }) },
    };
    const set = looks[roomId === 'hall' ? 'hall' : 'room'];
    set.Walls.color.set(0xffffff).lerp(new THREE.Color(accent), roomId === 'hall' ? 0 : 0.12); // each room lightly painted in its colour
    return { ...set, Corridor: set.Walls }; // one mesh with walls and floor: plaster reads right through the doorway
  }

  // Museum lighting: a warm pool of light on the wall around every picture, as from a ceiling spot
  let poolTex = null;
  function lightPool() {
    poolTex ??= textTexture(256, 256, (ctx, w, h) => {
      const gr = ctx.createRadialGradient(w / 2, h * 0.42, 0, w / 2, h * 0.42, w / 2);
      gr.addColorStop(0, 'rgba(255,226,180,0.55)'); gr.addColorStop(0.55, 'rgba(255,220,170,0.2)'); gr.addColorStop(1, 'rgba(255,220,170,0)');
      ctx.clearRect(0, 0, w, h); ctx.fillStyle = gr; ctx.fillRect(0, 0, w, h);
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 3.4), new THREE.MeshBasicMaterial({ map: poolTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    m.position.z = 0.004;
    return m;
  }

  function buildGallery(roomId, stops, look, accent) {
    const r = room;
    loadGallery().then((g) => {
      if (room !== r) return;
      const mats = surfaceLook(roomId, accent);
      g.traverse((o) => { if (o.isMesh && mats[o.name]) o.material = mats[o.name]; });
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
    let wall = 0;
    stops.forEach((s, i) => {
      let item, view;
      if (s.kind === 'room') {
        // Hall: each room hangs on the side walls like a big picture, mid-hall so all four show from the entrance
        const bay = slot(4 + wall++);
        item = roomTable(s); item.position.set(bay.pos.x, 0, bay.pos.z); item.rotation.y = bay.rotY; view = bay.view;
      } else if (s.kind === 'door') {
        const far = s.next;
        item = far ? exitDoor(accent) : backDoor();
        const x = far ? 10.95 : -10.97;
        item.position.set(x, 0, 0); item.rotation.y = far ? -Math.PI / 2 : Math.PI / 2;
        view = { pos: new THREE.Vector3(far ? 6.3 : -6.3, 1.6, 0), look: new THREE.Vector3(x, 1.75, 0) };
        doors.push({ x: far ? 10.25 : -10.3, i });
      } else {
        const bay = slot(wall++);
        item = s.kind === 'exhibit' ? framedPicture(s.exhibit) : framedDoor(s, accent);
        item.position.copy(bay.pos); item.rotation.y = bay.rotY; view = bay.view;
      }
      item.traverse((o) => { if (o.isMesh) { o.userData.i = i; picks.push(o); } });
      if (s.kind !== 'door') { const pool = lightPool(); pool.position.y = s.kind === 'room' ? 1.95 : 0.25; item.add(pool); } // added after picks: the glow is not clickable
      r.add(item);
      views.push(view);
    });
    jump({ pos: new THREE.Vector3(-9.6, 1.65, 0), look: new THREE.Vector3(0, 1.5, 0) }); // from the entrance, the whole room
    doorUsed = false;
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
    tex.userData.paint = paint; // to redraw later (an image finished loading)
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

  // A bouncing arrow (like in a game) that says "go here"
  function arrow(color = 0xf2b544) {
    const m = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.34, 24), new THREE.MeshBasicMaterial({ color, toneMapped: false }));
    m.rotation.z = Math.PI; // point down
    const y = () => m.userData.y;
    if (!reduceMotion.matches) loops.push((t) => { m.position.y = y() + Math.sin(t * 4) * 0.09; m.rotation.y = t * 1.5; });
    return m;
  }

  // Hall picture of a room: its photo, its number and years, and a lock until the room is open
  function roomTable(s) {
    const g = new THREE.Group();
    const W = 1.7, H = 1.28;
    const board = new THREE.Group(); board.position.y = 1.1 + H / 2;
    frame(board, W, H);
    const img = new Image();
    const tex = textTexture(1024, 770, (ctx, w, h) => {
      ctx.fillStyle = '#1d232c'; ctx.fillRect(0, 0, w, h);
      if (img.complete && img.naturalWidth) { // cover-crop, like a profile photo
        const k = Math.max(w / img.naturalWidth, (h - 190) / img.naturalHeight), iw = img.naturalWidth * k, ih = img.naturalHeight * k;
        ctx.drawImage(img, (w - iw) / 2, (h - 190 - ih) / 2, iw, ih);
      }
      if (s.locked) { ctx.fillStyle = 'rgba(10,12,16,.62)'; ctx.fillRect(0, 0, w, h - 190); }
      ctx.fillStyle = '#12161c'; ctx.fillRect(0, h - 190, w, 190);
      ctx.fillStyle = '#f5f1e8'; ctx.textAlign = 'center';
      ctx.font = `600 72px ${DISPLAY}`; ctx.fillText(s.short || s.label, w / 2, h - 110);
      ctx.font = `700 52px ${BODY}`; ctx.fillStyle = s.locked ? '#9aa4b0' : '#f2b544';
      ctx.fillText(s.locked ? `${s.sub} · fermée` : s.seen ? `${s.sub} · visitée` : s.sub, w / 2, h - 40);
      if (s.locked) { // padlock
        const cx = w / 2, cy = (h - 190) / 2 + 40;
        ctx.strokeStyle = '#f5f1e8'; ctx.lineWidth = 26; ctx.beginPath(); ctx.arc(cx, cy - 70, 70, Math.PI, 0); ctx.stroke();
        ctx.fillStyle = '#f5f1e8'; ctx.fillRect(cx - 115, cy - 70, 230, 170);
        ctx.fillStyle = '#12161c'; ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI * 2); ctx.fill(); ctx.fillRect(cx - 9, cy, 18, 55);
      }
    });
    if (s.image) { img.onload = () => tex.userData.paint(); img.src = s.image; }
    const pic = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.16, H - 0.16), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
    pic.position.z = 0.015; board.add(pic);
    g.add(board);
    if (s.current) { const a = arrow(); a.userData.y = 1.1 + H + 0.4; a.position.y = a.userData.y; g.add(a); }
    return g;
  }

  // Far doorway: a glowing frame in the room colour, an arrow above, "next room" written on the floor
  function exitDoor(accent) {
    const g = new THREE.Group();
    const glow = new THREE.MeshBasicMaterial({ color: accent, toneMapped: false, transparent: true });
    for (const [w, h, x, y] of [[2.7, 0.16, 0, 3.25], [0.16, 3.25, -1.27, 1.62], [0.16, 3.25, 1.27, 1.62]]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.06), glow); m.position.set(x, y, 0.04); g.add(m);
    }
    if (!reduceMotion.matches) loops.push((t) => { glow.opacity = 0.65 + Math.sin(t * 3) * 0.35; });
    // glowing veil in the opening; clicking it goes through
    const hit = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 3.2), new THREE.MeshBasicMaterial({ color: accent, transparent: true, opacity: 0.22, depthWrite: false, toneMapped: false }));
    hit.position.set(0, 1.6, 0.05); g.add(hit);
    const a = arrow(accent); a.userData.y = 2.75; a.position.set(0, 2.75, 0.3); g.add(a);
    return g;
  }

  // Door back to the hall, on the wall behind the visitor
  function backDoor() {
    const g = new THREE.Group();
    const wood = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.6 });
    const leaf = new THREE.Mesh(new THREE.BoxGeometry(1.6, 2.6, 0.06), wood); leaf.position.set(0, 1.3, 0.03); g.add(leaf);
    for (const [w, h, x, y] of [[1.9, 0.12, 0, 2.66], [0.12, 2.66, -0.88, 1.33], [0.12, 2.66, 0.88, 1.33]]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.1), FRAME); m.position.set(x, y, 0.05); g.add(m);
    }
    const knob = new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 12), new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 1, roughness: 0.3 }));
    knob.position.set(0.6, 1.2, 0.1); g.add(knob);
    const tex = textTexture(800, 200, (ctx, w, h) => {
      ctx.fillStyle = '#12161c'; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#f5f1e8'; ctx.textAlign = 'center'; ctx.font = `600 88px ${DISPLAY}`; ctx.fillText('← Hall', w / 2, 130);
    });
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.25), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
    sign.position.set(0, 2.95, 0.03); g.add(sign);
    return g;
  }

  // Walking up to a door goes through it (once per room)
  let doorUsed = false;
  function doorCheck() {
    if (doorUsed || tween || !doors.length) return;
    const p = camera.position;
    const d = doors.find((x) => Math.abs(p.z) < 1.2 && (x.x > 0 ? p.x >= x.x : p.x <= x.x));
    if (d) { doorUsed = true; held.clear(); pick(d.i); }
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

  function jump(v) { tween = null; camera.position.copy(v.pos); lookAt.copy(v.look); } // also stops a glide still going from the last room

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
  // ---- Mouse look on a computer, like a game: click the room to aim with the mouse, Escape lets go ----
  const aiming = () => document.pointerLockElement === canvas;
  const centre = new THREE.Vector2(0, 0);
  function pick(i) { if (aiming()) document.exitPointerLock(); onPick(i); } // a card or the quiz needs the mouse back
  function aimBy(dx, dy) {
    tween = null;
    const dir = lookAt.clone().sub(camera.position);
    const yaw = Math.atan2(dir.x, dir.z) - dx;
    const pitch = THREE.MathUtils.clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) - dy, -0.6, 0.6);
    lookAt.copy(camera.position).add(new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(4));
    ray.setFromCamera(centre, camera);
    document.body.classList.toggle('aim-on', !!ray.intersectObjects(picks)[0]); // crosshair lights up on something to open
    requestRender();
  }
  document.addEventListener('pointerlockchange', () => {
    document.body.classList.toggle('aim', aiming());
    if (!aiming()) document.body.classList.remove('aim-on');
    marker.visible = false; requestRender();
  });

  let drag = null;
  canvas.addEventListener('pointerdown', (ev) => { drag = { x: ev.clientX, y: ev.clientY, moved: 0 }; });
  addEventListener('pointerup', () => { setTimeout(() => (drag = null)); });
  canvas.addEventListener('pointermove', (ev) => {
    if (aiming()) return aimBy(ev.movementX * 0.0022, ev.movementY * 0.0022);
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
    if (aiming()) { // click = open what the crosshair points at
      ray.setFromCamera(centre, camera);
      const hit = ray.intersectObjects(picks)[0];
      if (hit) pick(hit.object.userData.i);
      return;
    }
    if (drag?.moved > 4) return;
    if (ev.pointerType === 'mouse' && walkable.length && canvas.requestPointerLock && !lockRefused) {
      // Some embedded browsers refuse pointer lock: then the mouse simply clicks, like a touch
      Promise.resolve(canvas.requestPointerLock()).catch(() => { lockRefused = true; tap(ev); });
      return;
    }
    tap(ev);
  });
  let lockRefused = false;
  function tap(ev) {
    const hit = cast(ev, picks); // tap a picture to open it, tap the floor to walk there
    if (hit) return pick(hit.object.userData.i);
    const floor = walkable.length && cast(ev, walkable);
    if (!floor) return;
    const to = new THREE.Vector3(THREE.MathUtils.clamp(floor.point.x, -10.4, 10.4), 1.6, THREE.MathUtils.clamp(floor.point.z, -3.3, 3.3));
    const look = lookAt.clone().add(to).sub(camera.position); // keep looking the same way
    goView({ pos: to, look });
  }

  // ---- Keyboard walk in the gallery (by key position: W A S D on QWERTY = Z Q S D on AZERTY) ----
  // W/S: forward and back, A/D: step sideways, Q/E: turn (AZERTY: Z S, Q D, A E). Arrows stay with the DOM list.
  const held = new Set();
  let lastStep = 0;
  const WALK = { KeyW: 1, KeyS: -1 }, SIDE = { KeyD: 1, KeyA: -1 }, TURN = { KeyQ: 1, KeyE: -1 };
  function walkStep(now) {
    const dt = lastStep ? Math.min(0.05, (now - lastStep) / 1000) : 0;
    lastStep = now;
    tween = null;
    const dir = lookAt.clone().sub(camera.position);
    let move = 0, side = 0, turn = 0;
    for (const k of held) { move += WALK[k] || 0; side += SIDE[k] || 0; turn += TURN[k] || 0; }
    if (turn) dir.applyAxisAngle(new THREE.Vector3(0, 1, 0), turn * 1.6 * dt);
    const flat = new THREE.Vector3(dir.x, 0, dir.z).normalize();
    const step = new THREE.Vector3(flat.x * move - flat.z * side, 0, flat.z * move + flat.x * side);
    if (step.lengthSq() > 1) step.normalize(); // diagonals no faster
    camera.position.addScaledVector(step, 2.2 * dt);
    camera.position.x = THREE.MathUtils.clamp(camera.position.x, -10.4, 10.4);
    camera.position.z = THREE.MathUtils.clamp(camera.position.z, -3.3, 3.3);
    lookAt.copy(camera.position).add(dir);
    requestRender();
  }
  addEventListener('keydown', (ev) => {
    if (!walkable.length || !(ev.code in WALK || ev.code in SIDE || ev.code in TURN) || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    if (ev.target.closest?.('input, textarea, select, [contenteditable], dialog') || document.querySelector('dialog[open]')) return;
    ev.preventDefault();
    held.add(ev.code);
    requestRender();
  });
  addEventListener('keyup', (ev) => held.delete(ev.code));
  addEventListener('blur', () => held.clear());

  return { showRoom, goTo, restore };
}
