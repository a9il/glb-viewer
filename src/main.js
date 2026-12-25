import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Box3, Sphere, Vector3, Vector2, Matrix3, Raycaster, Mesh,
  InstancedMesh, BufferGeometry, BufferAttribute,
  Color, GridHelper, PMREMGenerator, AnimationMixer, PropertyBinding, LoadingManager,
  NeutralToneMapping, LoopRepeat, LoopOnce,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const $ = (id) => document.getElementById(id);
const canvas = $('view');
const MAX_PIXEL_RATIO = 2;   // beyond 2x, cost grows much faster than visible detail
const SLOW_FRAME_MS = 28;    // drop resolution while moving when frames take longer than this
const cores = navigator.hardwareConcurrency || 4;

/* ---------- status ---------- */

const status = (text) => { $('status').textContent = text; $('status').hidden = !text; };
function fail(text) { status(''); $('error-text').textContent = text; $('error').hidden = false; }
$('error-close').onclick = () => { $('error').hidden = true; };

/* ---------- renderer ---------- */

let renderer;
try {
  // Default powerPreference: do not force the power-hungry GPU on laptops.
  renderer = new WebGLRenderer({ canvas, antialias: true });
} catch {
  $('empty').hidden = true;
  fail('This browser could not start WebGL 2. Check that hardware acceleration is turned on.');
  throw new Error('WebGL 2 unavailable');
}
renderer.toneMapping = NeutralToneMapping; // keeps material colours close to what was authored
renderer.info.autoReset = true;

const scene = new Scene();
const camera = new PerspectiveCamera(40, 1, 0.01, 100);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.12;
controls.zoomToCursor = true;
controls.listenToKeyEvents(canvas);

let envTarget = null;
function buildEnvironment() {
  const pmrem = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  envTarget?.dispose();
  envTarget = pmrem.fromScene(room, 0.04);
  scene.environment = envTarget.texture;
  room.dispose();
  pmrem.dispose();
}
buildEnvironment();

/* ---------- on-demand render loop: idle costs nothing ---------- */

let raf = 0, lastTime = 0, smoothed = 16, lost = false, settleTimer = 0;
let motionScale = 1, settled = true, sizeDirty = true;
let model = null; // { root, source, mixer, action, clips, radius, reach, floor }
let playing = false;

function invalidate() { if (!raf && !lost) raf = requestAnimationFrame(frame); }

function applySize() {
  sizeDirty = false;
  const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
  const ratio = Math.min(devicePixelRatio || 1, MAX_PIXEL_RATIO) * (settled ? 1 : motionScale);
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function fitClipPlanes() {
  const r = model ? model.reach : 1; // covers every pose, so moving parts are never cut off
  const d = camera.position.length(); // the model is centred on the origin
  camera.near = Math.max(d - r * 1.1, r / 500);
  camera.far = d + r * 4; // room for the grid
  camera.updateProjectionMatrix();
}

function frame(time) {
  raf = 0;
  const delta = lastTime ? time - lastTime : 0;
  lastTime = time;
  const moved = controls.update();
  if (playing && model?.mixer) { model.mixer.update(Math.min(delta, 100) / 1000); showTime(); }

  if (delta > 0 && delta < 1000 && !settled) {
    smoothed += (delta - smoothed) * 0.2;
    if (smoothed > SLOW_FRAME_MS && motionScale > 0.5) {
      motionScale -= 0.25;
      smoothed = 16;
      sizeDirty = true;
    }
  }
  if (sizeDirty) applySize();
  fitClipPlanes();
  renderer.render(scene, camera);
  updateDrawCalls();

  if (moved || playing) invalidate();
  else { lastTime = 0; settle(); }
}

// Once movement stops, draw one last frame at full resolution.
function settle() {
  clearTimeout(settleTimer);
  if (settled) return;
  settleTimer = setTimeout(() => {
    settled = true;
    if (motionScale < 1) { sizeDirty = true; invalidate(); }
  }, 140);
}
function startMotion() {
  clearTimeout(settleTimer);
  if (settled) { settled = false; if (motionScale < 1) sizeDirty = true; }
}
// Only real input lowers the resolution. Leftover damping must not, or the view would stay blurry.
let held = false;
controls.addEventListener('start', () => { held = true; startMotion(); invalidate(); });
controls.addEventListener('end', () => { held = false; invalidate(); });
controls.addEventListener('change', () => { if (held) startMotion(); invalidate(); });
new ResizeObserver(() => { sizeDirty = true; invalidate(); }).observe(canvas);

canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); // required, or the browser never restores the context
  lost = true;
  cancelAnimationFrame(raf); raf = 0;
  status('Graphics were reset. Restoring…');
});
canvas.addEventListener('webglcontextrestored', () => {
  lost = false; // three.js re-uploads its own resources; render targets must be redrawn
  buildEnvironment();
  sizeDirty = true;
  status('');
  invalidate();
});

