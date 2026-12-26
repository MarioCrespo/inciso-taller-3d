// Inciso vivo: malla con rig (inciso.glb), clips de Blender y capa procedural
// (mirada hacia el visitante, giro de cuerpo, mandíbula al hablar, brillo de gafas).
// Máquina de estados por proximidad: trabajando → alerta → saludo → atento → explica → retoma.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { b2t } from './scene.js';

// Diálogos literales de la v4.2 (assets/game.js): voiceTest, home(), voiceIntro[5], voiceExplain[5], kwGuideDraw()
export const LINEAS = {
  saludo: 'Acércate. Déjame ese manuscrito. Vamos a ver qué secretos se esconden entre sus páginas.',
  saludo2: 'Tú traes las palabras. Yo pongo la cuchilla.',
  estacion: 'El recuento dice seis apariciones de banco. ¿Cuántas designan una entidad financiera? Extrae sus concordancias para averiguarlo.',
  piezas: '¡Mira, seis piezas idénticas! ¿Todas significan lo mismo?',
  vuelta: 'Lee las palabras vecinas. Si la ventana es demasiado breve, amplía el contexto. No fuerces una interpretación sin evidencias.',
};

const R_ALERTA = 1.8, R_SALUDO = 1.5, R_INTERACCION = 1.3, ENFRIAMIENTO = 45000;

