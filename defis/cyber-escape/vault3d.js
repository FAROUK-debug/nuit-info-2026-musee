import * as THREE from 'three';

// Decoration only (aria-hidden): the lock list in the page says the same thing in text.
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const AMBER = 0xf2b544, OFF = 0x3a4350;

export function createVault(el) {
  if (!window.WebGL2RenderingContext) throw new Error('WebGL2 indisponible');
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.domElement.setAttribute('aria-hidden', 'true');
  el.append(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x12161c);
  scene.add(new THREE.HemisphereLight(0xfff4e0, 0x202630, 1.2));
  const key = new THREE.DirectionalLight(0xffffff, 2);
  key.position.set(3, 4, 5);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 50);
  camera.position.set(1.5, 0.6, 8.5);
  camera.lookAt(0, 0, 0);

  const steel = (color) => new THREE.MeshStandardMaterial({ color, metalness: 0.8, roughness: 0.35 });
  // Wall with a glowing room behind the door
  const wall = new THREE.Mesh(new THREE.RingGeometry(1.75, 6, 48), new THREE.MeshStandardMaterial({ color: 0x3a4350, roughness: 0.9 }));
  const inside = new THREE.Mesh(new THREE.CircleGeometry(1.75, 48), new THREE.MeshBasicMaterial({ color: AMBER }));
  inside.position.z = -0.3;
  // Door on a hinge at its left edge
  const hinge = new THREE.Group();
  hinge.position.x = -1.7;
  const door = new THREE.Group();
  door.position.x = 1.7;
  const slab = new THREE.Mesh(new THREE.CylinderGeometry(1.7, 1.7, 0.35, 48), steel(0x9aa3ad));
  slab.rotation.x = Math.PI / 2;
  const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.07, 12, 32), steel(0xe9e2d4));
  wheel.position.z = 0.3;
  door.add(slab, wheel);
  const bolts = [0, 1, 2].map((i) => {
    const bolt = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 12), new THREE.MeshStandardMaterial({ color: OFF, emissive: AMBER, emissiveIntensity: 0 }));
    bolt.position.set((i - 1) * 0.6, 1.1, 0.25);
    door.add(bolt);
    return bolt;
  });
  hinge.add(door);
  scene.add(wall, inside, hinge);

  let target = 0, queued = false;
  function render() {
    queued = false;
    const d = target - hinge.rotation.y;
    hinge.rotation.y = reduceMotion.matches || Math.abs(d) < 0.01 ? target : hinge.rotation.y + d * 0.08;
    wheel.rotation.z = hinge.rotation.y * 3;
    if (hinge.rotation.y !== target) requestRender();
    renderer.render(scene, camera);
  }
  function requestRender() { if (!queued) { queued = true; requestAnimationFrame(render); } }

  new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = el;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    requestRender();
  }).observe(el);

  // ids in lock order, solved = Set of solved ids
  return (ids, solved) => {
    ids.forEach((id, i) => {
      bolts[i].material.color.set(solved.has(id) ? AMBER : OFF);
      bolts[i].material.emissiveIntensity = solved.has(id) ? 0.8 : 0;
    });
    target = solved.size === ids.length ? -1.9 : 0;
    requestRender();
  };
}