/* ---------- decoders, embedded in this file and unpacked on first use ---------- */

const assetNode = (name) => document.querySelector(`script[data-asset="${name}"]`);
const unpack = (node) => Uint8Array.from(atob(node.textContent.trim()), (c) => c.charCodeAt(0));
const embedded = new Map();
function embeddedURL(name) {
  if (!embedded.has(name)) {
    const node = assetNode(name);
    embedded.set(name, URL.createObjectURL(new Blob([unpack(node)])));
    node.remove();
  }
  return embedded.get(name);
}
const ASSETS = ['draco_wasm_wrapper.js', 'draco_decoder.wasm', 'basis_transcoder.js', 'basis_transcoder.wasm'];
let blockedFiles = 0;
const manager = new LoadingManager();
manager.setURLModifier((url) => {
  if (/^(blob|data):/i.test(url)) return url;
  if (url.startsWith('embedded/')) {
    const name = url.slice(9);
    if (ASSETS.includes(name)) return embeddedURL(name);
  }
  blockedFiles++; // the model points at a separate file; nothing is fetched
  return 'data:,';
});
const loader = new GLTFLoader(manager);
loader.setDRACOLoader(new DRACOLoader(manager).setDecoderPath('embedded/').setWorkerLimit(Math.min(cores, 6)));
loader.setKTX2Loader(new KTX2Loader(manager).setTranscoderPath('embedded/').setWorkerLimit(Math.min(cores, 4)).detectSupport(renderer));
MeshoptDecoder.useWorkers?.(Math.min(cores, 4));
loader.setMeshoptDecoder(MeshoptDecoder);

/* ---------- batching: many static parts, few draw calls ---------- */

// Large repeated parts become GPU instances; everything else sharing a material is
// merged. Both are core WebGL 2, unlike multi-draw, which Firefox does not offer.
const INSTANCE_MIN_VERTICES = 8192; // below this, copying is cheaper than an extra draw call
const MERGE_MAX_VERTICES = 1_000_000; // split huge merges so off-screen chunks can be skipped

function batchStatic(root, clips, target) {
  const animated = new Set();
  for (const clip of clips) for (const track of clip.tracks) {
    const node = PropertyBinding.findNode(root, PropertyBinding.parseTrackName(track.name).nodeName);
    if (node) animated.add(node);
  }
  const groups = new Map();
  const visit = (node, moving) => {
    moving ||= animated.has(node);
    for (const child of node.children) visit(child, moving);
    if (moving || !canBatch(node)) return;
    const g = node.geometry;
    const key = [node.material.uuid, !!g.index, node.renderOrder,
      ...Object.keys(g.attributes).sort().map((n) => {
        const a = g.attributes[n];
        return `${n}:${a.itemSize}:${a.normalized}:${a.array.constructor.name}`;
      })].join('|');
    if (!groups.has(key)) groups.set(key, new Map());
    const byGeometry = groups.get(key);
    if (!byGeometry.has(g)) byGeometry.set(g, []);
    byGeometry.get(g).push(node);
  };
  visit(root, false);

  const add = (mesh, sources) => {
    mesh.matrixAutoUpdate = false;
    target.add(mesh);
    for (const m of sources) m.removeFromParent();
  };
  for (const byGeometry of groups.values()) {
    let pending = [], vertices = 0;
    const flush = () => {
      if (pending.length > 1) add(new Mesh(mergeParts(pending), pending[0].material), pending);
      pending = []; vertices = 0;
    };
    for (const [geometry, users] of byGeometry) {
      const count = geometry.attributes.position.count;
      if (users.length > 1 && users.length * count >= INSTANCE_MIN_VERTICES) {
        const mesh = new InstancedMesh(geometry, users[0].material, users.length);
        users.forEach((m, i) => mesh.setMatrixAt(i, m.matrixWorld));
        add(mesh, users);
      } else for (const m of users) {
        if (vertices + count > MERGE_MAX_VERTICES) flush();
        pending.push(m); vertices += count;
      }
    }
    flush();
  }
  prune(root, animated);
}
const canBatch = (o) => o.isMesh && !o.isSkinnedMesh && !o.isInstancedMesh && !o.children.length &&
  !Array.isArray(o.material) && !o.material.transparent && !(o.material.transmission > 0) &&
  !Object.keys(o.geometry.morphAttributes).length && o.matrixWorld.determinant() > 0;

