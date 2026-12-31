// Deterministic 3D scene: frame(t) depends only on t and the data given to init().
const W = 1080, H = 1920;
let D, renderer, scene, camera, out, g, hero, prop, quiz, fx, confetti = [], spin = [];
const INK = '#1e1828';

const ease = x => { x = Math.min(Math.max(x, 0), 1) - 1; return 1 + 2.7 * x ** 3 + 1.7 * x * x; };
const rnd = i => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const ramp = new THREE.DataTexture(new Uint8Array([120, 120, 120, 255, 190, 190, 190, 255, 255, 255, 255, 255]), 3, 1);
ramp.needsUpdate = true;
const mat = color => new THREE.MeshToonMaterial({ color, gradientMap: ramp });

function add(parent, geo, color, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geo, mat(color));
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m;
}
function box(p, w, h, d, color, x, y, z, r = 0.12) {       // rounded (bevelled) box
  r = Math.min(r, w / 3, h / 3, d / 3);
  const s = new THREE.Shape(), a = w / 2 - r, b = h / 2 - r;
  s.absarc(a, b, r, 0, Math.PI / 2); s.absarc(-a, b, r, Math.PI / 2, Math.PI);
  s.absarc(-a, -b, r, Math.PI, Math.PI * 1.5); s.absarc(a, -b, r, Math.PI * 1.5, Math.PI * 2);
  const geo = new THREE.ExtrudeGeometry(s, { depth: d - 2 * r, bevelSize: r * 0.6, bevelThickness: r, bevelSegments: 3, curveSegments: 6 });
  geo.translate(0, 0, -(d - 2 * r) / 2);
  return add(p, geo, color, x, y, z);
}
const ball = (p, r, color, x, y, z) => add(p, new THREE.SphereGeometry(r, 32, 24), color, x, y, z);
const tube = (p, r1, r2, h, color, x, y, z) => add(p, new THREE.CylinderGeometry(r1, r2, h, 32), color, x, y, z);

function label(p, text, w, h, x, y, z) {                    // text on a surface
  const c = document.createElement('canvas'); c.width = 1024; c.height = Math.round(1024 * h / w);
  const k = c.getContext('2d');
  fit(k, text, c.height * 0.55, 960); k.textAlign = 'center'; k.textBaseline = 'middle';
  k.lineWidth = 18; k.strokeStyle = INK; k.strokeText(text, 512, c.height / 2);
  k.fillStyle = '#fff'; k.fillText(text, 512, c.height / 2);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true }));
  m.position.set(x, y, z); p.add(m);
}

