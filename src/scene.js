// Escenario estático: lab.glb (texturas horneadas: proyección del canon + propuesta para lo oculto),
// luces para el personaje, cono de luz de la lámpara, motas de polvo y niebla azul petróleo.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Conversión Blender (x, y, z) → Three (x, z, -y)
export const b2t = (x, y, z) => new THREE.Vector3(x, z, -y);

function gradiente(size, stops) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d'), r = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [p, col] of stops) r.addColorStop(p, col);
  g.fillStyle = r; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export async function cargarEscena(scene, meta, onProgress) {
  const loader = new GLTFLoader();
  const gltf = await loader.loadAsync('assets/lab.glb', e => onProgress?.(e.total ? e.loaded / e.total : 0));
  const lab = gltf.scene;
  const texturas = [];
  lab.traverse(o => {
    if (!o.isMesh) return;
    const src = o.material;
    if (o.name.startsWith('bombilla')) {
      o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.78, 0.45) });
    } else if (o.name.startsWith('TH_')) {
      o.material = new THREE.MeshBasicMaterial({ color: o.name.includes('jaula') ? 0x3a2e22 : 0x1c1813 });
    } else if (src && src.map) {
      src.map.colorSpace = THREE.SRGBColorSpace;
      src.map.anisotropy = 4;
      texturas.push(src.map);
      o.material = new THREE.MeshBasicMaterial({ map: src.map });
      // zona no visible en el canon (propuesta): algo más de exposición para que sea legible
      if (o.name.startsWith('SM_oculto')) o.material.color.setScalar(1.7);   // iluminación horneada: sin luces en tiempo real
    }
    o.matrixAutoUpdate = false; o.updateMatrix();
  });
  scene.add(lab);

  // Niebla: solo a distancia (el canon ya trae su bruma pintada en primer plano)
  scene.fog = new THREE.Fog(0x08131d, 5.5, 17);
  scene.background = new THREE.Color(0x05090e);

  // Luces que solo afectan al personaje (el escenario es MeshBasic)
  const L = meta.lamp1;
  const lampara = new THREE.PointLight(0xffb066, 7.5, 5.0, 1.4);
  lampara.position.copy(b2t(L[0], L[1], L[2]));
  scene.add(lampara);
  const hemi = new THREE.HemisphereLight(0x8094aa, 0x4a2e18, 1.7); scene.add(hemi);
  const relleno = new THREE.DirectionalLight(0x8fb2d6, 1.3); relleno.position.set(-2, 2.2, 1.5); scene.add(relleno);
  const contra = new THREE.DirectionalLight(0xffc27a, 1.6); contra.position.set(1.0, 3.0, -4.0); scene.add(contra);
  // luz clave cálida sobre el personaje: la lámpara rebota en el banco y el papel hacia la cara (como en el canon)
  const piesK = b2t(...meta.inciso_feet);
  const clave = new THREE.DirectionalLight(0xffc68a, 1.5);
  clave.position.copy(piesK).add(new THREE.Vector3(-0.6, 0.9, 1.4)); clave.target.position.copy(piesK); scene.add(clave, clave.target);

  // Halo de la bombilla
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({
    map: gradiente(128, [[0, 'rgba(255,214,150,0.95)'], [0.25, 'rgba(255,170,80,0.45)'], [1, 'rgba(255,140,40,0)']]),
    blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
  halo.position.copy(lampara.position); halo.scale.set(0.55, 0.55, 1); scene.add(halo);
  const L2 = meta.lamp2;
  const halo2 = halo.clone(); halo2.position.copy(b2t(L2[0], L2[1], L2[2])); halo2.scale.set(0.35, 0.35, 1); scene.add(halo2);

  // Cono de luz volumétrico falso (aditivo, muy tenue)
  const altoCono = 1.05;
  const conoGeo = new THREE.ConeGeometry(0.55, altoCono, 40, 1, true);
  conoGeo.translate(0, -altoCono / 2, 0);
  const conoMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uTiempo: { value: 0 }, uFuerza: { value: 0.11 } },
    vertexShader: `varying float vY; varying vec3 vN; varying vec3 vV;
      void main(){ vY = position.y; vec4 mv = modelViewMatrix*vec4(position,1.0);
      vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying float vY; varying vec3 vN; varying vec3 vV; uniform float uTiempo; uniform float uFuerza;
      void main(){ float t = clamp(-vY/${altoCono.toFixed(2)},0.0,1.0);
      float borde = pow(abs(dot(vN,vV)),1.5);
      float a = (1.0-t)*borde*uFuerza*(0.92+0.08*sin(uTiempo*1.7));
      gl_FragColor = vec4(vec3(1.0,0.72,0.38)*a, a); }`
  });
  const cono = new THREE.Mesh(conoGeo, conoMat);
  cono.position.copy(lampara.position);
  // inclinado hacia Inciso (la luz del canon cae en diagonal sobre él)
  const pies = b2t(...meta.inciso_feet);
  const dir = pies.clone().add(new THREE.Vector3(0, 0.25, 0)).sub(lampara.position).normalize();
  cono.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);
  scene.add(cono);

  // Motas de polvo dentro del cono
  const N = 160, pos = new Float32Array(N * 3), sem = new Float32Array(N);
  for (let i = 0; i < N; i++) {
    const t = Math.random(), r = Math.random() * 0.45 * t;
    const a = Math.random() * Math.PI * 2;
    const p = new THREE.Vector3(Math.cos(a) * r, -t * altoCono, Math.sin(a) * r).applyQuaternion(cono.quaternion).add(cono.position);
    pos.set([p.x, p.y, p.z], i * 3); sem[i] = Math.random() * 100;
  }
  const polvoGeo = new THREE.BufferGeometry();
  polvoGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  polvoGeo.setAttribute('aSem', new THREE.BufferAttribute(sem, 1));
  const polvoMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTiempo: { value: 0 }, uPx: { value: window.devicePixelRatio || 1 } },
    vertexShader: `attribute float aSem; uniform float uTiempo; uniform float uPx; varying float vA;
      void main(){ vec3 p = position + vec3(sin(uTiempo*0.21+aSem)*0.03, sin(uTiempo*0.13+aSem*1.7)*0.04, cos(uTiempo*0.17+aSem)*0.03);
      vec4 mv = modelViewMatrix*vec4(p,1.0); gl_PointSize = uPx*7.0/(-mv.z); vA = 0.35+0.35*sin(uTiempo*0.8+aSem);
      gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying float vA; void main(){ float d = length(gl_PointCoord-0.5); float a = smoothstep(0.5,0.0,d)*vA*0.6;
      gl_FragColor = vec4(vec3(1.0,0.8,0.5)*a, a); }`
  });
  const polvo = new THREE.Points(polvoGeo, polvoMat); scene.add(polvo);

  return {
    lab, texturas, lampara,
    actualizar(t, reducido) {
      conoMat.uniforms.uTiempo.value = t; polvoMat.uniforms.uTiempo.value = reducido ? 0 : t;
      lampara.intensity = 7.5 * (reducido ? 1 : 0.97 + 0.03 * Math.sin(t * 2.3) * Math.sin(t * 0.7));
    }
  };
}