function mergeParts(meshes) {
  const first = meshes[0].geometry, merged = new BufferGeometry();
  const total = meshes.reduce((n, m) => n + m.geometry.attributes.position.count, 0);
  const v = new Vector3(), normalMatrix = new Matrix3();
  for (const name of Object.keys(first.attributes)) {
    const { itemSize, normalized, array } = first.attributes[name];
    const spatial = name === 'position' || name === 'normal' || name === 'tangent';
    const out = new BufferAttribute(new (spatial ? Float32Array : array.constructor)(total * itemSize), itemSize, !spatial && normalized);
    let at = 0;
    for (const m of meshes) {
      const src = m.geometry.attributes[name];
      if (name === 'normal') normalMatrix.getNormalMatrix(m.matrixWorld);
      if (!spatial && !src.isInterleavedBufferAttribute) out.array.set(src.array.subarray(0, src.count * itemSize), at * itemSize);
      else for (let i = 0; i < src.count; i++) {
        if (spatial) {
          v.fromBufferAttribute(src, i);
          if (name === 'position') v.applyMatrix4(m.matrixWorld);
          else if (name === 'normal') v.applyNormalMatrix(normalMatrix);
          else v.transformDirection(m.matrixWorld);
          out.setXYZ(at + i, v.x, v.y, v.z);
          if (itemSize === 4) out.setW(at + i, src.getW(i));
        } else for (let c = 0; c < itemSize; c++) out.setComponent(at + i, c, src.getComponent(i, c));
      }
      at += src.count;
    }
    merged.setAttribute(name, out);
  }
  if (first.index) {
    const length = meshes.reduce((n, m) => n + m.geometry.index.count, 0);
    const index = new (total > 65535 ? Uint32Array : Uint16Array)(length);
    let at = 0, base = 0;
    for (const m of meshes) {
      const src = m.geometry.index;
      for (let i = 0; i < src.count; i++) index[at++] = base + src.getX(i);
      base += m.geometry.attributes.position.count;
    }
    merged.setIndex(new BufferAttribute(index, 1));
  }
  return merged;
}

// Drop nodes left empty, so large assemblies do not walk thousands of them each frame.
function prune(node, keep) {
  for (const child of [...node.children]) prune(child, keep);
  if (!node.children.length && node.parent && !keep.has(node) && (node.type === 'Object3D' || node.type === 'Group')) node.removeFromParent();
}

/* ---------- loading ---------- */

const paint = () => new Promise((r) => { const t = setTimeout(r, 100); requestAnimationFrame(() => { clearTimeout(t); setTimeout(r); }); });
let loadId = 0;

function checkHeader(buffer, name) {
  if (buffer.byteLength < 20) throw new Error('The file is empty or cut short.');
  const head = new DataView(buffer);
  if (head.getUint32(0, true) !== 0x46546c67) {
    if (/\.gltf$/i.test(name)) return;
    throw new Error('This is not a GLB file.');
  }
  if (head.getUint32(4, true) !== 2) throw new Error('This GLB uses an old format version. Export it again as glTF 2.0.');
  if (head.getUint32(8, true) > buffer.byteLength) throw new Error('The file is cut short. Copy or export it again.');
}