const PROPS = {
  train(p) {
    box(p, 4.4, 1.9, 1.6, '#2b52b0', 0, 1.5, 0, 0.3); box(p, 4.5, 0.25, 1.7, '#d9dde8', 0, 2.55, 0);
    for (let i = 0; i < 4; i++) box(p, 0.7, 0.6, 0.1, '#bfe6ff', -1.5 + i, 1.9, 0.82, 0.04);
    for (const x of [-1.5, -0.8, 0.8, 1.5]) {
      const wheel = new THREE.Group(); wheel.position.set(x, 0.42, 0.75); p.add(wheel);
      tube(wheel, 0.38, 0.38, 0.25, '#3c3c46', 0, 0, 0).rotation.x = Math.PI / 2;
      box(wheel, 0.55, 0.1, 0.05, '#aab', 0, 0, 0.16, 0.02); spin.push(wheel);
    }
    label(p, D.label, 2.6, 0.7, 0.75, 1.15, 0.95);
  },
  milestone(p) {
    box(p, 2.0, 2.4, 0.9, '#f4f4f4', 0, 1.2, 0, 0.3);
    const cap = add(p, new THREE.CylinderGeometry(1.02, 1.02, 1.04, 40, 1, false, Math.PI / 2, Math.PI), '#ffd028', 0, 2.4, 0);
    cap.rotation.x = Math.PI / 2; cap.receiveShadow = false;
    label(p, D.label, 1.9, 0.7, 0, 1.4, 0.55);
  },
  station(p) {
    for (const x of [-1.7, 1.7]) tube(p, 0.1, 0.12, 2.4, '#667', x, 1.2, 0);
    box(p, 4.4, 1.5, 0.35, '#ffd028', 0, 2.4, 0); label(p, D.label, 4.0, 1.0, 0, 2.4, 0.3);
  },
  track(p) {
    for (let i = 0; i < 12; i++) box(p, 3.0, 0.16, 0.34, '#8a5a32', 0, 0.12, 2.4 - i * 0.6, 0.04);
    for (const x of [-0.9, 0.9]) box(p, 0.16, 0.24, 7.4, '#c3c8d0', x, 0.32, -0.9, 0.04);
    for (let i = 0; i < 220; i++) add(p, new THREE.DodecahedronGeometry(0.06 + rnd(i) * 0.09), '#8d8d94', (rnd(i + 1) - 0.5) * 4.2, 0.07, 2.6 - rnd(i + 2) * 7);
    label(p, D.label, 3.6, 0.8, 0, 2.3, 0);
  },
  road(p) {
    box(p, 3.2, 0.1, 9, '#474750', 0, 0.05, -1.5, 0.03);
    for (let i = 0; i < 9; i++) spin.push(Object.assign(box(p, 0.16, 0.03, 0.55, '#ffd028', 0, 0.13, 0, 0.01), { userData: { lane: i } }));
    const car = new THREE.Group(); car.position.set(0.7, 0.1, 0); p.add(car);
    box(car, 1.2, 0.55, 2.0, '#d63e3e', 0, 0.5, 0, 0.22); box(car, 1.0, 0.5, 1.0, '#bfe6ff', 0, 0.98, -0.1, 0.2);
    for (const x of [-0.6, 0.6]) for (const z of [-0.65, 0.65]) tube(car, 0.27, 0.27, 0.2, '#222', x, 0.27, z).rotation.z = Math.PI / 2;
    label(p, D.label, 3.6, 0.8, 0, 2.5, 0);
  },
  building(p) {
    box(p, 3.0, 2.8, 1.6, '#e6c29a', 0, 1.4, 0);
    add(p, new THREE.ConeGeometry(2.4, 1.2, 4), '#d63e3e', 0, 3.4, 0).rotation.y = Math.PI / 4;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) box(p, 0.5, 0.45, 0.1, '#bfe6ff', -0.85 + i * 0.85, 0.7 + j * 0.75, 0.82, 0.04);
    label(p, D.label, 3.2, 0.7, 0, 4.3, 0.2);
  },
  object(p) {
    tube(p, 1.3, 1.5, 0.6, '#7a6ad0', 0, 0.3, 0);
    const orb = new THREE.Group(); orb.position.y = 2.0; p.add(orb);
    ball(orb, 0.95, '#ffe88c', 0, 0, 0);
    const ring = add(orb, new THREE.TorusGeometry(1.35, 0.09, 16, 64), '#ff8a50'); ring.rotation.x = 1.25; spin.push(orb);
    label(p, D.label, 3.4, 0.75, 0, 3.6, 0);
  }
};

// Cartoon ink outline: a slightly larger, back-face copy of each solid mesh.
const inkMat = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
function outline(root, width = 0.028) {
  const solid = [];
  root.traverse(o => { if (o.isMesh && o.material.isMeshToonMaterial && !o.userData.noInk) solid.push(o); });
  for (const m of solid) {
    m.geometry.computeBoundingBox();
    const size = m.geometry.boundingBox.getSize(new THREE.Vector3()), mid = m.geometry.boundingBox.getCenter(new THREE.Vector3());
    const hull = new THREE.Mesh(m.geometry, inkMat), k = [size.x, size.y, size.z].map(v => 1 + 2 * width / Math.max(v, 0.08));
    hull.scale.set(...k); hull.position.set(mid.x * (1 - k[0]), mid.y * (1 - k[1]), mid.z * (1 - k[2])); m.add(hull);
  }
}
const lathe = (p, pts, color, x, y, z) => add(p, new THREE.LatheGeometry(pts.map(([r, h]) => new THREE.Vector2(r, h)), 48), color, x, y, z);
const limb = (p, len, r, color) => { const m = add(p, new THREE.CapsuleGeometry(r, len, 8, 20), color); return m; };
const plain = m => { m.userData.noInk = true; m.castShadow = false; return m; };