export class Inciso {
  async cargar(scene, meta) {
    const gltf = await new GLTFLoader().loadAsync('assets/inciso.glb');
    this.raiz = gltf.scene;
    this.raiz.position.copy(b2t(...meta.inciso_feet));
    this.yawBase = -0.62;              // mira hacia la izquierda de la cámara, como en el canon
    this.yaw = this.yawBase;
    this.raiz.rotation.y = this.yaw;
    scene.add(this.raiz);
    this.huesos = {};
    this.raiz.traverse(o => {
      if (o.isBone) this.huesos[o.name] = o;
      if (o.isMesh) {
        o.frustumCulled = false;
        if (o.name.startsWith('Icosphere')) { o.visible = false; return; }   // auxiliar de Blender sin uso
        if (o.name.includes('lentes')) {
          o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.72, 0.32), toneMapped: false });
          this.lentes = o.material;
        } else if (o.material) {
          o.material.roughness = Math.max(0.6, o.material.roughness ?? 0.8);
          o.material.metalness = Math.min(0.2, o.material.metalness ?? 0);
          if (o.name.includes('pelo')) { o.material.color = new THREE.Color(0.86, 0.84, 0.8); o.material.roughness = 0.5; }
          if (o.name.includes('gafas')) { o.material.color = new THREE.Color(0.78, 0.55, 0.24); o.material.map = null; o.material.metalness = 0.35; o.material.roughness = 0.38; o.material.emissive = new THREE.Color(0.10, 0.06, 0.02); o.material.needsUpdate = true; }
        }
      }
    });
    // pequeño resplandor ámbar de las gafas sobre la cara
    this.brillo = new THREE.PointLight(0xffa040, 0.08, 0.35, 2);
    (this.huesos.head || this.raiz).add(this.brillo);
    this.brillo.position.set(0, 0.06, 0.08);
    // pose base de los huesos que la capa procedural modifica: se restaura cada fotograma
    // (si un clip no anima ese hueso, la rotación procedural se acumularía)
    this.base = ['neck', 'head', 'jaw'].filter(n => this.huesos[n]).map(n => [this.huesos[n], this.huesos[n].quaternion.clone()]);
    this.mixer = new THREE.AnimationMixer(this.raiz);
    this.clips = {};
    for (const c of gltf.animations) this.clips[c.name] = this.mixer.clipAction(c);
    for (const n of ['greet', 'point']) if (this.clips[n]) { this.clips[n].setLoop(THREE.LoopOnce); this.clips[n].clampWhenFinished = true; }
    this.estado = 'trabajando'; this.tEstado = 0; this.ultimoSaludo = -1e9; this.saludos = 0;
    this.mirada = { yaw: 0, pitch: 0, peso: 0 };
    this.reproducir('work', 0);
    this.tPausa = 9 + Math.random() * 6;
    return this;
  }

  reproducir(nombre, fundido = 0.45) {
    const a = this.clips[nombre]; if (!a || a === this.actual) return;
    a.reset().setEffectiveWeight(1).play();
    if (this.actual) this.actual.crossFadeTo(a, fundido, false);
    this.actual = a; this.nombreActual = nombre;
  }

  cambiar(e) { this.estado = e; this.tEstado = 0; }

  // pos2: posición del visitante en coordenadas Blender (suelo); camara: cámara Three
  actualizar(dt, t, pos2, camara, dialogo, ui) {
    const pies = new THREE.Vector2(this.raiz.position.x, -this.raiz.position.z);
    const d = pos2.distanceTo(pies);
    this.distancia = d;
    this.tEstado += dt;
    const ahora = performance.now();
    switch (this.estado) {
      case 'trabajando':
        // pausas de respiración y mirada entre golpes de cuchilla
        this.tPausa -= dt;
        if (this.tPausa < 0 && this.nombreActual === 'work') { this.reproducir('idle', 0.8); this.tPausa = 4 + Math.random() * 2; }
        else if (this.tPausa < 0) { this.reproducir('work', 0.8); this.tPausa = 10 + Math.random() * 8; }
        if (d < R_ALERTA) { this.cambiar('alerta'); this.reproducir('idle', 0.5); }
        break;
      case 'alerta':
        if (d > R_ALERTA + 0.3) { this.cambiar('retoma'); break; }
        if (d < R_SALUDO && this.tEstado > 0.6) {
          if (ahora - this.ultimoSaludo > ENFRIAMIENTO) {
            this.cambiar('saludo'); this.reproducir('greet', 0.35); this.ultimoSaludo = ahora;
            dialogo.decir(this.saludos++ === 0 ? LINEAS.saludo : LINEAS.saludo2);
          } else this.cambiar('atento');
        }
        break;
      case 'saludo':
        if (this.tEstado > 2.6) { this.cambiar('atento'); this.reproducir('idle', 0.6); }
        break;
      case 'atento':
        if (d > R_ALERTA + 0.3) { this.cambiar('retoma'); break; }
        break;
      case 'explica':
        if (this.tEstado > 2.2 && this.nombreActual === 'point') this.reproducir('explain', 0.6);
        break;
      case 'retoma':
        this.reproducir('work', 0.9); this.cambiar('trabajando'); this.tPausa = 8 + Math.random() * 6;
        break;
    }
    const atento = ['alerta', 'saludo', 'atento', 'explica'].includes(this.estado);
    // giro del cuerpo: parcialmente hacia el visitante (±60° sobre la orientación de trabajo)
    const v = new THREE.Vector3().subVectors(camara.position, this.raiz.position);
    const yawObj = Math.atan2(v.x, v.z);
    let delta = THREE.MathUtils.euclideanModulo(yawObj - this.yawBase + Math.PI, Math.PI * 2) - Math.PI;
    delta = THREE.MathUtils.clamp(delta, -1.05, 1.05);
    const yawDeseado = atento ? this.yawBase + delta * 0.65 : this.yawBase;
    this.yaw += (yawDeseado - this.yaw) * Math.min(1, dt * (atento ? 2.2 : 1.2));
    this.raiz.rotation.y = this.yaw;
    for (const [h, q] of this.base) h.quaternion.copy(q);
    this.mixer.update(dt);
    this.raiz.updateMatrixWorld(true);
    // mirada procedural (cuello 40 %, cabeza 60 %) hacia la cámara
    const cabeza = this.huesos.head, cuello = this.huesos.neck;
    if (cabeza && cuello) {
      const pc = cabeza.getWorldPosition(new THREE.Vector3());
      const loc = camara.position.clone().sub(pc).applyQuaternion(this.raiz.getWorldQuaternion(new THREE.Quaternion()).invert());
      const yawM = THREE.MathUtils.clamp(Math.atan2(loc.x, loc.z), -1.0, 1.0);
      const pitchM = THREE.MathUtils.clamp(Math.atan2(loc.y, Math.hypot(loc.x, loc.z)), -0.45, 0.6);
      const pesoObj = atento && this.estado !== 'explica' ? 1 : (this.estado === 'explica' ? 0.5 : 0);
      const k = Math.min(1, dt * 4);
      this.mirada.peso += (pesoObj - this.mirada.peso) * k;
      this.mirada.yaw += (yawM - this.mirada.yaw) * k;
      this.mirada.pitch += (pitchM + 0.25 - this.mirada.pitch) * k;   // +0.25: compensa la cabeza encorvada
      const w = this.mirada.peso;
      if (w > 0.01 && this.mirarActivo !== false) {
        const arriba = new THREE.Vector3(0, 1, 0);
        const lado = new THREE.Vector3(1, 0, 0).applyQuaternion(this.raiz.quaternion);
        for (const [b, f] of [[cuello, 0.4], [cabeza, 0.6]]) {
          rotarMundo(b, arriba, this.mirada.yaw * w * f);
          rotarMundo(b, lado, -this.mirada.pitch * w * f);
        }
      }
      // mandíbula al hablar
      const jaw = this.huesos.jaw;
      if (jaw && dialogo.hablando) {
        const lado = new THREE.Vector3(1, 0, 0).applyQuaternion(this.raiz.quaternion);
        const ab = 0.07 * Math.abs(Math.sin(t * 13.0) * Math.sin(t * 5.3 + 1.0));
        rotarMundo(jaw, lado, ab);
      }
    }
    // gafas: brillo vivo
    if (this.lentes) {
      const pulso = 0.92 + 0.08 * Math.sin(t * 1.3) + (dialogo.hablando ? 0.12 * Math.abs(Math.sin(t * 9)) : 0);
      this.lentes.color.setRGB(1.0 * pulso, 0.64 * pulso, 0.24 * pulso);
      this.brillo.intensity = 0.06 * pulso;
    }
    return { cerca: d < R_INTERACCION && atento, distancia: d };
  }

  explicar(dialogo) {
    this.cambiar('explica'); this.reproducir('point', 0.35);
    dialogo.decir(LINEAS.estacion);
  }
  volver(dialogo) {
    this.cambiar('atento'); this.reproducir('idle', 0.6);
    dialogo.decir(LINEAS.vuelta);
  }
  reaccionar(dialogo, texto) {
    // réplica del juego (línea de Inciso en la v4.2) → subtítulo y gesto
    if (this.estado === 'explica') this.reproducir(Math.random() < 0.5 ? 'explain' : 'idle', 0.5);
  }
}

const _q = new THREE.Quaternion(), _pq = new THREE.Quaternion();
function rotarMundo(hueso, eje, ang) {
  hueso.parent.getWorldQuaternion(_pq);
  _q.setFromAxisAngle(eje, ang);
  const loc = _pq.clone().invert().multiply(_q).multiply(_pq);
  hueso.quaternion.premultiply(loc);
  hueso.updateMatrixWorld(true);
}
