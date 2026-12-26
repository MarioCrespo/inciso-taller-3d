// Prueba la versión web en un Chrome real (sin ventana) mediante el protocolo DevTools:
// carga la página, hace clic (gesto de usuario: audio y captura de ratón), mueve la mirada,
// intenta andar tras el desbloqueo y guarda capturas y la consola de Godot.
// Uso: node herramientas/probar_web.mjs <url> <carpeta_salida> [segundos]
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';

const [url = 'http://127.0.0.1:8060/', salida = 'pruebas/web', segs = '80'] = process.argv.slice(2);
mkdirSync(salida, { recursive: true });
const chrome = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const perfil = join(tmpdir(), 'inciso_chrome_' + Date.now());
const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=9333', `--user-data-dir=${perfil}`, '--no-first-run',
  '--window-size=1280,720', '--autoplay-policy=no-user-gesture-required', '--ignore-gpu-blocklist', 'about:blank'], { stdio: 'ignore' });
const esperar = ms => new Promise(r => setTimeout(r, ms));
let ws, id = 0; const pend = new Map(); const consola = [];
async function cdp(method, params = {}) { const i = ++id; ws.send(JSON.stringify({ id: i, method, params })); return new Promise(r => pend.set(i, r)); }
async function captura(nombre) { const r = await cdp('Page.captureScreenshot', { format: 'png' }); writeFileSync(join(salida, nombre + '.png'), Buffer.from(r.result.data, 'base64')); }
async function raton(type, x, y, extra = {}) { return cdp('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1, ...extra }); }
async function tecla(type, key, code, vk) { return cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk }); }

try {
  let lista;
  for (let k = 0; k < 50; k++) { try { lista = await (await fetch('http://127.0.0.1:9333/json/list')).json(); if (lista.length) break } catch { } await esperar(200); }
  const pagina = lista.find(p => p.type === 'page');
  ws = new WebSocket(pagina.webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id) }
    if (m.method === 'Runtime.consoleAPICalled') consola.push(((Date.now() - t0) / 1000).toFixed(1) + ' ' + m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Runtime.exceptionThrown') consola.push('EXCEPCION ' + JSON.stringify(m.params.exceptionDetails.text)); };
  await cdp('Runtime.enable'); await cdp('Page.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  var t0 = Date.now();
  await cdp('Page.navigate', { url });
  await esperar(12000); await captura('web_01_carga_12s');
  await raton('mouseMoved', 640, 360); await raton('mousePressed', 640, 360); await raton('mouseReleased', 640, 360);
  await esperar(4000); await captura('web_02_tras_clic');
  // mirada: girar a la izquierda y abajo, luego volver
  for (let k = 0; k < 30; k++) { await raton('mouseMoved', 640 - k * 6, 360 + k * 2); await esperar(30); }
  await esperar(800); await captura('web_03_mirada_izquierda');
  for (let k = 0; k < 60; k++) { await raton('mouseMoved', 460 + k * 12, 420 - k * 2); await esperar(30); }
  await esperar(800); await captura('web_04_mirada_derecha');
  const resto = Math.max(0, +segs * 1000 - (Date.now() - t0) - 6000);
  await esperar(resto); await captura('web_05_fin_secuencia');
  await tecla('keyDown', 'w', 'KeyW', 87); await esperar(2500); await tecla('keyUp', 'w', 'KeyW', 87);
  await esperar(500); await captura('web_06_tras_andar');
  const fps = await cdp('Runtime.evaluate', { expression: `new Promise(r=>{let n=0,t=performance.now();function f(){n++;if(performance.now()-t<3000)requestAnimationFrame(f);else r(n/((performance.now()-t)/1000))}requestAnimationFrame(f)})`, awaitPromise: true });
  consola.push('RAF_FPS ' + fps.result.result.value.toFixed(1));
} finally {
  writeFileSync(join(salida, 'consola_web.log'), consola.join('\n'));
  console.log(consola.filter(l => /DIRECTOR|INCISO|ERROR|EXCEPCION|RAF_FPS|SCRIPT/.test(l)).join('\n'));
  try { ws?.close() } catch { }
  proc.kill(); await esperar(800); try { rmSync(perfil, { recursive: true, force: true }) } catch { }
}
