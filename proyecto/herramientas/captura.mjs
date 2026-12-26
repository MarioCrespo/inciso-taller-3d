// Capturas reproducibles del taller 3D desde puntos de vista fijos (Chrome headless, protocolo DevTools).
// Uso: node trabajo/herramientas/captura.mjs salida.png "x y yaw pitch" [ancho alto] [espera_ms] [js_extra]
//   x, y: posición del visitante en metros (coordenadas Blender, suelo); yaw/pitch en radianes.
//   "inciso" en lugar de yaw/pitch → mira al profesor.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';

const [salida, vista = '0 0 0 0', W = '1600', H = '900', ESPERA = '2500', EXTRA = ''] = process.argv.slice(2);
const PUERTO = 9335 + Math.floor(Math.random() * 200);
const ch = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--remote-debugging-port=${PUERTO}`,
  `--user-data-dir=${mkdtempSync(join(tmpdir(), 'inc-cap-'))}`, '--use-angle=d3d11', '--ignore-gpu-blocklist', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const w = ms => new Promise(r => setTimeout(r, ms)); let u;
setTimeout(() => { console.error('tiempo agotado'); ch.kill(); process.exit(1); }, 60000);
try {
  for (let i = 0; i < 60 && !u; i++) { try { u = (await (await fetch(`http://127.0.0.1:${PUERTO}/json/list`)).json()).find(x => x.type === 'page')?.webSocketDebuggerUrl; } catch {} if (!u) await w(200); }
  const ws = new WebSocket(u); await new Promise(r => ws.onopen = r); let id = 0; const p = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (p.has(m.id)) { p.get(m.id)(m); p.delete(m.id); } };
  const c = (method, params = {}) => new Promise(r => { p.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  const ev = async x => { const r = await c('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description); return r.result?.result?.value; };
  await c('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: +W < +H });
  await c('Page.navigate', { url: 'http://127.0.0.1:8642/?auto' });
  await ev(`new Promise(ok=>{const t=setInterval(()=>{if(window.__taller){clearInterval(t);ok()}},200)})`);
  const [x, y, a, b] = vista.split(/\s+/);
  await ev(`(()=>{const T=window.__taller,c=T.controles;c.x=${+x};c.y=${+y};
    if('${a}'==='inciso'){const i=T.inciso.raiz.position,dx=i.x-c.x,dz=i.z+c.y;c.yaw=Math.atan2(-dx,-dz);c.pitch=Math.atan2(i.y+0.2-c.ojo,Math.hypot(dx,dz));}
    else {c.yaw=${+a || 0};c.pitch=${+b || 0};}
    document.getElementById('aviso').hidden=true; ${EXTRA} })()`);
  await w(+ESPERA);
  const r = await c('Page.captureScreenshot', { format: 'png' });
  writeFileSync(salida, Buffer.from(r.result.data, 'base64'));
  console.log('captura', salida, JSON.stringify(await ev(`[window.__taller.inciso.estado, window.__fps|0]`)));
} finally { ch.kill(); process.exit(0); }