function hand(p, x, y, z) {
  const h = new THREE.Group(); h.position.set(x, y, z); p.add(h);
  ball(h, 0.13, '#ffcda0', 0, 0, 0);
  for (let i = -1; i <= 1; i++) ball(h, 0.055, '#ffcda0', i * 0.075, -0.11, 0.03);
  ball(h, 0.06, '#ffcda0', 0.12, 0.01, 0.06);
  return h;
}

function detective() {
  const h = new THREE.Group();
  const body = new THREE.Group(); h.add(body);                       // flared trench coat
  lathe(body, [[0.01, 0.38], [0.66, 0.4], [0.58, 0.62], [0.44, 0.98], [0.42, 1.25], [0.3, 1.45], [0.01, 1.5]], '#b7773f', 0, 0, 0);
  add(body, new THREE.TorusGeometry(0.47, 0.055, 12, 48), '#4a2c1c', 0, 0.9, 0).rotation.x = Math.PI / 2;
  box(body, 0.16, 0.13, 0.06, '#ffd028', 0, 0.9, 0.5, 0.02);
  for (const y of [1.13, 0.7]) ball(body, 0.045, '#4a2c1c', 0.1, y, y > 1 ? 0.43 : 0.54);
  for (const s of [-1, 1]) box(body, 0.3, 0.13, 0.1, '#8f5a30', s * 0.17, 1.36, 0.32, 0.04).rotation.z = s * 0.55;
  add(body, new THREE.TorusGeometry(0.27, 0.09, 16, 40), '#d63e3e', 0, 1.46, 0).rotation.x = Math.PI / 2;
  box(body, 0.16, 0.42, 0.07, '#d63e3e', -0.14, 1.22, 0.42, 0.03).rotation.z = -0.12;
  const legs = [-0.23, 0.23].map(x => {
    const leg = new THREE.Group(); leg.position.set(x, 0.45, 0); h.add(leg);
    limb(leg, 0.14, 0.13, '#3a3550').position.y = -0.14;
    ball(leg, 0.19, '#2b2433', 0, -0.33, 0.1).scale.set(1, 0.65, 1.45);
    return leg;
  });
  const head = new THREE.Group(); head.position.y = 2.08; h.add(head);
  ball(head, 0.68, '#ffcda0', 0, 0, 0).scale.set(1, 0.96, 0.94);
  for (const s of [-1, 1]) {
    ball(head, 0.14, '#ffcda0', s * 0.67, -0.02, 0);
    plain(ball(head, 0.1, '#f59a8a', s * 0.4, -0.17, 0.51)).scale.set(1.2, 0.7, 0.35);
    for (let i = 0; i < 3; i++) ball(head, 0.15, '#4a2c1c', s * (0.6 - i * 0.05), 0.26 - i * 0.14, -0.2 - i * 0.1);
  }
  ball(head, 0.6, '#4a2c1c', 0, 0.04, -0.14);
  ball(head, 0.095, '#f2b183', 0, -0.08, 0.67);
  const eyes = [-0.23, 0.23].map(x => {
    const e = new THREE.Group(); e.position.set(x, 0.09, 0.57); head.add(e);
    ball(e, 0.17, '#ffffff', 0, 0, 0).scale.z = 0.7;
    e.pupil = new THREE.Group(); e.pupil.position.set(0, 0, 0.11); e.add(e.pupil);
    plain(ball(e.pupil, 0.09, '#5a3418', 0, 0, 0)).scale.z = 0.5;
    plain(ball(e.pupil, 0.05, INK, 0, 0, 0.035)).scale.z = 0.5;
    e.pupil.add(new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 8), new THREE.MeshBasicMaterial({ color: '#fff' })));
    e.pupil.children[2].position.set(0.035, 0.038, 0.065);
    return e;
  });
  const brows = [-0.23, 0.23].map(x => box(head, 0.27, 0.065, 0.08, '#3a2418', x, 0.29, 0.66, 0.02));
  const mouth = ball(head, 0.14, '#8a2432', 0, -0.3, 0.57);
  const hat = new THREE.Group(); hat.position.set(0, 0.48, -0.02); hat.rotation.x = -0.12; head.add(hat);
  lathe(hat, [[0.01, -0.02], [0.9, -0.04], [0.93, 0.03], [0.55, 0.07], [0.5, 0.36], [0.36, 0.5], [0.12, 0.45], [0.01, 0.47]], '#7a4a2a', 0, 0, 0);
  add(hat, new THREE.TorusGeometry(0.535, 0.055, 12, 48), '#d63e3e', 0, 0.14, 0).rotation.x = Math.PI / 2;
  const arm = new THREE.Group(); arm.position.set(0.38, 1.32, 0.1); h.add(arm);   // magnifier arm
  const a1 = limb(arm, 0.45, 0.12, '#b7773f'); a1.position.set(0.27, -0.09, 0.08); a1.rotation.z = 1.25;
  hand(arm, 0.62, 0.03, 0.18);
  tube(arm, 0.05, 0.05, 0.36, '#4a2c1c', 0.67, 0.22, 0.22);
  add(arm, new THREE.TorusGeometry(0.28, 0.06, 16, 48), '#e0b32e', 0.69, 0.66, 0.22);
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.25, 40), new THREE.MeshBasicMaterial({ color: '#cfefff', transparent: true, opacity: 0.35 }));
  glass.position.set(0.69, 0.66, 0.22); arm.add(glass);
  const other = new THREE.Group(); other.position.set(-0.38, 1.32, 0.1); h.add(other);
  const a2 = limb(other, 0.45, 0.12, '#b7773f'); a2.position.set(-0.22, -0.2, 0.05); a2.rotation.z = -0.85;
  hand(other, -0.48, -0.43, 0.08);
  Object.assign(h, { head, eyes, brows, mouth, arm, other, legs, body });
  outline(h);
  return h;
}