async function open(file) {
  if (!file) return;
  const id = ++loadId;
  const stale = () => id !== loadId;
  $('error').hidden = true;
  blockedFiles = 0;
  let root = null;
  try {
    const started = performance.now();
    status('Reading file…');
    const buffer = await file.arrayBuffer();
    if (stale()) return;
    checkHeader(buffer, file.name);
    status('Decoding model…');
    await paint();
    const gltf = await loader.parseAsync(buffer, '');
    root = gltf.scene || gltf.scenes[0];
    if (stale()) return void release(root);
    if (!root) throw new Error('The file contains no scene.');
    status('Preparing graphics…');
    await paint();
    if (stale()) return void release(root);
    await show(root, gltf.animations, file, started, stale);
    if (stale()) return;
    status('');
    if (gltf.parser.json.extensionsUsed?.includes('KHR_animation_pointer')) fail('Some animation in this file (materials, lights or cameras) uses KHR_animation_pointer, which this viewer does not play. Movement, bones and morphs still work.');
    if (blockedFiles) fail('This model refers to separate files, which were not loaded. Export it as a single GLB to include everything.');
  } catch (error) {
    if (root && model?.source !== root) release(root);
    if (stale()) return;
    console.error(error);
    fail(blockedFiles
      ? 'This model needs separate files that are not inside it. Export it as a single GLB.'
      : `Could not open ${file.name}. ${error.message || 'The file may be damaged.'}`);
  }
}

async function show(source, clips, file, started, stale) {
  const holder = new Group();
  holder.add(source);
  holder.updateMatrixWorld(true);
  const box = new Box3().setFromObject(source);
  if (box.isEmpty()) throw new Error('It contains nothing to display.');
  const size = box.getSize(new Vector3());
  const sphere = box.getBoundingSphere(new Sphere());
  // Centre on the origin first: far-away coordinates lose precision on the GPU.
  source.position.sub(sphere.center);
  holder.updateMatrixWorld(true);

  const stats = measure(source);
  source.traverse((o) => { if (o.isSkinnedMesh || o.morphTargetInfluences) o.frustumCulled = false; }); // their bounds are only right at rest
  if (!(__TEST__ && window.__nobatch)) batchStatic(source, clips, holder);

  // Compile shaders and upload textures before the swap, so the first frame does not stall.
  holder.visible = true;
  const staging = new Scene();
  staging.environment = scene.environment;
  staging.add(holder);
  await renderer.compileAsync(staging, camera);
  for (const texture of texturesOf(holder)) {
    if (stale()) return void release(holder);
    renderer.initTexture(texture);
    await new Promise((r) => setTimeout(r));
  }
  if (stale()) return void release(holder);

  if (model) { scene.remove(model.root); release(model.root); model.mixer?.stopAllAction(); model.mixer?.uncacheRoot(model.source); }
  const mixer = clips.length ? new AnimationMixer(source) : null;
  model = { root: holder, source, mixer, clips, action: null, radius: Math.max(sphere.radius, 1e-6), reach: Math.max(animatedReach(source, mixer, clips), sphere.radius, 1e-6), floor: -size.y / 2 };
  scene.add(holder);
  motionScale = 1; smoothed = 16; settled = true; sizeDirty = true;
  setWireframe(false);
  buildGrid();
  setupAnimation();
  setView('iso');

  $('empty').hidden = true;
  $('info').hidden = false;
  $('bar').hidden = false;
  $('name').textContent = file.name;
  document.title = `${file.name} – GLB viewer`;
  $('s-size').textContent = dimensions(size);
  $('s-tris').textContent = stats.triangles.toLocaleString();
  $('s-parts').textContent = stats.parts.toLocaleString();
  $('s-anim').hidden = $('t-anim').hidden = !clips.length;
  $('s-anim').textContent = `${clips.length} ${clips.length === 1 ? 'clip' : 'clips'}${stats.bones ? `, ${stats.bones} bones` : ''}`;
  $('s-mem').textContent = `about ${bytes(stats.memory)}`;
  $('s-file').textContent = bytes(file.size);
  $('s-load').textContent = `${((performance.now() - started) / 1000).toFixed(1)} s`;
  invalidate();
}

