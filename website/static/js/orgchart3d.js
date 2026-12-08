// 3D-модель оргструктуры на /about (Three.js).
// Данные берутся из обычного списка .orgchart в шаблоне — он же остаётся запасным вариантом,
// если WebGL недоступен. Модуль выполняется браузером один раз, поэтому после AJAX-перехода
// шаблон сам вызывает window.initOrgchart3d().
import * as THREE from 'https://esm.sh/three@0.170.0';
import { OrbitControls } from 'https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js';

const ACCENT = 0x3b82f6;
const CYAN = 0x22d3ee;
const LEVEL_RADIUS = [0, 6, 9.5, 12];
const LEVEL_STEP = 2.6;
const NODE_HEIGHT = 1.05;

function readTree(li) {
  const label = li.querySelector(':scope > .orgchart-node').textContent.trim();
  const sub = li.querySelector(':scope > ul');
  const children = sub ? [...sub.querySelectorAll(':scope > li')].map(readTree) : [];
  return { label, children };
}

// Радиальная раскладка: каждому поддереву достаётся сектор по числу его «листьев»,
// уровни расходятся кольцами всё шире и спускаются вниз.
function layout(node, depth = 0, from = 0, to = Math.PI * 2, out = []) {
  node.leaves = node.children.length ? node.children.reduce((s, c) => s + countLeaves(c), 0) : 1;
  const angle = (from + to) / 2;
  const r = LEVEL_RADIUS[Math.min(depth, LEVEL_RADIUS.length - 1)];
  node.pos = new THREE.Vector3(Math.cos(angle) * r, 3.4 - depth * LEVEL_STEP, Math.sin(angle) * r);
  node.depth = depth;
  out.push(node);
  let cursor = from;
  node.children.forEach((child) => {
    const span = (to - from) * (countLeaves(child) / node.leaves);
    child.parent = node;
    layout(child, depth + 1, cursor, cursor + span, out);
    cursor += span;
  });
  return out;
}
function countLeaves(n) {
  return n.children.length ? n.children.reduce((s, c) => s + countLeaves(c), 0) : 1;
}

function wrap(ctx, text, maxWidth) {
  const words = text.split(' ');
  const lines = [];
  let line = '';
  words.forEach((w) => {
    const test = line ? line + ' ' + w : w;
    if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = w; } else line = test;
  });
  lines.push(line);
  return lines;
}

// Карточка узла — картинка на canvas в стиле сайта; спрайт всегда смотрит в камеру,
// поэтому подписи читаются при любом повороте модели.
function makeCard(label, isRoot, highlighted) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2) * 2;
  const font = `${isRoot ? 700 : 500} ${15 * dpr}px Manrope, system-ui, sans-serif`;
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  ctx.font = font;
  const lines = wrap(ctx, label, 230 * dpr);
  const textW = Math.max(...lines.map((l) => ctx.measureText(l).width));
  const padX = 18 * dpr, padY = 12 * dpr, lineH = 20 * dpr;
  canvas.width = Math.ceil(textW + padX * 2);
  canvas.height = Math.ceil(lines.length * lineH + padY * 2);

  ctx.fillStyle = highlighted ? '#14141a' : '#0e0e11';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const bw = (isRoot ? 2 : 1) * dpr;
  if (isRoot || highlighted) {
    const g = ctx.createLinearGradient(0, 0, canvas.width, 0);
    g.addColorStop(0, '#3B82F6');
    g.addColorStop(1, '#22D3EE');
    ctx.strokeStyle = g;
  } else {
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
  }
  ctx.lineWidth = bw;
  ctx.strokeRect(bw / 2, bw / 2, canvas.width - bw, canvas.height - bw);

  ctx.font = font;
  ctx.fillStyle = '#ffffff';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  lines.forEach((l, i) => ctx.fillText(l, canvas.width / 2, padY + lineH * (i + 0.5)));

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return { tex, aspect: canvas.width / canvas.height, lines: lines.length };
}

// Соединительная линия «уголком», как на обычной схеме: вниз от начальника,
// по горизонтали к подчинённому, вниз к нему.
function elbowPoints(a, b) {
  const midY = (a.y + b.y) / 2;
  return [a.clone(), new THREE.Vector3(a.x, midY, a.z), new THREE.Vector3(b.x, midY, b.z), b.clone()];
}

