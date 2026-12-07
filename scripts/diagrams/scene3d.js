import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const { geo, cfg, W, H, svg } = window.__DATA;
const PAPER = "#eef2f7";

const canvas = document.getElementById("c");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(W, H, false);
canvas.style.width = `${W}px`;
canvas.style.height = `${H}px`;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NoToneMapping;

const scene = new THREE.Scene();
scene.background = new THREE.Color(PAPER);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.3;
scene.add(new THREE.HemisphereLight("#ffffff", "#b4c0d4", 0.5));

// Picture pixels to the ground. One pixel across is 1/20 of a world unit, and
// one pixel down is the same on screen once the camera's tilt is allowed for.
const S = 5;
const EL = (35.264 * Math.PI) / 180;
const S2 = S / Math.sin(EL);
const R = Math.SQRT1_2;
const P = (x, y) => {
  const col = x / 100;
  const row = y / 100;
  return [(col * S + row * S2) * R, (-col * S + row * S2) * R];
};
const px = (l) => l / 20;
const pz = (l) => (l / 100) * S2;

const sun = new THREE.DirectionalLight("#ffffff", 2.9);
sun.position.set(-9.9, 15, 4.2).multiplyScalar(1.8);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
for (const [k, v] of Object.entries({ left: -150, right: 150, top: 150, bottom: -150, near: 1, far: 200 })) sun.shadow.camera[k] = v;
sun.shadow.radius = 6;
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.04;
scene.add(sun);

const shadowFloor = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), new THREE.ShadowMaterial({ opacity: 0.26 }));
shadowFloor.rotation.x = -Math.PI / 2;
shadowFloor.position.y = -1.6;
shadowFloor.receiveShadow = true;
scene.add(shadowFloor);

const matte = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.62, metalness: 0.02, ...extra });
// the board the whole map sits on, like a model on a plinth
const BOARD = cfg.board || { x0: 36, y0: 146, x1: W - 36, y1: H - 46 };
{
  const bw = BOARD.x1 - BOARD.x0;
  const bh = BOARD.y1 - BOARD.y0;
  const g = new THREE.Group();
  const [bx, bz] = P(BOARD.x0 + bw / 2, BOARD.y0 + bh / 2);
  g.position.set(bx, 0, bz);
  g.rotation.y = Math.PI / 4;
  const slab = new THREE.Mesh(new RoundedBoxGeometry(px(bw), 1.5, pz(bh), 5, 0.3), matte("#f3f6fb", { roughness: 0.9 }));
  slab.position.y = -0.75 + 0.0;
  slab.castShadow = false;
  slab.receiveShadow = true;
  g.add(slab);
  scene.add(g);
}

// faint drafting grid, one line per 100 picture pixels, on the board only
{
  const pts = [];
  for (let x = 100; x < BOARD.x1; x += 100) if (x > BOARD.x0) pts.push(new THREE.Vector3(P(x, BOARD.y0)[0], 0.02, P(x, BOARD.y0)[1]), new THREE.Vector3(P(x, BOARD.y1)[0], 0.02, P(x, BOARD.y1)[1]));
  for (let y = 200; y < BOARD.y1; y += 100) pts.push(new THREE.Vector3(P(BOARD.x0, y)[0], 0.02, P(BOARD.x0, y)[1]), new THREE.Vector3(P(BOARD.x1, y)[0], 0.02, P(BOARD.x1, y)[1]));
  scene.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: "#dde5ef" })));
}

const shade = (m) => {
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
};
const frame = (cx, cy, w, d, fn) => {
  const g = new THREE.Group();
  const [x, z] = P(cx, cy);
  g.position.set(x, 0, z);
  g.rotation.y = Math.PI / 4;
  fn(g, px(w), pz(d));
  scene.add(g);
};

