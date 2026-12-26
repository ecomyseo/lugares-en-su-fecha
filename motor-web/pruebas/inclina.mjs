// node pruebas/inclina.mjs : una copia inclinada queda igual fundida en un lote (fábrica) que puesta por el motor (escena.js), y en el suelo donde toca.
import {readFileSync} from 'node:fs';
import * as THREE from '../node_modules/three/build/three.module.js';

const lee = f => readFileSync(new URL(f, import.meta.url), 'utf8');
const fabrica = lee('../fabrica/piezas/fabrica.mjs'), escena = lee('../src/motor/escena.js');
const girar = new Function(fabrica.match(/function girar\(i\) \{[\s\S]*?\n\}/)[0] + '\nreturn girar;')();
const trozo = escena.match(/q\.setFromAxisAngle\(eje, giro\);[\s\S]*?base\.compose\(.*?\);/)[0];
const motor = new Function('THREE', 'x', 'y', 'z', 'giro', 'escala', 'cabeceo', 'alabeo',
	`const q = new THREE.Quaternion(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), eje = new THREE.Vector3(0, 1, 0), pos = new THREE.Vector3(), s = new THREE.Vector3(), base = new THREE.Matrix4();\n${trozo}\nreturn base;`);

let mal = 0;
const cerca = (a, b, que) => { if (!a.every((v, k) => Math.abs(v - b[k]) < 1e-6)) { mal++; console.log('MAL', que, a, b); } };
const R = Math.PI / 180;
for (const i of [[0, 0, 0, 0, 1], [3, -2, 5, 37, 1], [0, 0, 0, 0, 1, 10, 0], [0, 0, 0, 0, 1, 0, 6], [12, 7, 3, -145, 1.2, 8, -4]]) {
	const M = girar(i), B = motor(THREE, i[0], i[1], i[2], i[3] * R, i[4], (i[5] ?? 0) * R, (i[6] ?? 0) * R);
	for (const v of [[1, 0, 0], [0, 1, 0], [0, 0, 1], [2.1, 0.4, -0.8]]) {
		const p = v.map(q => q * i[4]);
		const f = [0, 3, 6].map((k, n) => p[0] * M[k] + p[1] * M[k + 1] + p[2] * M[k + 2] + [i[0], i[2], -i[1]][n]);
		cerca(f, new THREE.Vector3(...v).applyMatrix4(B).toArray(), `copia ${i}`);
	}
}
// el signo: con cabeceo sube el morro (+x) y con alabeo el costado izquierdo (+y del juego, -Z de three)
if (!(girar([0, 0, 0, 0, 1, 10, 0])[3] > 0.17)) { mal++; console.log('MAL: el cabeceo no sube el morro'); }
if (!(-girar([0, 0, 0, 0, 1, 0, 10])[5] > 0.17)) { mal++; console.log('MAL: el alabeo no sube el costado izquierdo'); }
console.log(mal ? `FALLAN ${mal}` : 'bien: fábrica y motor inclinan igual');
process.exit(mal ? 1 : 0);