function init() {
  const host = document.getElementById('orgchart-3d');
  const source = document.querySelector('.orgchart > ul > li');
  if (!host || !source || host.dataset.ready) return;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (e) {
    return; // нет WebGL — остаётся обычная схема
  }
  host.dataset.ready = '1';
  document.querySelector('.orgchart').classList.add('orgchart--replaced');
  host.classList.remove('hidden');

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canvasBox = host.querySelector('[data-canvas]');
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  canvasBox.appendChild(renderer.domElement);
  // setSize(..., false) не трогает CSS-размер canvas, а буфер на экранах с плотностью 2–3
  // (телефоны) в 2–3 раза больше контейнера — без этого видна только левая верхняя часть.
  renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x050507, 22, 46);
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 200);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.enableZoom = true;
  controls.zoomSpeed = 0.9;
  // Сдвиг правой кнопкой мыши (или двумя пальцами) — чтобы рассмотреть приближенный край схемы.
  controls.enablePan = true;
  controls.screenSpacePanning = true;
  // Обычное колесо мыши прокручивает страницу, а не модель: до OrbitControls (он слушает сам
  // canvas) доходит только Ctrl+колесо — так же браузер присылает щипок на тачпаде.
  canvasBox.addEventListener('wheel', (e) => {
    if (!e.ctrlKey && !e.metaKey) e.stopPropagation();
    else zoomGoal = null;
  }, { capture: true });
  controls.autoRotate = !reduceMotion;
  controls.autoRotateSpeed = 0.7;
  controls.minPolarAngle = Math.PI * 0.22;
  controls.maxPolarAngle = Math.PI * 0.62;
  const HOME_TARGET = new THREE.Vector3(0, -0.6, 0);
  controls.target.copy(HOME_TARGET);
  // Вертикальный свайп на телефоне прокручивает страницу, горизонтальный — вращает модель.
  renderer.domElement.style.touchAction = 'pan-y';

  const model = new THREE.Group();
  scene.add(model);

  const tree = readTree(source);
  const nodes = layout(tree);

  // Свет: мягкий общий, «ключевой» сверху-спереди и два цветных контровых —
  // они окрашивают торцы блоков в фирменные синий и голубой.
  scene.add(new THREE.AmbientLight(0xffffff, 0.55));
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(4, 10, 8);
  scene.add(key);
  const rimBlue = new THREE.PointLight(ACCENT, 60, 30, 1.6);
  rimBlue.position.set(-9, 2, -6);
  scene.add(rimBlue);
  const rimCyan = new THREE.PointLight(CYAN, 45, 30, 1.6);
  rimCyan.position.set(9, -1, 6);
  scene.add(rimCyan);

  // Узлы — объёмные блоки: торцы из «металла», лицевая и задняя грани с текстом,
  // светящиеся рёбра. Блок медленно доворачивается к зрителю с запаздыванием,
  // поэтому при вращении видны его боковые грани и толщина.
  const cards = [];
  const bodies = [];
  const dotGeo = new THREE.SphereGeometry(0.09, 16, 16);
  nodes.forEach((n, i) => {
    const isRoot = n.depth === 0;
    const normal = makeCard(n.label, isRoot, false);
    n.cards = { normal, hover: makeCard(n.label, isRoot, true) };
    const h = NODE_HEIGHT * (isRoot ? 1.15 : 1) * (normal.lines > 1 ? 1.45 : 1);
    const w = h * normal.aspect;
    const d = isRoot ? 0.5 : 0.34;

    const side = new THREE.MeshStandardMaterial({ color: 0x1a1d29, metalness: 0.65, roughness: 0.35 });
    const face = new THREE.MeshBasicMaterial({ map: normal.tex });
    const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [side, side, side, side, face, face]);
    body.userData.node = n;
    body.userData.face = face;

    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(body.geometry),
      new THREE.LineBasicMaterial({ color: isRoot ? CYAN : 0x8ab4ff, transparent: true, opacity: isRoot ? 0.9 : 0.35 })
    );
    body.userData.edges = edges;

    const card = new THREE.Group();
    card.add(body, edges);
    card.position.copy(n.pos);
    card.userData = { node: n, body, phase: i * 0.9, lift: 0 };
    model.add(card);
    cards.push(card);
    bodies.push(body);

    const dot = new THREE.Mesh(dotGeo, new THREE.MeshBasicMaterial({ color: isRoot ? CYAN : ACCENT }));
    dot.position.copy(n.pos).add(new THREE.Vector3(0, -h / 2 - 0.12, 0));
    model.add(dot);
    n.anchorBottom = dot.position.clone();
    n.anchorTop = n.pos.clone().add(new THREE.Vector3(0, h / 2, 0));
    n.size = { w, h };
  });

  // Связи и бегущие по ним импульсы.
  const lineMat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.22 });
  const pulses = [];
  const pulseGeo = new THREE.SphereGeometry(0.06, 12, 12);
  nodes.forEach((n) => {
    if (!n.parent) return;
    const pts = elbowPoints(n.parent.anchorBottom, n.anchorTop);
    model.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), lineMat));
    const curve = new THREE.CurvePath();
    for (let i = 0; i < pts.length - 1; i++) curve.add(new THREE.LineCurve3(pts[i], pts[i + 1]));
    const pulse = new THREE.Mesh(pulseGeo, new THREE.MeshBasicMaterial({ color: CYAN, transparent: true }));
    pulse.userData = { curve, offset: Math.random() };
    model.add(pulse);
    pulses.push(pulse);
  });

  // «Пол»: концентрические кольца под моделью задают глубину.
  const lowest = Math.min(...nodes.map((n) => n.pos.y)) - 1.1;
  [3, 6.5, 10, 13].forEach((r, i) => {
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(r - 0.015, r + 0.015, 128),
      new THREE.MeshBasicMaterial({ color: i % 2 ? CYAN : ACCENT, transparent: true, opacity: 0.18 - i * 0.03, side: THREE.DoubleSide })
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = lowest;
    model.add(ring);
  });
  const grid = new THREE.PolarGridHelper(13, 12, 4, 64, 0x172033, 0x0f1420);
  grid.position.y = lowest - 0.01;
  model.add(grid);

  // Мягкие тени-пятна на полу под каждым блоком: чем выше блок, тем тень шире и бледнее.
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = shadowCanvas.height = 128;
  const sctx = shadowCanvas.getContext('2d');
  const sg = sctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  sg.addColorStop(0, 'rgba(59,130,246,0.55)');
  sg.addColorStop(1, 'rgba(59,130,246,0)');
  sctx.fillStyle = sg;
  sctx.fillRect(0, 0, 128, 128);
  const shadowTex = new THREE.CanvasTexture(shadowCanvas);
  nodes.forEach((n) => {
    const height = n.pos.y - lowest;
    const shadow = new THREE.Mesh(
      new THREE.PlaneGeometry(n.size.w * 1.1 + height * 0.25, 1.4 + height * 0.2),
      new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, opacity: Math.max(0.15, 0.6 - height * 0.05) })
    );
    shadow.rotation.x = -Math.PI / 2;
    shadow.position.set(n.pos.x, lowest + 0.01, n.pos.z);
    model.add(shadow);
    n.shadow = shadow;
  });

  // Камера: отодвигаем так, чтобы модель целиком влезала и в узкий экран.
  let cameraPlaced = false;
  let baseDistance = 20;
  let zoomGoal = null; // плавное приближение кнопками
  function zoomBy(factor) {
    const current = zoomGoal ?? camera.position.distanceTo(controls.target);
    zoomGoal = THREE.MathUtils.clamp(current * factor, controls.minDistance, controls.maxDistance);
  }
  host.querySelectorAll('[data-zoom]').forEach((btn) => btn.addEventListener('click', () => {
    const kind = btn.getAttribute('data-zoom');
    if (kind === 'in') zoomBy(0.75);
    else if (kind === 'out') zoomBy(1 / 0.75);
    else {
      // Сбрасываем сдвиг, сохраняя угол обзора, и возвращаем исходное расстояние.
      const offset = camera.position.clone().sub(controls.target);
      controls.target.copy(HOME_TARGET);
      camera.position.copy(HOME_TARGET).add(offset);
      zoomGoal = baseDistance;
      controls.autoRotate = !reduceMotion;
    }
  }));
  function resize() {
    const w = canvasBox.clientWidth, h = canvasBox.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // Вертикально модели нужно меньше места, чем по ширине (она шире, чем выше).
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * camera.aspect);
    // На вертикальном экране (телефон) целиком по ширине модель получается мелкой —
    // подпускаем камеру ближе: крайние блоки чуть обрезаны, их видно при повороте.
    const halfWidth = camera.aspect < 1 ? 10 : 15;
    const fitDist = Math.max(7.4 / Math.tan(vFov / 2), halfWidth / Math.tan(hFov / 2));
    // При смене размера окна сохраняем приближение, которое выбрал зритель.
    const zoomRatio = cameraPlaced ? camera.position.distanceTo(controls.target) / baseDistance : 1;
    const dist = fitDist * zoomRatio;
    // Первый раз ставим камеру спереди и чуть сверху, дальше сохраняем угол, который выбрал зритель.
    const dir = cameraPlaced
      ? camera.position.clone().sub(controls.target).normalize()
      : new THREE.Vector3(0, 0.3, 1).normalize();
    cameraPlaced = true;
    camera.position.copy(controls.target).add(dir.multiplyScalar(dist));
    baseDistance = fitDist;
    zoomGoal = null;
    controls.minDistance = fitDist * 0.3;
    controls.maxDistance = fitDist * 1.5;
    camera.far = fitDist * 4;
    scene.fog.near = fitDist * 0.9;
    scene.fog.far = fitDist * 2.1;
    camera.updateProjectionMatrix();
  }
  resize();
  const ro = new ResizeObserver(resize);
  ro.observe(canvasBox);

  // Наведение: подсвечиваем карточку и тормозим вращение, чтобы её можно было прочитать.
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2(9, 9);
  let hovered = null;
  const pointerTilt = new THREE.Vector2();
  renderer.domElement.addEventListener('pointermove', (e) => {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.set(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    // Наклон наведённого блока — от положения курсора относительно его центра на экране.
    if (hovered) {
      const c = hovered.getWorldPosition(new THREE.Vector3()).project(camera);
      pointerTilt.set(THREE.MathUtils.clamp((pointer.x - c.x) * 4, -1, 1), THREE.MathUtils.clamp((pointer.y - c.y) * 6, -1, 1));
    }
  });
  renderer.domElement.addEventListener('pointerleave', () => pointer.set(9, 9));

  function setHover(card) {
    if (hovered === card) return;
    if (hovered) {
      const b = hovered.userData.body;
      b.userData.face.map = hovered.userData.node.cards.normal.tex;
      b.userData.edges.material.opacity = hovered.userData.node.depth === 0 ? 0.9 : 0.35;
    }
    hovered = card;
    if (hovered) {
      const b = hovered.userData.body;
      b.userData.face.map = hovered.userData.node.cards.hover.tex;
      b.userData.edges.material.opacity = 1;
    }
    renderer.domElement.style.cursor = hovered ? 'pointer' : 'grab';
    controls.autoRotate = !reduceMotion && !hovered;
  }

  // Угол, под которым блок смотрит прямо на камеру (поворот только вокруг вертикали,
  // чтобы сверху оставалась видна верхняя грань).
  function yawToCamera(card) {
    const p = card.getWorldPosition(tmp);
    return Math.atan2(camera.position.x - p.x, camera.position.z - p.z);
  }
  const tmp = new THREE.Vector3();
  function lerpAngle(a, b, k) {
    let diff = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
    if (diff < -Math.PI) diff += Math.PI * 2;
    return a + diff * k;
  }
  cards.forEach((c) => { c.rotation.y = yawToCamera(c) - 0.5; });
  // Рендерим только пока блок на экране.
  let visible = true;
  const io = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
  io.observe(host);

  const clock = new THREE.Clock();
  function frame() {
    if (!host.isConnected) { // ушли со страницы (AJAX-переход) — освобождаем ресурсы
      ro.disconnect(); io.disconnect(); controls.dispose(); renderer.dispose();
      return;
    }
    requestAnimationFrame(frame);
    if (!visible) return;
    const t = clock.getElapsedTime();
    if (zoomGoal !== null) {
      const offset = camera.position.clone().sub(controls.target);
      const dist = offset.length();
      const next = reduceMotion ? zoomGoal : dist + (zoomGoal - dist) * 0.14;
      camera.position.copy(controls.target).add(offset.setLength(next));
      if (Math.abs(next - zoomGoal) < 0.01) zoomGoal = null;
    }
    controls.update();
    pulses.forEach((p) => {
      const k = (t * 0.35 + p.userData.offset) % 1;
      p.position.copy(p.userData.curve.getPointAt(k));
      p.material.opacity = Math.sin(k * Math.PI);
    });
    if (!reduceMotion) model.position.y = Math.sin(t * 0.8) * 0.08;

    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(bodies, false)[0];
    setHover(hit ? cards[bodies.indexOf(hit.object)] : null);

    cards.forEach((c) => {
      const u = c.userData;
      const isHover = c === hovered;
      // Доворот к камере с запаздыванием — при вращении блок показывает торцы.
      c.rotation.y = lerpAngle(c.rotation.y, yawToCamera(c), reduceMotion ? 1 : 0.035);
      // Наведённый блок выдвигается к зрителю и наклоняется за курсором.
      u.lift += ((isHover ? 1 : 0) - u.lift) * 0.12;
      const bob = reduceMotion ? 0 : Math.sin(t * 1.3 + u.phase) * 0.07;
      c.position.y = u.node.pos.y + bob + u.lift * 0.25;
      u.body.position.z = u.lift * 0.45;
      u.body.rotation.x = isHover ? -pointerTilt.y * 0.35 : u.body.rotation.x * 0.88;
      u.body.rotation.y = isHover ? pointerTilt.x * 0.45 : u.body.rotation.y * 0.88;
      u.body.userData.edges.position.copy(u.body.position);
      u.body.userData.edges.rotation.copy(u.body.rotation);
      c.scale.setScalar(1 + u.lift * 0.08);
    });
    renderer.render(scene, camera);
  }
  frame();

  // Подсказка исчезает после первого взаимодействия.
  const hint = host.querySelector('[data-hint]');
  if (hint) controls.addEventListener('start', () => hint.classList.add('opacity-0'), { once: true });
}

window.initOrgchart3d = init;
if (document.fonts && document.fonts.ready) document.fonts.ready.then(init); else init();
