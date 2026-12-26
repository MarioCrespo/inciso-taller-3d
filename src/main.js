// Arranque del vertical slice: escena horneada + Inciso vivo + navegación + estación del juego v4.2.
import * as THREE from 'three';
import { cargarEscena } from './scene.js';
import { Controles } from './controls.js';
import { Inciso } from './npc.js';
import { Dialogo, aviso } from './ui.js';
import { Estacion } from './corpus-adapter.js';

const $ = id => document.getElementById(id);
const carga = $('carga');
const tactil = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
const params = new URLSearchParams(location.search);
if (tactil) document.body.classList.add('tactil');

function fallo(msg) {
  carga.innerHTML = msg + ' <a href="version-2d/taller-de-textos/index.html">Abrir la versión 2D original</a>.';
  carga.classList.add('error');
}

// ---- WebGL --------------------------------------------------------------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas: $('lienzo'), antialias: !tactil, powerPreference: 'high-performance' });
} catch (e) {
  fallo('Este dispositivo no puede iniciar WebGL, necesario para el taller 3D.');
  throw e;
}
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;        // las texturas horneadas ya están en su tono final
const CALIDADES = [{ n: 'alta', pr: Math.min(devicePixelRatio, 2) }, { n: 'media', pr: Math.min(devicePixelRatio, 1.25) }, { n: 'baja', pr: 0.75 }];
let calidad = tactil ? 1 : 0;
renderer.setPixelRatio(CALIDADES[calidad].pr);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x060d14);
// Cámara original: 35 mm sobre sensor de 36 mm de ancho → FOV horizontal 54,4°
const FOV_H = 2 * Math.atan(18 / 35);
const camara = new THREE.PerspectiveCamera(40, 16 / 9, 0.05, 40);
function ajustar() {
  const w = innerWidth, h = innerHeight, asp = w / h;
  renderer.setSize(w, h, false);
  camara.aspect = asp;
  // en pantallas anchas se conserva el encuadre horizontal del canon; en vertical se limita el FOV vertical
  const fovV = 2 * Math.atan(Math.tan(FOV_H / 2) / Math.max(asp, 1672 / 941 * 0.75));
  camara.fov = THREE.MathUtils.radToDeg(Math.min(fovV, THREE.MathUtils.degToRad(68)));
  camara.updateProjectionMatrix();
}
addEventListener('resize', ajustar); ajustar();

// ---- Carga ----------------------------------------------------------------
const dialogo = new Dialogo();
let meta, entorno, inciso, controles, estacion;
let reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
try {
  meta = await (await fetch('assets/lab_meta.json')).json();
  carga.textContent = 'Cargando el taller… 0 %';
  entorno = await cargarEscena(scene, meta, p => carga.textContent = `Cargando el taller… ${Math.round(p * 100)} %`);
  carga.textContent = 'Despertando al profesor…';
  inciso = await new Inciso().cargar(scene, meta);
} catch (e) {
  console.error(e);
  fallo('No se pudo cargar el taller 3D (' + e.message + ').');
  throw e;
}
controles = new Controles(camara, $('lienzo'), meta);
controles.tactil = tactil;
controles.activo = false;
// en pantallas verticales el encuadre del canon no cabe: la vista inicial se orienta hacia Inciso
if (innerHeight > innerWidth) { controles.inicio.yaw = -0.19; controles.inicio.pitch = -0.02; controles.reset(); }
estacion = new Estacion($('marco'), t => dialogo.decir(t));
renderer.compile(scene, camara);
carga.textContent = 'Listo.';
$('entrar').disabled = false;

// ---- HUD --------------------------------------------------------------------
function entrar() {
  $('portada').hidden = true; $('hud').hidden = false; $('tactil').hidden = !tactil;
  controles.activo = true;
  $('lienzo').focus();
  aviso(tactil ? 'Joystick para caminar · arrastra a la derecha para mirar' : 'Clic para mirar con el ratón · WASD para caminar');
  setTimeout(() => aviso(''), 4500);
}
$('entrar').addEventListener('click', entrar);
if (params.has('auto')) entrar();