function texturesOf(root) {
  const set = new Set();
  root.traverse((o) => {
    for (const m of [o.material].flat()) if (m) for (const v of Object.values(m)) if (v?.isTexture) set.add(v);
  });
  return set;
}

function measure(root) {
  let triangles = 0, parts = 0, memory = 0;
  const seen = new Set(), bones = new Set();
  root.traverse((o) => {
    o.skeleton?.bones.forEach((b) => bones.add(b));
    if (!o.geometry) return;
    parts++;
    const g = o.geometry;
    if (o.isMesh) triangles += (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : 1);
    for (const a of [g.index, ...Object.values(g.attributes)]) {
      const array = a && (a.isInterleavedBufferAttribute ? a.data.array : a.array);
      if (array && !seen.has(array)) { seen.add(array); memory += array.byteLength; }
    }
  });
  for (const t of texturesOf(root)) {
    if (seen.has(t.source)) continue;
    seen.add(t.source);
    if (t.isCompressedTexture) for (const m of t.mipmaps) memory += m.data?.byteLength || 0;
    else memory += (t.image?.width || 0) * (t.image?.height || 0) * 4 * 1.33;
  }
  return { triangles: Math.round(triangles), parts, memory, bones: bones.size };
}

// Free GPU memory straight away rather than waiting for garbage collection.
function release(root) {
  if (!root) return;
  const textures = texturesOf(root);
  root.traverse((o) => {
    o.geometry?.dispose();
    if (o.isInstancedMesh) o.dispose();
    o.skeleton?.dispose();
    for (const m of [o.material].flat()) m?.dispose();
  });
  for (const t of textures) { t.dispose(); t.image?.close?.(); }
}

/* ---------- view ---------- */

const VIEWS = { iso: [1, 0.7, 1], front: [0, 0, 1], right: [1, 0, 0], top: [0, 1, 0] };
function setView(name) {
  if (!model) return;
  const half = Math.min(camera.fov / 2 * Math.PI / 180, Math.atan(Math.tan(camera.fov / 2 * Math.PI / 180) * (canvas.clientWidth / canvas.clientHeight)));
  controls.target.set(0, 0, 0);
  camera.position.set(...VIEWS[name]).normalize().multiplyScalar(model.radius / Math.sin(half) * 1.15);
  controls.minDistance = model.radius / 200;
  controls.maxDistance = model.radius * 40;
  controls.update();
  invalidate();
}

let grid = null;
function buildGrid() {
  if (grid) { scene.remove(grid); grid.dispose(); grid = null; }
  if (model && $('grid').getAttribute('aria-pressed') === 'true') {
    const raw = model.radius / 5, power = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 5, 10].find((n) => n * power >= raw) * power;
    const line = new Color(getComputedStyle(document.documentElement).getPropertyValue('--grid').trim());
    grid = new GridHelper(step * 20, 20, line, line);
    grid.position.y = model.floor - model.radius * 0.002;
    scene.add(grid);
  }
  invalidate();
}

function applyTheme() {
  scene.background = new Color(getComputedStyle(document.documentElement).getPropertyValue('--stage').trim());
  buildGrid();
}

function setWireframe(on) {
  $('wire').setAttribute('aria-pressed', on);
  model?.root.traverse((o) => { for (const m of [o.material].flat()) if (m && 'wireframe' in m) m.wireframe = on; });
  invalidate();
}

// Double-click a point to orbit around it.
const raycaster = new Raycaster();
canvas.addEventListener('dblclick', (e) => {
  if (!model) return;
  const r = canvas.getBoundingClientRect();
  model.root.traverse((o) => { if (o.isSkinnedMesh) { o.computeBoundingSphere(); o.computeBoundingBox(); } }); // match the current pose
  raycaster.setFromCamera(new Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera);
  const hit = raycaster.intersectObject(model.root, true)[0];
  if (hit) { controls.target.copy(hit.point); controls.update(); invalidate(); }
});

/* ---------- animation ---------- */

