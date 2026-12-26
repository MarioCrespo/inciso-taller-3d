// Prueba integrada automatizada del taller 3D en Chrome sin interfaz (protocolo DevTools, sin dependencias).
// Requiere el servidor local:  python trabajo/herramientas/servir.py
// Uso:  node trabajo/herramientas/probar_web.mjs [url] [carpeta_salida]
// Ejecuta: carga, vista inicial, caminar con teclado, colisiones, proximidad/saludo de Inciso,
// apertura de la estación «El cadáver ambiguo» en el juego v4.2, retorno, y emulación móvil táctil.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, mkdtempSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';

const URL0 = process.argv[2] || 'http://127.0.0.1:8642/';
const OUT = process.argv[3] || join(import.meta.dirname, '..', 'evidencias', 'prueba_web');
mkdirSync(OUT, { recursive: true });
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const perfil = mkdtempSync(join(tmpdir(), 'inciso-cdp-'));
const PUERTO = 9333;
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PUERTO}`, `--user-data-dir=${perfil}`,
  '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--window-size=1600,900', '--no-first-run', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const esperar = ms => new Promise(r => setTimeout(r, ms));
const resultados = []; const consola = [];
const ok = (n, c, det = '') => { resultados.push({ prueba: n, ok: !!c, detalle: det }); console.log((c ? 'OK   ' : 'FALLA') + ' ' + n + (det ? ' — ' + det : '')); };

let ws, id = 0; const pend = new Map(), oyentes = [];
async function conectar() {
  for (let i = 0; i < 50; i++) {
    try { const l = await (await fetch(`http://127.0.0.1:${PUERTO}/json/list`)).json(); const p = l.find(x => x.type === 'page'); if (p) return p.webSocketDebuggerUrl; } catch {}
    await esperar(200);
  }
  throw new Error('Chrome no responde');
}
const cdp = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pend.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
const evaluar = async (expr) => { const r = await cdp('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
const foto = async (nombre) => { const r = await cdp('Page.captureScreenshot', { format: 'png' }); writeFileSync(join(OUT, nombre + '.png'), Buffer.from(r.data, 'base64')); };
const tecla = (type, key, code) => cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: { w: 87, a: 65, s: 83, d: 68, e: 69, Enter: 13, Escape: 27 }[key] || 0 });
async function mantener(key, code, ms) { await tecla('keyDown', key, code); await esperar(ms); await tecla('keyUp', key, code); }