const bCal = $('bCalidad');
const pintarCal = () => bCal.textContent = 'Calidad: ' + CALIDADES[calidad].n;
bCal.addEventListener('click', () => { calidad = (calidad + 1) % CALIDADES.length; renderer.setPixelRatio(CALIDADES[calidad].pr); ajustar(); pintarCal(); });
pintarCal();
const bMov = $('bMov');
const pintarMov = () => { bMov.setAttribute('aria-pressed', String(reducido)); bMov.textContent = 'Reducir movimiento: ' + (reducido ? 'sí' : 'no'); };
bMov.addEventListener('click', () => { reducido = !reducido; pintarMov(); });
pintarMov();
$('bInicio').addEventListener('click', () => controles.reset());

// ---- Estación -----------------------------------------------------------------
let enEstacion = false, cerca = false;
async function interactuar() {
  if (enEstacion || !cerca) return;
  enEstacion = true;
  document.exitPointerLock?.();
  controles.activo = false; aviso('');
  inciso.explicar(dialogo);
  await new Promise(r => setTimeout(r, reducido ? 600 : 2200));   // deja ver el gesto de señalar
  $('estacion').hidden = false;
  try { await estacion.abrir(); }
  catch (e) { console.error(e); dialogo.decir('La estación no ha respondido. Puedes abrir la versión 2D completa desde la barra superior.', { quien: 'Aviso' }); }
}
function cerrarEstacion() {
  if (!enEstacion) return;
  $('estacion').hidden = true; enEstacion = false; controles.activo = true;
  const st = estacion.estado();
  if (st?.resuelta) dialogo.decir('Buen corte. Has leído las palabras vecinas antes de decidir.', { quien: 'Inciso' });
  else inciso.volver(dialogo);
  $('lienzo').focus();
}
$('cerrarEstacion').addEventListener('click', cerrarEstacion);
$('bAccion').addEventListener('click', interactuar);
addEventListener('keydown', e => {
  if (e.target.closest?.('input,textarea,select')) return;
  if ((e.key === 'e' || e.key === 'E' || e.key === 'Enter') && $('portada').hidden) interactuar();
  if (e.key === 'Escape' && enEstacion) cerrarEstacion();
});

// ---- Bucle ------------------------------------------------------------------------
let tPrev = performance.now();
let t = 0, fpsN = 0, fpsT = 0;
const fps = $('fps');
const mostrarFps = params.has('fps');
function bucle() {
  const ahora = performance.now(); const dt = Math.min((ahora - tPrev) / 1000, 0.05); tPrev = ahora; t += dt;
  if (!enEstacion) {
    controles.actualizar(dt);
    entorno.actualizar(t, reducido);
    const r = inciso.actualizar(dt, t, controles.pos2, camara, dialogo);
    if (r.cerca !== cerca) {
      cerca = r.cerca;
      aviso(cerca ? (tactil ? 'Pulsa ✋ para trabajar con Inciso: «El cadáver ambiguo»' : 'Pulsa E o Intro para trabajar con Inciso: «El cadáver ambiguo»') : '');
      $('bAccion').classList.toggle('on', cerca);
    }
    renderer.render(scene, camara);
  }
  fpsN++; fpsT += dt;
  if (fpsT > 1) { window.__fps = fpsN / fpsT; if (mostrarFps) fps.textContent = Math.round(window.__fps) + ' fps'; fpsN = 0; fpsT = 0; }
  requestAnimationFrame(bucle);
}
bucle();
// gancho de pruebas automatizadas (solo lectura del estado; no envía nada a ningún sitio)
window.__taller = { controles, inciso, camara, dialogo, estacion, interactuar, cerrarEstacion, get cerca() { return cerca; } };