// the same corner rounding the text layer assumes, sampled into points
function sample(points, r) {
  const out = [points[0]];
  for (let i = 1; i < points.length - 1; i += 1) {
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    const [x2, y2] = points[i + 1];
    const l1 = Math.hypot(x1 - x0, y1 - y0);
    const l2 = Math.hypot(x2 - x1, y2 - y1);
    const k = Math.min(r, l1 / 2, l2 / 2);
    const a = [x1 - ((x1 - x0) / l1) * k, y1 - ((y1 - y0) / l1) * k];
    const b = [x1 + ((x2 - x1) / l2) * k, y1 + ((y2 - y1) / l2) * k];
    for (let t = 0; t <= 1.0001; t += 1 / 14) {
      out.push([(1 - t) * (1 - t) * a[0] + 2 * (1 - t) * t * x1 + t * t * b[0], (1 - t) * (1 - t) * a[1] + 2 * (1 - t) * t * y1 + t * t * b[1]]);
    }
  }
  out.push(points[points.length - 1]);
  return out;
}
const world = (pts, y) => pts.map(([x, yy]) => new THREE.Vector3(P(x, yy)[0], y, P(x, yy)[1]));

function addTube(pts, color, radius, y, flat = 0.62) {
  const curve = new THREE.CatmullRomCurve3(world(pts, 0), false, "catmullrom", 0);
  const mesh = shade(new THREE.Mesh(new THREE.TubeGeometry(curve, pts.length * 3, radius, 14, false), matte(color)));
  mesh.scale.y = flat;
  mesh.position.y = y;
  scene.add(mesh);
}

const C_SLATE = "#5b6b86";
const C_INDIGO = "#4f46e5";
const C_TEAL = "#0d8b7d";
const dirs = { right: [1, 0], down: [0, 1], left: [-1, 0], up: [0, -1] };

for (const g of geo) {
  if (g.k === "zone") {
    const lift = g.raised ? 1.0 : 0.35;
    frame(g.x + g.w / 2, g.y + g.h / 2, g.w, g.h, (grp, w, d) => {
      const slab = shade(new THREE.Mesh(new RoundedBoxGeometry(w, lift, d, 4, 0.1), matte(g.fill, { roughness: 0.8 })));
      slab.position.y = lift / 2;
      grp.add(slab);
      if (!g.raised) {
        const edge = new THREE.Color(g.edge);
        const bar = (len, ox, oz, alongX) => {
          const n = g.dashed ? Math.floor(len / 0.95) : 1;
          for (let i = 0; i < n; i += 1) {
            const seg = g.dashed ? 0.55 : len;
            const off = g.dashed ? -len / 2 + (i + 0.5) * (len / n) : 0;
            const m = new THREE.Mesh(new THREE.BoxGeometry(alongX ? seg : 0.16, 0.06, alongX ? 0.16 : seg), new THREE.MeshStandardMaterial({ color: edge, roughness: 0.7 }));
            m.position.set(alongX ? off + ox : ox, lift + 0.03, alongX ? oz : off + oz);
            grp.add(m);
          }
        };
        bar(w - 0.6, 0, d / 2 - 0.3, true);
        bar(w - 0.6, 0, -d / 2 + 0.3, true);
        bar(d - 0.6, w / 2 - 0.3, 0, false);
        bar(d - 0.6, -w / 2 + 0.3, 0, false);
      }
    });
  }
}

for (const g of geo) {
  if (g.k === "dotted") {
    const pts = world(g.points, 0.12);
    const spheres = [];
    for (let i = 0; i < pts.length - 1; i += 1) {
      const len = pts[i].distanceTo(pts[i + 1]);
      for (let t = 0; t < len; t += 0.42) spheres.push(pts[i].clone().lerp(pts[i + 1], t / len));
    }
    const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(0.1, 10, 10), matte(g.color), spheres.length);
    spheres.forEach((v, i) => mesh.setMatrixAt(i, new THREE.Matrix4().makeTranslation(v.x, v.y, v.z)));
    scene.add(mesh);
  }
  if (g.k === "tick") addTube(sample(g.points, 0), g.color, 0.16, 0.16, 1);
}

