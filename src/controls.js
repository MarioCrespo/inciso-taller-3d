// Primera persona: WASD/flechas, ratón (pointer lock o arrastre), táctil (joystick + arrastre).
// El estado se guarda en coordenadas de Blender (x, y en el suelo) para usar directamente
// las cajas de colisión orientadas exportadas en lab_meta.json.
import * as THREE from 'three';

export class Controles {
  constructor(camara, lienzo, meta) {
    this.cam = camara; this.lienzo = lienzo;
    this.cajas = meta.collider_boxes.filter(c => c.zmax > 0.35 && c.zmin < 1.6);
    this.inicio = { x: meta.cam.loc[0], y: meta.cam.loc[1], yaw: 0, pitch: 0 };
    this.ojo = meta.cam.loc[2];                 // 1,35 m: altura de la cámara original
    this.radio = 0.22;
    this.vel = 1.35;                            // m/s
    this.teclas = new Set();
    this.joy = { x: 0, y: 0 };
    this.activo = true;
    this.reset();
    this._eventos();
  }
  reset() { Object.assign(this, { x: this.inicio.x, y: this.inicio.y, yaw: this.inicio.yaw, pitch: this.inicio.pitch }); this.aplicar(); }

  _eventos() {
    const l = this.lienzo;
    addEventListener('keydown', e => {
      if (!this.activo || e.target.closest?.('input,textarea,select,iframe')) return;
      const k = e.key.toLowerCase();
      if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'q', 'e'].includes(k) && k !== 'e') e.preventDefault();
      this.teclas.add(k);
    });
    addEventListener('keyup', e => this.teclas.delete(e.key.toLowerCase()));
    addEventListener('blur', () => this.teclas.clear());
    // ratón: clic = capturar puntero; si no se permite, arrastrar
    l.addEventListener('click', () => { if (this.activo && !this.tactil && document.pointerLockElement !== l) l.requestPointerLock?.()?.catch?.(() => {}); });
    addEventListener('mousemove', e => {
      if (!this.activo) return;
      if (document.pointerLockElement === l) this.girar(e.movementX, e.movementY, 0.0022);
      else if (this.arrastrando) this.girar(e.movementX, e.movementY, 0.004);
    });
    l.addEventListener('mousedown', e => { if (document.pointerLockElement !== l) this.arrastrando = true; });
    addEventListener('mouseup', () => this.arrastrando = false);
    // táctil
    const joy = document.getElementById('joy'), bola = document.getElementById('joyBola'), zona = document.getElementById('zonaMirar');
    let idJoy = null, c0 = null, idMir = null, m0 = null;
    joy.addEventListener('touchstart', e => { e.preventDefault(); const t = e.changedTouches[0]; idJoy = t.identifier; const r = joy.getBoundingClientRect(); c0 = { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }, { passive: false });
    zona.addEventListener('touchstart', e => { e.preventDefault(); const t = e.changedTouches[0]; idMir = t.identifier; m0 = { x: t.clientX, y: t.clientY }; }, { passive: false });
    addEventListener('touchmove', e => {
      for (const t of e.changedTouches) {
        if (t.identifier === idJoy) {
          let dx = t.clientX - c0.x, dy = t.clientY - c0.y; const r = Math.hypot(dx, dy), max = 50;
          if (r > max) { dx *= max / r; dy *= max / r; }
          this.joy = { x: dx / max, y: dy / max }; bola.style.transform = `translate(${dx}px,${dy}px)`;
        } else if (t.identifier === idMir) {
          this.girar(t.clientX - m0.x, t.clientY - m0.y, 0.0055); m0 = { x: t.clientX, y: t.clientY };
        }
      }
      if (idJoy !== null || idMir !== null) e.preventDefault();
    }, { passive: false });
    const fin = e => { for (const t of e.changedTouches) {
      if (t.identifier === idJoy) { idJoy = null; this.joy = { x: 0, y: 0 }; bola.style.transform = ''; }
      if (t.identifier === idMir) idMir = null; } };
    addEventListener('touchend', fin); addEventListener('touchcancel', fin);
  }

  girar(dx, dy, s) {
    this.yaw -= dx * s;
    this.pitch = THREE.MathUtils.clamp(this.pitch - dy * s, -1.1, 1.0);
  }

  colisionar() {
    const r = this.radio;
    for (let it = 0; it < 3; it++) {
      for (const c of this.cajas) {
        const ca = Math.cos(-c.ang), sa = Math.sin(-c.ang);
        const dx = this.x - c.x, dy = this.y - c.y;
        const lx = dx * ca - dy * sa, ly = dx * sa + dy * ca;
        const qx = THREE.MathUtils.clamp(lx, -c.hx, c.hx), qy = THREE.MathUtils.clamp(ly, -c.hy, c.hy);
        let ex = lx - qx, ey = ly - qy; const d = Math.hypot(ex, ey);
        if (d < r) {
          let nx, ny, pen;
          if (d > 1e-6) { nx = ex / d; ny = ey / d; pen = r - d; }
          else {          // centro dentro de la caja: salir por la cara más cercana
            const px = c.hx - Math.abs(lx), py = c.hy - Math.abs(ly);
            if (px < py) { nx = Math.sign(lx) || 1; ny = 0; pen = px + r; } else { nx = 0; ny = Math.sign(ly) || 1; pen = py + r; }
          }
          const cb = Math.cos(c.ang), sb = Math.sin(c.ang);
          this.x += (nx * cb - ny * sb) * pen; this.y += (nx * sb + ny * cb) * pen;
        }
      }
    }
  }

  actualizar(dt) {
    if (this.activo) {
      const k = this.teclas;
      let f = (k.has('w') || k.has('arrowup') ? 1 : 0) - (k.has('s') || k.has('arrowdown') ? 1 : 0);
      let s = (k.has('d') ? 1 : 0) - (k.has('a') ? 1 : 0);
      const giro = (k.has('arrowleft') ? 1 : 0) - (k.has('arrowright') ? 1 : 0);
      this.yaw += giro * 1.6 * dt;
      f -= this.joy.y; s += this.joy.x;
      const m = Math.hypot(f, s); if (m > 1) { f /= m; s /= m; }
      // adelante en Blender para yaw φ: (-sin φ, cos φ); derecha: (cos φ, sin φ)
      const fx = -Math.sin(this.yaw), fy = Math.cos(this.yaw);
      this.x += (fx * f + fy * s) * this.vel * dt;
      this.y += (fy * f - fx * s) * this.vel * dt;
      this.colisionar();
    }
    this.aplicar();
  }

  aplicar() {
    this.cam.position.set(this.x, this.ojo, -this.y);
    this.cam.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
  }
  // posición en Blender (para la lógica de proximidad)
  get pos2() { return new THREE.Vector2(this.x, this.y); }
}
