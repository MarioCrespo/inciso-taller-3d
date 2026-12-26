// Copia los módulos de three necesarios a vendor/ (el sitio funciona sin CDN ni conexión).
import { cpSync, mkdirSync, readFileSync } from 'node:fs';
const v = JSON.parse(readFileSync('node_modules/three/package.json', 'utf8')).version;
const files = [
  ['build/three.module.js', 'three.module.js'],
  ['build/three.core.js', 'three.core.js'],
  ['examples/jsm/loaders/GLTFLoader.js', 'addons/loaders/GLTFLoader.js'],
  ['examples/jsm/utils/BufferGeometryUtils.js', 'addons/utils/BufferGeometryUtils.js'],
  ['examples/jsm/utils/SkeletonUtils.js', 'addons/utils/SkeletonUtils.js'],
  ['LICENSE', 'LICENSE'],
];
for (const [src, dst] of files) {
  mkdirSync(('vendor/three/' + dst).split('/').slice(0, -1).join('/'), { recursive: true });
  cpSync('node_modules/three/' + src, 'vendor/three/' + dst);
}
console.log('three', v, 'copiado a vendor/three');