function effects() {                                        // dust, shockwave, stars, light rays, birds
  const make = (n, fn) => Array.from({ length: n }, (_, i) => { const m = fn(i); m.castShadow = m.receiveShadow = false; m.visible = false; return m; });
  const glow = c => new THREE.MeshBasicMaterial({ color: c, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const flat = (geo, c) => { const m = new THREE.Mesh(geo, glow(c)); scene.add(m); return m; };
  const dust = make(18, () => flat(new THREE.SphereGeometry(0.3, 12, 8), '#e9d2ae'));
  const ring = make(1, () => flat(new THREE.RingGeometry(0.85, 1, 64), '#fff3a0'))[0]; ring.rotation.x = -Math.PI / 2;
  const stars = make(24, () => flat(new THREE.OctahedronGeometry(0.16), '#fff06a'));
  const rays = new THREE.Group(); rays.position.set(0, 1.8, -2.6); scene.add(rays);
  for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.CircleGeometry(7, 3, i * Math.PI / 6, 0.17), glow('#fff4b8')); rays.add(m); }
  const birds = make(3, () => { const b = new THREE.Group(); scene.add(b); b.wings = [-1, 1].map(s => { const w = new THREE.Group(); b.add(w); box(w, 0.5, 0.05, 0.18, '#3a3550', s * 0.27, 0, 0, 0.02).castShadow = false; return w; }); return b; });
  return { dust, ring, stars, rays, birds };
}