// glTF animation: node movement, skinning and morph targets, with step, linear and cubic keys.
const FADE = 0.25; // seconds to blend between clips while playing
const looping = () => $('loop').getAttribute('aria-pressed') === 'true';

function setupAnimation() {
  const has = model.clips.length > 0;
  $('anim').hidden = !has;
  $('clip').replaceChildren(...model.clips.map((c, i) => new Option(c.name || `Animation ${i + 1}`, i)));
  if (!has) return setPlaying(false);
  model.mixer.timeScale = +$('speed').value;
  model.mixer.addEventListener('finished', () => setPlaying(false)); // only fires when not looping
  chooseClip(0);
  setPlaying(!matchMedia('(prefers-reduced-motion: reduce)').matches);
}
function chooseClip(i) {
  const next = model.mixer.clipAction(model.clips[i]), last = model.action;
  if (next === last) return;
  $('clip').value = i;
  if (playing && last) { last.fadeOut(FADE); next.reset().setEffectiveWeight(1).fadeIn(FADE).play(); }
  else { model.mixer.stopAllAction(); next.reset().stopFading().setEffectiveWeight(1).play(); }
  model.action = next;
  applyLoop();
  $('seek').max = next.getClip().duration;
  model.mixer.update(0);
  showTime();
  invalidate();
}
function applyLoop() {
  if (!model?.action) return;
  model.action.setLoop(looping() ? LoopRepeat : LoopOnce, looping() ? Infinity : 1);
  model.action.clampWhenFinished = true;
}
function seek(time) {
  const { action, mixer } = model, end = action.getClip().duration;
  mixer.stopAllAction(); // also ends any blend in progress
  action.reset().stopFading().setEffectiveWeight(1).play();
  action.time = Math.min(Math.max(time, 0), end);
  mixer.update(0);
  showTime();
  invalidate();
}
let shownTime = '';
function showTime() {
  const { time } = model.action, end = model.action.getClip().duration;
  $('seek').value = time;
  const text = `${time.toFixed(2)} / ${end.toFixed(2)} s`;
  if (text !== shownTime) $('time').textContent = shownTime = text;
}
function setPlaying(on) {
  playing = on && !!model?.mixer;
  if (playing && !looping() && model.action.time >= model.action.getClip().duration) seek(0);
  if (playing) model.action.paused = false;
  $('play').textContent = playing ? 'Pause' : 'Play';
  if (playing) startMotion();
  lastTime = 0;
  invalidate();
}

// Furthest distance from the centre in any pose, sampled within a fixed vertex budget.
function animatedReach(source, mixer, clips) {
  if (!mixer) return 0;
  const skinned = []; let vertices = 1, reach = 0;
  source.traverse((o) => { if (o.isSkinnedMesh) { skinned.push(o); vertices += o.geometry.attributes.position.count; } });
  const steps = Math.min(12, Math.floor(3e6 / vertices / clips.length));
  const box = new Box3(), corner = new Vector3();
  for (const clip of clips) {
    const action = mixer.clipAction(clip).play();
    for (let i = 0; i < Math.max(steps, 1); i++) {
      action.time = clip.duration * i / Math.max(steps, 1);
      mixer.update(0);
      source.updateMatrixWorld(true);
      if (steps) for (const o of skinned) { o.skeleton.update(); o.computeBoundingBox(); }
      box.setFromObject(source);
      corner.set(Math.max(-box.min.x, box.max.x), Math.max(-box.min.y, box.max.y), Math.max(-box.min.z, box.max.z));
      if (Number.isFinite(corner.x)) reach = Math.max(reach, corner.length());
    }
    action.stop();
  }
  source.updateMatrixWorld(true);
  for (const o of skinned) { o.skeleton.update(); o.boundingBox = null; o.boundingSphere = null; }
  return steps ? reach : reach * 2; // too heavy to sample every pose: allow generous room instead
}

/* ---------- interface ---------- */

