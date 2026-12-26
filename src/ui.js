// Subtítulos (siempre) y voz del navegador (optativa), con los mismos parámetros que la v4.2:
// voces españolas priorizadas igual, rate .88, pitch .79. La preferencia se comparte con el juego 2D
// mediante la misma clave de localStorage ('inciso-voice-white'), ya que ambos se sirven desde el mismo origen.
const CLAVE_VOZ = 'inciso-voice-white';
const soporta = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;

function leer(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } }
function guardar(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }

function vocesEs() {
  if (!soporta) return [];
  return speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith('es')).sort((a, b) => {
    const s = v => (v.lang.toLowerCase() === 'es-es' ? 10 : 0) + (v.localService ? 4 : 0) + (/pablo|jorge|juan|diego|álvaro|alvaro|carlos|antonio|raul|raúl/i.test(v.name) ? 6 : 0);
    return s(b) - s(a);
  });
}

export class Dialogo {
  constructor() {
    this.caja = document.getElementById('subtitulos');
    this.frase = document.getElementById('frase');
    this.voz = soporta && leer(CLAVE_VOZ, false);
    this.hablandoHasta = 0;
    this._t = null;
    const b = document.getElementById('bVoz');
    const pintar = () => { b.setAttribute('aria-pressed', String(this.voz)); b.textContent = this.voz ? '🔊 Voz' : '🔈 Voz'; b.disabled = !soporta; if (!soporta) b.title = 'Este navegador no dispone de síntesis de voz; los subtítulos siguen disponibles.'; };
    b.addEventListener('click', () => { this.voz = !this.voz; guardar(CLAVE_VOZ, this.voz); if (!this.voz) this.callar(); pintar(); });
    pintar();
  }
  decir(texto, { quien = 'Inciso', duracion } = {}) {
    document.getElementById('quien').textContent = quien;
    this.frase.textContent = '«' + texto + '»';
    this.caja.classList.add('on');
    const ms = duracion ?? Math.max(2600, texto.length * 62);
    this.hablandoHasta = performance.now() + Math.min(ms, texto.length * 70);
    clearTimeout(this._t); this._t = setTimeout(() => this.caja.classList.remove('on'), ms + 1500);
    if (this.voz && soporta) {
      try {
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(texto), v = vocesEs()[0];
        if (v) { u.voice = v; u.lang = v.lang; } else u.lang = 'es-ES';
        u.rate = .88; u.pitch = .79; u.volume = .96;
        u.onstart = () => { this.hablandoHasta = performance.now() + 60000; };
        u.onend = () => { this.hablandoHasta = performance.now(); };
        speechSynthesis.speak(u);
      } catch {}
    }
  }
  callar() { if (soporta) speechSynthesis.cancel(); this.hablandoHasta = 0; }
  get hablando() { return performance.now() < this.hablandoHasta; }
}

export function aviso(texto) {
  const a = document.getElementById('aviso');
  if (!texto) { a.hidden = true; return; }
  a.textContent = texto; a.hidden = false;
}