function animateEffects(t, rs) {
  const k = t - rs, landed = t - 0.55;
  fx.dust.forEach((m, i) => {
    const a = i / 18 * 6.283; m.visible = landed > 0 && landed < 0.9;
    m.position.set(Math.cos(a) * (1.2 + landed * 3), 0.25 + landed * 0.6 * rnd(i), Math.sin(a) * (0.8 + landed * 1.6) - 0.4);
    m.scale.setScalar(0.5 + landed * 1.4); m.material.opacity = Math.max(0, 0.8 - landed);
  });
  fx.ring.visible = k > 0 && k < 0.9; fx.ring.position.set(0, 0.12, -0.3); fx.ring.scale.setScalar(0.5 + Math.max(k, 0) * 7);
  fx.ring.material.opacity = Math.max(0, 1 - k / 0.9);
  fx.stars.forEach((m, i) => {
    const age = (k * 0.7 + rnd(i)) % 1; m.visible = k > 0.2;
    m.position.set((rnd(i + 2) - 0.5) * 5, 0.5 + age * 4.5, (rnd(i + 4) - 0.5) * 2);
    m.scale.setScalar(Math.sin(age * Math.PI)); m.rotation.y = t * 4 + i;
  });
  fx.rays.visible = k > 0; fx.rays.rotation.z = t * 0.35;
  fx.rays.children.forEach(m => { m.material.opacity = 0.32 * Math.min(Math.max(k * 2, 0), 1); });
  fx.birds.forEach((b, i) => {
    b.visible = true; b.position.set(((t * (1.1 + i * 0.25) + i * 4) % 14) - 7, 5.2 + i * 0.7 + 0.2 * Math.sin(t * 2 + i), -6);
    b.wings.forEach((w, j) => { w.rotation.z = (j ? 1 : -1) * 0.6 * Math.sin(t * 11 + i); });
  });
}

// Each kind of prop makes its own entrance.
function enter(t) {
  const k = ease(t / 0.75);
  prop.position.set(0, 0, -0.6); prop.rotation.set(0, 0.18 * Math.sin(t * 0.6), 0);
  if (D.prop === 'train' || D.prop === 'road') { prop.position.x = (k - 1) * 10; prop.rotation.z = 0.12 * (1 - Math.min(t / 0.75, 1)); }
  else if (D.prop === 'object') { prop.rotation.y += (1 - k) * 6.283; prop.position.y = (1 - k) * 4; }
  else if (D.prop === 'track') { prop.position.z = -0.6 - (1 - k) * 12; }
  else prop.position.y = (1 - k) * 7;
}

function fit(k, text, size, maxw) {
  do { k.font = `bold ${size}px "Noto Sans Telugu", "DejaVu Sans", sans-serif`; size -= 4; } while (k.measureText(text).width > maxw && size > 24);
}
function words(text, x, y, size, fill, maxw, stroke = 14) {
  fit(g, text, size, maxw); g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  if (stroke) { g.lineWidth = stroke; g.strokeStyle = INK; g.strokeText(text, x, y); }
  g.fillStyle = fill; g.fillText(text, x, y);
}

function questionMark() {                                   // floating mystery marker
  const q = new THREE.Group();
  const hook = add(q, new THREE.TorusGeometry(0.42, 0.14, 16, 40, Math.PI * 1.45), '#ffd028', 0, 0.45, 0);
  hook.rotation.z = -Math.PI * 0.45;
  tube(q, 0.14, 0.14, 0.34, '#ffd028', 0, -0.12, 0); ball(q, 0.18, '#ffd028', 0, -0.55, 0);
  return q;
}
const smooth = x => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };

