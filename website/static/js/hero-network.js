// Фон первого экрана главной: объёмная «сеть» из светящихся точек и связей (Three.js).
// Точки медленно дрейфуют, связи появляются между близкими точками, цвет переливается
// между фирменными синим и голубым. Модуль браузер выполняет один раз, поэтому после
// AJAX-перехода шаблон сам вызывает window.initHeroNetwork().
import * as THREE from 'https://esm.sh/three@0.170.0';

const COLORS = [new THREE.Color(0x3b82f6), new THREE.Color(0x60a5fa), new THREE.Color(0x22d3ee)];
const RADIUS = 5;
const LINK_DISTANCE = 1.9;

function glowTexture(stops) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  stops.forEach(([o, col]) => g.addColorStop(o, col));
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

// Цвет точки: плавно бежит по палитре синий → светло-синий → голубой.
function paletteColor(k, out) {
  const x = (k % 1 + 1) % 1 * COLORS.length;
  const i = Math.floor(x);
  return out.copy(COLORS[i]).lerp(COLORS[(i + 1) % COLORS.length], x - i);
}

function init() {
  const host = document.getElementById('hero-network');
  if (!host || host.dataset.ready) return;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  } catch (e) {
    return; // без WebGL просто остаётся фон с пятнами
  }
  host.dataset.ready = '1';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const small = window.innerWidth < 768;
  const COUNT = small ? 70 : 130;

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  host.appendChild(renderer.domElement);
  renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x050507, 10, 19); // дальние точки гаснут — глубина
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 50);
  camera.position.set(0, 0, 13);

  const group = new THREE.Group();
  scene.add(group);

  // Точки: случайно в шаре, слегка сплюснутом по вертикали.
  const base = new Float32Array(COUNT * 3);
  const motion = [];
  for (let i = 0; i < COUNT; i++) {
    const r = RADIUS * Math.cbrt(Math.random());
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    base[i * 3] = r * Math.sin(phi) * Math.cos(theta);
    base[i * 3 + 1] = r * Math.cos(phi) * 0.75;
    base[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
    motion.push({ phase: Math.random() * Math.PI * 2, speed: 0.15 + Math.random() * 0.25, amp: 0.15 + Math.random() * 0.3 });
  }
  const positions = new Float32Array(COUNT * 3);
  const colors = new Float32Array(COUNT * 3);
  const pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  pointsGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const points = new THREE.Points(pointsGeo, new THREE.PointsMaterial({
    size: small ? 0.22 : 0.18,
    map: glowTexture([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,0.85)'], [1, 'rgba(255,255,255,0)']]),
    vertexColors: true,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  }));
  group.add(points);

  // Связи: буфер на максимум отрезков, каждый кадр заполняем только близкие пары.
  const MAX_LINKS = COUNT * 6;
  const linePos = new Float32Array(MAX_LINKS * 6);
  const lineCol = new Float32Array(MAX_LINKS * 6);
  const linesGeo = new THREE.BufferGeometry();
  linesGeo.setAttribute('position', new THREE.BufferAttribute(linePos, 3));
  linesGeo.setAttribute('color', new THREE.BufferAttribute(lineCol, 3));
  const lines = new THREE.LineSegments(linesGeo, new THREE.LineBasicMaterial({
    vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  group.add(lines);

  // Мягкое свечение в центре сети, как на референсе.
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTexture([[0, 'rgba(96,165,250,0.55)'], [0.4, 'rgba(59,130,246,0.18)'], [1, 'rgba(59,130,246,0)']]),
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  halo.scale.set(9, 9, 1);
  group.add(halo);

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  const ro = new ResizeObserver(resize);
  ro.observe(host);

  // Лёгкий параллакс за курсором.
  const pointer = new THREE.Vector2();
  const onMove = (e) => pointer.set(e.clientX / window.innerWidth - 0.5, e.clientY / window.innerHeight - 0.5);
  window.addEventListener('pointermove', onMove, { passive: true });

  let visible = true;
  const io = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
  io.observe(host);

  const tmpA = new THREE.Color(), tmpB = new THREE.Color();
  const clock = new THREE.Clock();
  const linkDist2 = LINK_DISTANCE * LINK_DISTANCE;

  function update(t) {
    for (let i = 0; i < COUNT; i++) {
      const m = motion[i];
      const j = i * 3;
      positions[j] = base[j] + Math.sin(t * m.speed + m.phase) * m.amp;
      positions[j + 1] = base[j + 1] + Math.cos(t * m.speed * 0.8 + m.phase) * m.amp;
      positions[j + 2] = base[j + 2] + Math.sin(t * m.speed * 0.6 + m.phase * 1.3) * m.amp;
      // Перелив: волна цвета бежит по сети сверху вниз и по кругу.
      paletteColor(t * 0.06 + positions[j + 1] * 0.08 + positions[j] * 0.05, tmpA);
      colors[j] = tmpA.r; colors[j + 1] = tmpA.g; colors[j + 2] = tmpA.b;
    }
    pointsGeo.attributes.position.needsUpdate = true;
    pointsGeo.attributes.color.needsUpdate = true;

    let n = 0;
    for (let a = 0; a < COUNT && n < MAX_LINKS; a++) {
      const ax = positions[a * 3], ay = positions[a * 3 + 1], az = positions[a * 3 + 2];
      for (let b = a + 1; b < COUNT && n < MAX_LINKS; b++) {
        const dx = ax - positions[b * 3], dy = ay - positions[b * 3 + 1], dz = az - positions[b * 3 + 2];
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 > linkDist2) continue;
        const alpha = (1 - Math.sqrt(d2) / LINK_DISTANCE) * 0.55;
        const o = n * 6;
        linePos[o] = ax; linePos[o + 1] = ay; linePos[o + 2] = az;
        linePos[o + 3] = positions[b * 3]; linePos[o + 4] = positions[b * 3 + 1]; linePos[o + 5] = positions[b * 3 + 2];
        tmpA.setRGB(colors[a * 3], colors[a * 3 + 1], colors[a * 3 + 2]).multiplyScalar(alpha);
        tmpB.setRGB(colors[b * 3], colors[b * 3 + 1], colors[b * 3 + 2]).multiplyScalar(alpha);
        lineCol[o] = tmpA.r; lineCol[o + 1] = tmpA.g; lineCol[o + 2] = tmpA.b;
        lineCol[o + 3] = tmpB.r; lineCol[o + 4] = tmpB.g; lineCol[o + 5] = tmpB.b;
        n++;
      }
    }
    linesGeo.setDrawRange(0, n * 2);
    linesGeo.attributes.position.needsUpdate = true;
    linesGeo.attributes.color.needsUpdate = true;

    group.rotation.y = t * 0.05 + pointer.x * 0.35;
    group.rotation.x = 0.25 + pointer.y * 0.2;
    halo.material.opacity = 0.75 + Math.sin(t * 0.7) * 0.25;
  }

  function frame() {
    if (!host.isConnected) { // ушли со страницы (AJAX-переход) — освобождаем ресурсы
      ro.disconnect(); io.disconnect();
      window.removeEventListener('pointermove', onMove);
      renderer.dispose();
      return;
    }
    requestAnimationFrame(frame);
    if (!visible) return;
    update(clock.getElapsedTime());
    renderer.render(scene, camera);
  }

  if (reduceMotion) {
    update(0);
    renderer.render(scene, camera);
  } else {
    frame();
  }
  host.classList.add('is-ready');
}

window.initHeroNetwork = init;
init();
