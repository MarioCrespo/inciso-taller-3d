// Adaptador de la estación «El cadáver ambiguo».
// No reimplementa la prueba: carga el juego v4.2 intacto (version-2d/) en un iframe del mismo origen
// y lo lleva a la prueba idx 5 pulsando sus propios botones (data-do). La lógica, validación,
// corpus y guardado (localStorage 'inciso-game-white-v4') son los del juego original.
// Todo ocurre en el navegador: ningún texto sale del equipo.
export const IDX_CADAVER = 5;
const RUTA = 'version-2d/taller-de-textos/index.html';

const esperar = ms => new Promise(r => setTimeout(r, ms));

async function hasta(fn, ms = 8000, paso = 80) {
  const t0 = performance.now();
  while (performance.now() - t0 < ms) { const v = fn(); if (v) return v; await esperar(paso); }
  throw new Error('tiempo de espera agotado');
}

export class Estacion {
  constructor(marco, alDecir) {
    this.marco = marco; this.alDecir = alDecir; this.listo = false; this._obs = null;
  }
  get doc() { try { return this.marco.contentDocument; } catch { return null; } }

  async abrir() {
    if (!this.listo) {
      await new Promise((ok, mal) => {
        this.marco.onload = ok; this.marco.onerror = mal;
        this.marco.src = RUTA;
      });
      this.listo = true;
    }
    const d = await hasta(() => { const d = this.doc; return d && d.querySelector('[data-do]') ? d : null; });
    const clic = sel => { const b = d.querySelector(sel); if (b) { b.click(); return true; } return false; };
    // 1) pasar la portada del juego (continuar partida guardada o empezar con el primer frasco de muestra)
    const enPortada = () => { const f = d.getElementById('foyer'); return f && !f.hidden && f.offsetParent !== null; };
    if (enPortada()) {
      const cont = d.querySelector('#continue [data-do=resumeGame]');
      if (cont && cont.offsetParent !== null) cont.click();
      else { clic('[data-do=jar][data-i="0"]'); await esperar(120); clic('[data-do=begin]'); }
      await esperar(400);
    }
    // 2) ir a la prueba 5 desde el índice del propio juego
    if (!clic(`[data-do=jump][data-i="${IDX_CADAVER}"]`)) {
      clic('[data-do=map]');
      await hasta(() => d.querySelector(`[data-do=jump][data-i="${IDX_CADAVER}"]`), 4000);
      clic(`[data-do=jump][data-i="${IDX_CADAVER}"]`);
    }
    await esperar(250);
    // 3) reflejar las réplicas de Inciso del juego (#line) en los subtítulos 3D
    const linea = d.getElementById('line');
    if (linea && !this._obs) {
      let ultima = '';
      this._obs = new MutationObserver(() => {
        const t = linea.textContent.replace(/^«|»$/g, '').trim();
        if (t && t !== ultima) { ultima = t; this.alDecir?.(t); }
      });
      this._obs.observe(linea, { childList: true, characterData: true, subtree: true });
    }
    return this.estado();
  }

  // estado guardado por el propio juego (solo lectura)
  estado() {
    try {
      const s = JSON.parse(localStorage.getItem('inciso-game-white-v4') || 'null');
      return s ? { idx: s.idx, resuelta: Array.isArray(s.solved) && s.solved.includes(IDX_CADAVER) } : null;
    } catch { return null; }
  }
  tituloVisible() {
    const d = this.doc; if (!d) return '';
    const h = d.querySelector('#lab h2, #stage h2, h2'); return h ? h.textContent.trim() : '';
  }
}