// Shot list: [start, camera xyz, look-at xyz]. Cuts glide over 0.45 s.
function shots(S) {
  const close = [[1.2, 3.4, 13], [-0.2, 1.6, 0]], wide = [[0, 4.3, 15], [0, 1.35, 0]];
  return [
    [0, ...close], [1.1, ...wide],
    [S.guess[0], [-2.6, 4.0, 14.5], [0, 1.35, 0]],
    [S.guess[1], [0.4, 2.8, 11.5], [-0.4, 1.45, 0.8]],          // close on the detective thinking
    [S.reveal[0], [-0.8, 3.4, 11], [0, 1.75, -0.4]],          // punch in on the answer
    [S.reveal[0] + 2.4, [2.8, 4.6, 14.5], [0, 1.35, 0]],
    [S.loop[0], ...close]                                     // ends where it began, so it loops
  ];
}
function aim(t) {
  const list = shots(D.segs);
  let i = 0; while (i + 1 < list.length && t >= list[i + 1][0]) i++;
  const cur = list[i], prev = list[Math.max(i - 1, 0)], k = i ? smooth((t - cur[0]) / 0.45) : 1;
  const mix = j => cur[j].map((v, n) => prev[j][n] + (v - prev[j][n]) * k);
  const pos = mix(1), look = mix(2), since = t - D.segs.reveal[0];
  const shake = since > 0 && since < 0.6 ? 0.18 * (1 - since / 0.6) : 0;
  camera.position.set(pos[0] + 0.5 * Math.sin(t * 0.4) + shake * Math.sin(t * 61), pos[1] + shake * Math.cos(t * 47), pos[2]);
  camera.lookAt(...look);
}

window.init = data => {
  D = data;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(608, 1080); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  out = document.createElement('canvas'); out.width = W; out.height = H; g = out.getContext('2d');
  scene = new THREE.Scene();
  const sky = document.createElement('canvas'); sky.width = 8; sky.height = 256;
  const s = sky.getContext('2d'), grad = s.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0, D.sky[0]); grad.addColorStop(0.62, D.sky[1]); s.fillStyle = grad; s.fillRect(0, 0, 8, 256);
  scene.background = new THREE.CanvasTexture(sky); scene.fog = new THREE.Fog(D.sky[1], 18, 40);
  camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 100);
  scene.add(new THREE.HemisphereLight('#ffffff', '#806850', 0.45));
  const sun = new THREE.DirectionalLight('#fff2d8', 0.55); sun.position.set(5, 9, 7); sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.04; Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 }); scene.add(sun);
  add(scene, new THREE.PlaneGeometry(80, 80), '#7fbf6a').rotation.x = -Math.PI / 2;
  tube(scene, 4.2, 4.2, 0.08, '#d8b48a', 0, 0.02, 0);
  for (let i = 0; i < 9; i++) {                             // trees and clouds give depth
    const x = (i % 2 ? 1 : -1) * (3.5 + rnd(i) * 4), z = -4 - rnd(i + 9) * 10;
    tube(scene, 0.18, 0.25, 1.2, '#8a5a32', x, 0.6, z); ball(scene, 0.8 + rnd(i + 3) * 0.5, '#3f9d5a', x, 1.8, z);
  }
  for (let i = 0; i < 5; i++) {
    const c = new THREE.Group(); c.position.set(-9 + i * 4.5, 6 + rnd(i) * 3, -12); scene.add(c);
    for (const [dx, r] of [[-0.8, 0.6], [0, 0.9], [0.9, 0.65]]) ball(c, r, '#ffffff', dx, 0, 0).castShadow = false;
    spin.push(Object.assign(c, { userData: { cloud: c.position.x } }));
  }
  prop = new THREE.Group(); prop.position.z = -0.6; scene.add(prop); (PROPS[D.prop] || PROPS.object)(prop); outline(prop, 0.035);
  hero = detective(); hero.position.set(-1.1, 0, 3.0); hero.scale.setScalar(0.66); scene.add(hero);
  quiz = questionMark(); scene.add(quiz);
  fx = effects();
  const colours = ['#ffd028', '#2eaa5a', '#d63e3e', '#ffffff', '#4aa8ff'];
  for (let i = 0; i < 90; i++) { const c = box(scene, 0.1, 0.16, 0.02, colours[i % 5], 0, -5, 0, 0.005); c.visible = false; c.castShadow = c.receiveShadow = false; confetti.push(c); }
};