for (const g of geo) {
  if (g.k === "track") addTube(sample(g.points, g.r), g.color, g.width * 0.036, 0.3);
  if (g.k === "arrow") {
    // a flat triangle lying on the track, so it reads as an arrow from every side
    const [dx, dy] = dirs[g.dir];
    const a = P(g.x, g.y);
    const b = P(g.x + dx, g.y + dy);
    const v = new THREE.Vector3(b[0] - a[0], 0, b[1] - a[1]).normalize();
    const tri = new THREE.Shape();
    tri.moveTo(0, 1.15);
    tri.lineTo(-0.95, -0.85);
    tri.lineTo(0.95, -0.85);
    tri.closePath();
    const geometry = new THREE.ExtrudeGeometry(tri, { depth: 0.42, bevelEnabled: true, bevelSize: 0.09, bevelThickness: 0.09, bevelSegments: 2 });
    geometry.rotateX(-Math.PI / 2);
    const head = shade(new THREE.Mesh(geometry, matte(g.color)));
    head.position.set(a[0], 0.28, a[1]);
    head.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, -1), v);
    scene.add(head);
  }
  if (g.k === "rail") {
    frame(g.x + g.w / 2, g.y + g.h / 2, g.w, g.h, (grp, w, d) => {
      const slab = shade(new THREE.Mesh(new RoundedBoxGeometry(w, 1.3, d, 5, 0.24), matte("#e6ecf5", { roughness: 0.55 })));
      slab.position.y = 0.65;
      grp.add(slab);
      const cap = shade(new THREE.Mesh(new RoundedBoxGeometry(0.7, 1.36, d - 0.04, 4, 0.2), matte(g.color)));
      cap.position.set(-w / 2 + 0.35, 0.68, 0);
      grp.add(cap);
    });
  }
}

for (const g of geo) {
  if (g.k !== "emblem") continue;
  const [x, z] = P(g.x, g.y);
  const grp = new THREE.Group();
  grp.position.set(x, 0.35, z);
  grp.rotation.y = Math.PI / 4;
  [[C_SLATE, 0], [C_INDIGO, 0.5], [C_TEAL, 1.0]].forEach(([c, h]) => {
    const t = shade(new THREE.Mesh(new RoundedBoxGeometry(2.2, 0.42, 2.2, 4, 0.14), matte(c, { roughness: 0.45 })));
    t.position.y = h + 0.25;
    grp.add(t);
  });
  scene.add(grp);
}

for (const g of geo) {
  if (g.k !== "station") continue;
  const [x, z] = P(g.x, g.y);
  const grp = new THREE.Group();
  grp.position.set(x, 0, z);
  const r = 1.55;
  const hgt = 2.2;
  const body = shade(
    new THREE.Mesh(
      new THREE.CylinderGeometry(r * (g.shape === "gem" ? 1.18 : 1), r * (g.shape === "gem" ? 1.18 : 1), hgt, g.shape === "gem" ? 4 : 64),
      g.dashed ? matte("#dfe6f0", { transparent: true, opacity: 0.7 }) : matte(g.color, { roughness: 0.5 }),
    ),
  );
  body.position.y = hgt / 2;
  if (g.shape === "gem") body.rotation.y = Math.PI / 4;
  grp.add(body);
  const cap = shade(new THREE.Mesh(new THREE.CylinderGeometry(r - 0.42, r - 0.42, 0.1, g.shape === "gem" ? 4 : 64), matte("#ffffff", { roughness: 0.4 })));
  cap.position.y = hgt + 0.03;
  if (g.shape === "gem") cap.rotation.y = Math.PI / 4;
  grp.add(cap);
  if (g.dashed) {
    // a dashed rim: short blocks around the top edge
    const n = 14;
    for (let i = 0; i < n; i += 1) {
      const a = (i / n) * Math.PI * 2;
      const blk = shade(new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.2, 0.72), matte(g.color, { roughness: 0.5 })));
      blk.position.set(Math.cos(a) * (r - 0.1), hgt + 0.05, Math.sin(a) * (r - 0.1));
      blk.rotation.y = -a;
      grp.add(blk);
    }
  }
  scene.add(grp);
}

// camera: orthographic, classic isometric tilt, with the picture's top-left at the origin
const camera = new THREE.OrthographicCamera(0, W / 20, 0, -H / 20, -400, 800);
const az = (45 * Math.PI) / 180;
camera.position.set(Math.cos(az) * Math.cos(EL) * 120, Math.sin(EL) * 120, Math.sin(az) * Math.cos(EL) * 120);
camera.lookAt(0, 0, 0);
renderer.render(scene, camera);

document.getElementById("text").innerHTML = svg;
window.__done = true;
