import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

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
  // Env map so metal materials reflect something instead of rendering black
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.6;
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
  function render() {
    queued = false;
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

  function showRoom(roomId, stops) {
    if (room) { scene.remove(room); dispose(room); }
    room = new THREE.Group();
    views = []; picks = [];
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
    scene.add(room);
    if (views[0]) jump(views[0]);
    requestRender();
  }

  function exhibitMesh(e, accent) {
    const g = new THREE.Group();
    const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.5, 1, 24), new THREE.MeshStandardMaterial({ color: 0xe9e2d4, roughness: 0.6 }));
    pedestal.position.y = 0.5;
    g.add(pedestal);
    if (e.image) {
      const tex = new THREE.TextureLoader().load(e.image, requestRender);
      tex.colorSpace = THREE.SRGBColorSpace;
      const pic = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.1), new THREE.MeshBasicMaterial({ map: tex }));
      pic.position.y = 1.9;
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
  canvas.addEventListener('click', (ev) => {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(picks)[0];
    if (hit) onPick(hit.object.userData.i);
  });

  return { showRoom, goTo };
}