window.frame = t => {
  const S = D.segs, [hs, he] = S.hook, [gs, ge, gp] = S.guess, [rs] = S.reveal;
  const think = t >= ge && t < gp, happy = t >= rs && t < rs + 2, talking = D.words.some(w => t >= w[1] && t <= w[2]);
  const punch = t >= rs ? Math.max(0, 1 - (t - rs) / 1.2) : 0;
  aim(t);
  enter(t);
  const land = t > 0.45 && t < 0.95 ? Math.sin((t - 0.45) * Math.PI * 4) * (0.95 - t) * 0.5 : 0;
  if (happy) prop.position.y += Math.abs(Math.sin((t - rs) * 6)) * 0.3 * punch;
  prop.scale.set(1 + land + 0.08 * punch, 1 - land + 0.08 * punch, 1 + land);
  quiz.visible = t < rs; quiz.position.set(D.prop === 'station' || D.prop === 'building' ? 2.0 : 1.1, (D.prop === 'building' || D.prop === 'station' ? 4.4 : 3.75) + 0.15 * Math.sin(t * 3), -0.4);
  quiz.rotation.y = Math.sin(t * 2) * 0.6; quiz.scale.setScalar(ease((t - 0.5) / 0.4) * (think ? 1.2 + 0.12 * Math.sin(t * 10) : 1));
  for (const o of spin) {
    if (o.userData.cloud !== undefined) o.position.x = ((o.userData.cloud + t * 0.3 + 11) % 22) - 11;
    else if (o.userData.lane !== undefined) o.position.z = -6 + ((o.userData.lane + t * 1.6) % 9);
    else if (D.prop === 'train') o.rotation.z = -t * 3; else o.rotation.y = t * 1.2;
  }
  const walk = smooth(t / 1.3);
  hero.position.x = -1.1 - 3 * (1 - walk);
  hero.position.y = happy ? Math.abs(Math.sin(t * 8)) * 0.35 : walk < 1 ? Math.abs(Math.sin(t * 11)) * 0.15 : 0;
  const jump = t - rs, flip = jump > 0 && jump < 0.7 ? smooth(jump / 0.7) : 0;
  hero.position.y += flip ? Math.sin(flip * Math.PI) * 1.1 : 0;
  hero.rotation.y = 0.25 + 0.12 * Math.sin(t * 1.3) + flip * 6.283;
  hero.body.scale.y = 1 + 0.02 * Math.sin(t * 3);
  hero.legs.forEach((leg, i) => { leg.rotation.x = walk < 1 ? 0.7 * Math.sin(t * 11 + i * Math.PI) : 0; });
  hero.head.rotation.z = think ? 0.18 : 0.05 * Math.sin(t * 2);
  hero.head.rotation.x = talking ? 0.05 * Math.sin(t * 9) : 0;
  for (const e of hero.eyes) { e.scale.y = (t % 3.1) < 0.12 ? 0.1 : 1; e.scale.x = e.scale.z = happy ? 1.3 : 1; e.pupil.position.y = think ? 0.06 : 0; }
  hero.brows.forEach((b, i) => { b.rotation.z = (i ? -1 : 1) * (think ? -0.35 : happy ? 0.25 : 0); b.position.y = happy ? 0.38 : 0.29; });
  hero.mouth.scale.set(1.3, happy ? 1.2 : talking && Math.floor(t * 9) % 2 ? 1 : 0.35, 0.5);
  hero.arm.rotation.z = happy ? 0.9 : 0.1 * Math.sin(t * 2.2);
  hero.other.rotation.z = happy ? -1.9 + 0.3 * Math.sin(t * 14) : think ? 1.7 : 0.25 * Math.sin(t * 3);   // wave, chin, gesture
  animateEffects(t, rs);
  confetti.forEach((c, i) => {
    const k = t - rs; c.visible = k > 0 && k < 2.2;
    const ang = rnd(i) * 6.28, v = 1 + rnd(i + 5) * 3.5;
    c.position.set(Math.cos(ang) * v * k, 3 + (3 + rnd(i + 7) * 3) * k - 4.5 * k * k, Math.sin(ang) * v * k * 0.6 + 1);
    c.rotation.set(k * 7 + i, k * 5, i);
  });
  renderer.render(scene, camera);

  g.drawImage(renderer.domElement, 0, 0, W, H);             // crisp 2D overlay
  if (think) {                                              // tension: spotlight with a heartbeat
    const beat = Math.pow(Math.abs(Math.sin((t - ge) * Math.PI)), 8);
    const shade = g.createRadialGradient(540, 900, 260 - 40 * beat, 540, 900, 1100);
    shade.addColorStop(0, 'rgba(20,8,40,0)'); shade.addColorStop(1, `rgba(20,8,40,${0.62 + 0.2 * beat})`);
    g.fillStyle = shade; g.fillRect(0, 0, W, H);
  }
  if (t >= rs && t < rs + 0.3) { g.fillStyle = `rgba(255,255,255,${0.75 * (1 - (t - rs) / 0.3)})`; g.fillRect(0, 0, W, H); }
  g.save(); g.translate(540, 210 + 6 * Math.sin(t * 2)); const pop = 0.4 + 0.6 * ease(t / 0.45); g.scale(pop, pop);
  words(D.header, 0, 0, 96, '#ffd028', 960, 20); g.restore();
  if (t >= gs) D.options.forEach((opt, i) => {
    const p = ease((t - gs - i * (ge - gs) / 4) / 0.35); if (p <= 0) return;
    const right = i === D.answer, x = 650 + (1 - p) * 800, y = 1340 + i * 118;
    g.fillStyle = 'rgba(0,0,0,.25)'; g.beginPath(); g.roundRect(x - 330, y - 40, 660, 100, 34); g.fill();
    g.fillStyle = t < rs ? '#fff' : right ? '#2eaa5a' : '#96969b'; g.strokeStyle = INK; g.lineWidth = 8;
    g.beginPath(); g.roundRect(x - 330, y - 50, 660, 100, 34); g.fill(); g.stroke();
    words(`${'ABC'[i]}. ${opt}`, x, y, 54, t < rs ? INK : '#fff', 600, 0);
  });
  if (think) {
    const left = gp - t;
    g.fillStyle = '#fff'; g.strokeStyle = INK; g.lineWidth = 8; g.beginPath(); g.arc(540, 430, 100, 0, 7); g.fill(); g.stroke();
    g.strokeStyle = '#d63e3e'; g.lineWidth = 22; g.beginPath(); g.arc(540, 430, 80, -1.571, -1.571 + 6.283 * left / (gp - ge)); g.stroke();
    words(String(Math.ceil(left)), 540, 430, 90, INK, 150, 0);
  }
  D.chunks.forEach((chunk, n) => {
    const next = n + 1 < D.chunks.length ? D.chunks[n + 1][0][1] : chunk[chunk.length - 1][2] + 0.5;
    if (t < chunk[0][1] || t >= Math.min(next, chunk[chunk.length - 1][2] + 0.6)) return;
    let size = 70; const total = () => chunk.reduce((s, w) => s + g.measureText(w[0] + ' ').width, 0);
    fit(g, chunk.map(w => w[0]).join(' '), size, 950);
    let x = 540 - total() / 2; g.textAlign = 'left'; g.textBaseline = 'middle'; g.lineWidth = 16; g.strokeStyle = INK; g.lineJoin = 'round';
    for (const w of chunk) {
      const width = g.measureText(w[0] + ' ').width, now = t >= w[1] && t < w[2];
      const y = 1705 - (now ? 14 * Math.sin(Math.PI * (t - w[1]) / (w[2] - w[1])) : 0);   // spoken word hops
      g.strokeText(w[0], x, y); g.fillStyle = t >= w[1] ? '#ffd028' : '#fff'; g.fillText(w[0], x, y); x += width;
    }
  });
  return out.toDataURL('image/jpeg', 0.92);
};