const bytes = (n) => n >= 1e9 ? `${(n / 1e9).toFixed(2)} GB` : n >= 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`;
// glTF units are metres; pick one unit for all three sides.
function dimensions({ x, y, z }) {
  const most = Math.max(x, y, z);
  const [scale, unit] = most >= 1 ? [1, 'm'] : most >= 0.1 ? [100, 'cm'] : [1000, 'mm'];
  return `${[x, y, z].map((n) => +(n * scale).toPrecision(4)).join(' × ')} ${unit}`;
}
let shownCalls = -1;
function updateDrawCalls() {
  const calls = renderer.info.render.calls;
  if (calls !== shownCalls) { shownCalls = calls; $('s-calls').textContent = calls.toLocaleString(); }
}

const pick = () => $('file').click();
$('open').onclick = pick;
$('open-first').onclick = pick;
// The sample is part of this page, so it also works offline.
$('sample').onclick = $('open-sample').onclick = () => open(new File([unpack(assetNode('dinosaur.glb'))], 'dinosaur.glb'));
$('file').onchange = (e) => { open(e.target.files[0]); e.target.value = ''; };
for (const b of document.querySelectorAll('[data-view]')) b.onclick = () => setView(b.dataset.view);
$('wire').onclick = () => setWireframe($('wire').getAttribute('aria-pressed') !== 'true');
$('grid').onclick = () => { $('grid').setAttribute('aria-pressed', $('grid').getAttribute('aria-pressed') !== 'true'); buildGrid(); };
const dark = matchMedia('(prefers-color-scheme: dark)');
$('theme').onclick = () => {
  const root = document.documentElement;
  const isDark = root.dataset.theme ? root.dataset.theme === 'dark' : dark.matches;
  root.dataset.theme = isDark ? 'light' : 'dark';
  applyTheme();
};
dark.addEventListener('change', applyTheme);
$('play').onclick = () => setPlaying(!playing);
$('clip').onchange = (e) => chooseClip(+e.target.value);
$('seek').oninput = (e) => { setPlaying(false); seek(+e.target.value); };
$('speed').onchange = (e) => { if (model?.mixer) model.mixer.timeScale = +e.target.value; };
$('loop').onclick = () => { $('loop').setAttribute('aria-pressed', !looping()); applyLoop(); };

addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest('select')) return;
  const button = { o: 'open', f: 'fit', 1: 'v-front', 2: 'v-right', 3: 'v-top', w: 'wire', g: 'grid', b: 'theme' }[e.key.toLowerCase()];
  if (button && (model || button === 'open')) $(button).click();
  else if (!model?.mixer) return;
  else if (e.key === ',' || e.key === '.') { setPlaying(false); seek(model.action.time + (e.key === '.' ? 1 : -1) / 30); }
  else if (e.key === '[' || e.key === ']') { const n = model.clips.length; chooseClip((+$('clip').value + (e.key === ']' ? 1 : n - 1)) % n); }
  else if (e.key.toLowerCase() === 'l') $('loop').click();
  else if (e.key === ' ' && !e.target.closest('button') ) { e.preventDefault(); setPlaying(!playing); }
});

let dragDepth = 0;
const dragging = (on) => document.body.classList.toggle('dragging', on);
addEventListener('dragenter', (e) => { e.preventDefault(); dragDepth++; dragging(true); });
addEventListener('dragleave', () => { if (--dragDepth <= 0) { dragDepth = 0; dragging(false); } });
addEventListener('dragover', (e) => e.preventDefault());
addEventListener('drop', (e) => { e.preventDefault(); dragDepth = 0; dragging(false); open(e.dataTransfer.files[0]); });

applyTheme();
if (innerWidth <= 640) document.querySelector('#info details').open = false;

if (__TEST__) window.__t = {
  get model() { return model; }, renderer, scene, camera, controls, frames: () => renderer.info.render.frame,
  MeshoptDecoder, loader, get motionScale() { return motionScale; },
  time(n) { // synchronous frames, with a 1-pixel read so the GPU really finishes
    const gl = renderer.getContext(), px = new Uint8Array(4), t = performance.now(); let cpu = 0;
    for (let i = 0; i < n; i++) { camera.position.applyAxisAngle(new Vector3(0, 1, 0), 0.02); camera.lookAt(0, 0, 0);
      const c = performance.now(); renderer.render(scene, camera); cpu += performance.now() - c; gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
    return { frame: (performance.now() - t) / n, cpu: cpu / n };
  },
};
