import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshSurfaceSampler } from 'three/addons/math/MeshSurfaceSampler.js';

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
  scene.fog = new THREE.Fog(0x12161c, 10, 26);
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

  new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    requestRender();
  }).observe(canvas);

  function dispose(obj) {
    obj.traverse((o) => {
      o.geometry?.dispose();
      [].concat(o.material || []).forEach((m) => { m.map?.dispose(); m.dispose(); });
    });
  }

  function showRoom(roomId, stops, look = '3d') {
    if (room) { scene.remove(room); dispose(room); }
    const points = look === 'points';
    if (!points && !envMap) {
      // Env map so metal materials reflect something instead of rendering black
      const pmrem = new THREE.PMREMGenerator(renderer);
      envMap = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
      pmrem.dispose();
    }
    scene.environment = points ? null : envMap;
    scene.environmentIntensity = 0.6;
    renderer.setPixelRatio(points ? 1 : Math.min(devicePixelRatio, 2));
    room = new THREE.Group();
    views = []; picks = []; memories = []; anims = [];
    const accent = ROOM_COLORS[roomId] ?? 0xf2b544;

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
      const a = -Math.PI / 2 + ((i - (n - 1) / 2) * Math.min(Math.PI * 1.6 / n, 0.7)); // arc in front of the visitor
      const pos = new THREE.Vector3(Math.cos(a) * R, 0, Math.sin(a) * R);
      const item = s.kind === 'exhibit' ? exhibitMesh(s.exhibit, accent) : doorMesh(s, accent);
      item.position.copy(pos);
      item.lookAt(0, 0, 0);
      item.traverse((o) => { if (o.isMesh) { o.userData.i = i; picks.push(o); } });
      room.add(item);
      views.push({ pos: pos.clone().multiplyScalar(0.2).setY(1.6), look: pos.clone().setY(1.4) });
    });
    if (points) toPoints(room);
    scene.add(room);
    if (views[0]) jump(views[0]);
    requestRender();
  }

  // Light look: every surface becomes a cloud of dots (one cheap draw per object, no lighting)
  function toPoints(group) {
    const meshes = [];
    group.traverse((o) => o.isMesh && meshes.push(o));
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
      const color = src.map ? new THREE.Color(0x8fa3b8) : (glow ? src.emissive : src.color).clone(); // pictures: muted dots until restored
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

  function goTo(i) {
    const v = views[i];
    if (!v) return;
    if (reduceMotion.matches) jump(v);
    else tween = { start: performance.now(), fromPos: camera.position.clone(), toPos: v.pos, fromLook: lookAt.clone(), toLook: v.look };
    requestRender();
  }

  // Mouse/touch: same action as the matching DOM button
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  ray.params.Points.threshold = 0.15;
  canvas.addEventListener('click', (ev) => {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(picks)[0];
    if (hit) onPick(hit.object.userData.i);
  });

  return { showRoom, goTo, restore };
}