try {
  ws = new WebSocket(await conectar());
  await new Promise(r => ws.onopen = r);
  ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); } else oyentes.forEach(f => f(m)); };
  oyentes.push(m => {
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) consola.push(m.params.type + ': ' + m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Runtime.exceptionThrown') consola.push('excepción: ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    if (m.method === 'Network.requestWillBeSent') { const u = m.params.request.url; if (!/^(http:\/\/127\.0\.0\.1|data:|blob:|about:)/.test(u)) consola.push('petición externa: ' + u); }
  });
  await cdp('Runtime.enable'); await cdp('Page.enable'); await cdp('Network.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
  // ---------------- escritorio ----------------
  const t0 = Date.now();
  await cdp('Page.navigate', { url: URL0 });
  await evaluar(`new Promise((ok,mal)=>{const t=setInterval(()=>{const b=document.getElementById('entrar');if(b&&!b.disabled){clearInterval(t);ok()} if(document.getElementById('carga').classList.contains('error')){clearInterval(t);mal(new Error(document.getElementById('carga').textContent))}},200);setTimeout(()=>mal(new Error('timeout carga')),90000)})`);
  ok('Carga de escena y personaje', true, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
  await foto('01_portada');
  await evaluar(`document.getElementById('entrar').click()`);
  await esperar(1500);
  const gl = await evaluar(`(()=>{const c=document.getElementById('lienzo').getContext('webgl2');const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'})()`);
  ok('WebGL activo', !!gl, gl);
  await esperar(2500);
  await foto('02_vista_inicial');
  const est0 = await evaluar(`window.__taller.inciso.estado`);
  ok('Inciso trabaja al entrar (sin visitante cerca)', est0 === 'trabajando', est0);
  const clips = await evaluar(`Object.keys(window.__taller.inciso.clips).join(',')`);
  ok('Clips de animación cargados', ['idle', 'work', 'greet', 'point', 'explain'].every(c => clips.includes(c)), clips);
  // caminar hacia delante con W: debe avanzar y detenerse en el banco (colisión)
  const p0 = await evaluar(`[window.__taller.controles.x, window.__taller.controles.y]`);
  await mantener('w', 'KeyW', 700);
  await foto('03_movimiento_a');
  await mantener('w', 'KeyW', 700);
  await foto('03_movimiento_b');
  const p1 = await evaluar(`[window.__taller.controles.x, window.__taller.controles.y]`);
  ok('Avance con teclado (W)', p1[1] - p0[1] > 0.5, `y ${p0[1].toFixed(2)} → ${p1[1].toFixed(2)}`);
  // colisión: orientar hacia Inciso y empujar contra el banco 4 s
  await evaluar(`(()=>{const T=window.__taller,c=T.controles,i=T.inciso.raiz.position;const dx=i.x-c.x,dz=i.z-(-c.y);c.yaw=Math.atan2(-dx,-dz);})()`);
  await mantener('w', 'KeyW', 4000);
  const dentro = await evaluar(`(()=>{const c=window.__taller.controles,b=c.cajas.find(k=>k.name==='banco');const ca=Math.cos(-b.ang),sa=Math.sin(-b.ang),dx=c.x-b.x,dy=c.y-b.y;const lx=dx*ca-dy*sa,ly=dx*sa+dy*ca;return [Math.abs(lx)<b.hx&&Math.abs(ly)<b.hy, c.x, c.y]})()`);
  ok('Colisión con el banco (no lo atraviesa)', !dentro[0], `parada en (${dentro[1].toFixed(2)}, ${dentro[2].toFixed(2)})`);
  const est1 = await evaluar(`[window.__taller.inciso.estado, window.__taller.inciso.distancia.toFixed(2), window.__taller.cerca]`);
  ok('Inciso reacciona al acercarse (alerta/saludo/atento)', ['alerta', 'saludo', 'atento'].includes(est1[0]), `estado ${est1[0]}, d=${est1[1]} m`);
  await esperar(1200);
  const sub = await evaluar(`document.getElementById('frase').textContent`);
  ok('Subtítulo de saludo visible', sub.length > 5, sub);
  // mirar hacia el profesor y foto de primer plano
  await evaluar(`(()=>{const T=window.__taller,c=T.controles,i=T.inciso.raiz.position;const dx=i.x-c.x,dz=i.z-(-c.y);c.yaw=Math.atan2(-dx,-dz);c.pitch=Math.atan2(i.y+0.2-c.ojo,Math.hypot(dx,dz));})()`);
  await esperar(1500);
  await foto('04_inciso_saluda');
  const est2 = await evaluar(`[window.__taller.inciso.estado, window.__taller.cerca, window.__taller.inciso.mirada.peso.toFixed(2)]`);
  ok('Mirada procedural hacia el visitante', parseFloat(est2[2]) > 0.5, `peso ${est2[2]}`);
  // colisión con paredes: desde el centro de la sala, retroceder hacia el muro trasero
  await evaluar(`(()=>{const c=window.__taller.controles;c.x=0;c.y=-1.5;c.yaw=0;c.pitch=0;})()`);
  await mantener('s', 'KeyS', 3500);
  const p3 = await evaluar(`[window.__taller.controles.x, window.__taller.controles.y]`);
  ok('Colisión con el muro trasero', p3[1] > -3.2 + 0.2 - 0.01 && p3[1] < -2.5, `y ${p3[1].toFixed(2)} (se detiene en la estantería pegada al muro trasero)`);
  await esperar(1500);
  const est3 = await evaluar(`window.__taller.inciso.estado`);
  ok('Inciso retoma el trabajo al alejarse', est3 === 'trabajando', est3);
  await evaluar(`(()=>{const c=window.__taller.controles;c.yaw=Math.PI;})()`);
  await esperar(800);
  await foto('05_vista_trasera_desde_fondo');
  // posición de interacción
  await evaluar(`(()=>{const c=window.__taller.controles;c.x=0.05;c.y=1.0;})()`);
  await esperar(2500);
  await evaluar(`(()=>{const T=window.__taller,c=T.controles,i=T.inciso.raiz.position;const dx=i.x-c.x,dz=i.z-(-c.y);c.yaw=Math.atan2(-dx,-dz);c.pitch=Math.atan2(i.y+0.15-c.ojo,Math.hypot(dx,dz));})()`);
  await esperar(1500);
  const cerca = await evaluar(`window.__taller.cerca`);
  const av = await evaluar(`document.getElementById('aviso').hidden?'':document.getElementById('aviso').textContent`);
  ok('Aviso de interacción a corta distancia', cerca && av.includes('cadáver'), av);
  await foto('06_aviso_interaccion');
  await mantener('e', 'KeyE', 80);
  await esperar(1000);
  await foto('07_inciso_senala');
  ok('Gesto de señalar al iniciar la estación', (await evaluar(`window.__taller.inciso.nombreActual`)) === 'point');
  await esperar(4500);
  const est = await evaluar(`(()=>{const d=document.getElementById('marco').contentDocument;const g=d&&d.getElementById('lesson');return {visible:!document.getElementById('estacion').hidden, txt:(g&&!g.hidden?g.innerText:'').slice(0,300), linea:d?.getElementById('line')?.textContent||''}})()`);
  ok('Estación abierta con la prueba original «El cadáver ambiguo»', est.visible && /banco/i.test(est.txt), est.txt.replace(/\s+/g, ' ').slice(0, 160));
  await foto('08_estacion_cadaver_ambiguo');
  // acción real dentro de la prueba: «Extraer las 6 concordancias» (botón del propio juego)
  const accion = await evaluar(`(()=>{const d=document.getElementById('marco').contentDocument;const b=[...d.querySelectorAll('#lesson button[data-do]')].find(x=>/Extraer/.test(x.textContent));if(!b)return null;b.click();return b.dataset.do})()`);
  await esperar(3500);
  const tras = await evaluar(`(()=>{const d=document.getElementById('marco').contentDocument;return {linea:d.getElementById('line').textContent.replace(/[«»]/g,'').trim(), sub:document.getElementById('frase').textContent.replace(/[«»]/g,'').trim(), filas:d.querySelectorAll('#lesson .kwic tr, #lesson table tr, #lesson li').length}})()`);
  ok('Acción del juego en la estación (' + accion + ') y réplica reflejada en subtítulos 3D', accion && tras.linea && tras.sub === tras.linea, `«${tras.linea.slice(0, 90)}» · filas ${tras.filas}`);
  await foto('08b_estacion_concordancias');
  const save = await evaluar(`localStorage.getItem('inciso-game-white-v4')`);
  ok('El juego v4.2 guarda su estado (idx 5)', save && JSON.parse(save).idx === 5, save ? 'idx=' + JSON.parse(save).idx : 'sin estado');
  await evaluar(`document.getElementById('cerrarEstacion').click()`);
  await esperar(1500);
  ok('Retorno al taller', await evaluar(`document.getElementById('estacion').hidden && window.__taller.controles.activo`));
  await foto('09_retorno');
  await esperar(3000);
  const fps = await evaluar(`window.__fps`);
  ok('Rendimiento medido (headless, GPU integrada)', fps > 0, `${fps?.toFixed?.(1)} fps a 1600×900`);
  // ---------------- móvil emulado ----------------
  await cdp('Emulation.setDeviceMetricsOverride', { width: 412, height: 915, deviceScaleFactor: 2.6, mobile: true });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await cdp('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36' });
  await cdp('Page.navigate', { url: URL0 });
  await evaluar(`new Promise((ok,mal)=>{const t=setInterval(()=>{const b=document.getElementById('entrar');if(b&&!b.disabled){clearInterval(t);ok()}},200);setTimeout(()=>mal(new Error('timeout carga móvil')),90000)})`);
  await foto('10_movil_portada');
  await evaluar(`document.getElementById('entrar').click()`);
  await esperar(1500);
  ok('Controles táctiles visibles en móvil', await evaluar(`!document.getElementById('tactil').hidden`));
  // Nota: Input.dispatchTouchEvent no llega a la página en Chrome headless de esta máquina, así que se
  // generan TouchEvent sintéticos con la API Touch (mismos manejadores que un dedo real; no sustituye a un Android físico).
  await evaluar(`window.__toque=(el,tipo,id,x,y)=>{const t=new Touch({identifier:id,target:el,clientX:x,clientY:y});el.dispatchEvent(new TouchEvent(tipo,{touches:tipo==='touchend'?[]:[t],changedTouches:[t],bubbles:true,cancelable:true}))}`);
  const j = await evaluar(`(()=>{const r=document.getElementById('joy').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()`);
  const m0 = await evaluar(`[window.__taller.controles.x, window.__taller.controles.y]`);
  await evaluar(`__toque(document.getElementById('joy'),'touchstart',1,${j[0]},${j[1]})`);
  for (let k = 1; k <= 12; k++) { await evaluar(`__toque(document.getElementById('joy'),'touchmove',1,${j[0]},${j[1] - 4 * k})`); await esperar(40); }
  await esperar(1200);
  await foto('11_movil_joystick');
  await evaluar(`__toque(document.getElementById('joy'),'touchend',1,${j[0]},${j[1] - 48})`);
  const m1 = await evaluar(`[window.__taller.controles.x, window.__taller.controles.y]`);
  ok('Joystick táctil mueve al visitante (TouchEvent sintético)', m1[1] - m0[1] > 0.2, `y ${m0[1].toFixed(2)} → ${m1[1].toFixed(2)}`);
  const y0 = await evaluar(`window.__taller.controles.yaw`);
  await evaluar(`__toque(document.getElementById('zonaMirar'),'touchstart',2,330,400)`);
  for (let k = 1; k < 10; k++) { await evaluar(`__toque(document.getElementById('zonaMirar'),'touchmove',2,${330 - 8 * k},400)`); await esperar(30); }
  await evaluar(`__toque(document.getElementById('zonaMirar'),'touchend',2,258,400)`);
  const y1 = await evaluar(`window.__taller.controles.yaw`);
  ok('Arrastre táctil gira la vista (TouchEvent sintético)', Math.abs(y1 - y0) > 0.1, `yaw ${y0.toFixed(2)} → ${y1.toFixed(2)}`);
  await esperar(800);
  await foto('12_movil_mirar');
} catch (e) {
  ok('Ejecución de la prueba', false, e.message);
} finally {
  const ext = consola.filter(c => c.startsWith('petición externa'));
  ok('Sin peticiones a servidores externos', ext.length === 0, ext.join(' | '));
  const errs = consola.filter(c => !c.startsWith('petición externa'));
  ok('Consola sin errores ni excepciones', errs.length === 0, errs.slice(0, 6).join(' | '));
  writeFileSync(join(OUT, 'resultados.json'), JSON.stringify({ fecha: new Date().toISOString(), url: URL0, resultados, consola }, null, 2));
  try { ws?.close(); } catch {}
  chrome.kill();
  console.log(`\n${resultados.filter(r => r.ok).length}/${resultados.length} pruebas superadas · salida en ${OUT}`);
  process.exit(0);
}
