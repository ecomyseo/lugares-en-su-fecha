// node src/mandos/pruebas/marcas.mjs [carpeta web]
// Rumbo y distancia de cada marca (metros del juego + desvío) frente al geodésico de Vincenty, y la proyección con una cámara de three.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { PerspectiveCamera, Vector3 } from '../../../vendor/three/three.module.js';
import { proyectar, ancla, repartir, agrupar, caida } from '../marcas.js';

const web = process.argv[2] || 'D:/dev/verrazano-1980/web';
const { origen, marcas } = JSON.parse(readFileSync(web + '/mandos/marcas.json', 'utf8'));
const zona = JSON.parse(readFileSync(web + '/zona.json', 'utf8'));
const R = Math.PI / 180;

function vincenty(a, b) {
  const A = 6378137, f = 1 / 298.257223563, B = A * (1 - f), L = (b.lon - a.lon) * R;
  const u1 = Math.atan((1 - f) * Math.tan(a.lat * R)), u2 = Math.atan((1 - f) * Math.tan(b.lat * R));
  const s1 = Math.sin(u1), c1 = Math.cos(u1), s2 = Math.sin(u2), c2 = Math.cos(u2);
  let l = L, ss, cs, s, ca2, cm;
  for (let i = 0; i < 50; i++) {
    const sl = Math.sin(l), cl = Math.cos(l);
    ss = Math.hypot(c2 * sl, c1 * s2 - s1 * c2 * cl);
    cs = s1 * s2 + c1 * c2 * cl;
    s = Math.atan2(ss, cs);
    const sa = c1 * c2 * sl / ss;
    ca2 = 1 - sa * sa;
    cm = cs - 2 * s1 * s2 / ca2;
    const C = f / 16 * ca2 * (4 + f * (4 - 3 * ca2));
    l = L + (1 - C) * f * sa * (s + C * ss * (cm + C * cs * (2 * cm * cm - 1)));
  }
  const u = ca2 * (A * A - B * B) / (B * B);
  const K = 1 + u / 16384 * (4096 + u * (-768 + u * (320 - 175 * u))), M = u / 1024 * (256 + u * (-128 + u * (74 - 47 * u)));
  const ds = M * ss * (cm + M / 4 * (cs * (2 * cm * cm - 1) - M / 6 * cm * (4 * ss * ss - 3) * (4 * cm * cm - 3)));
  const rumbo = Math.atan2(c2 * Math.sin(l), c1 * s2 - s1 * c2 * Math.cos(l)) / R;
  return { d: B * K * (s - ds), rumbo: (rumbo + 360) % 360 };
}

const centro = zona.centro, camara = new PerspectiveCamera(46.7, 16 / 9, 0.1, 18000);
console.log('marca            rumbo juego  geodésico   dist juego  geodésica');
for (const m of marcas) {
  const g = vincenty(origen, m), rumbo = (Math.atan2(m.x, m.y) / R + zona.desvio + 360) % 360, d = Math.hypot(m.x, m.y);
  console.log(m.id.padEnd(15), rumbo.toFixed(2).padStart(8), g.rumbo.toFixed(2).padStart(10), d.toFixed(0).padStart(12), g.d.toFixed(0).padStart(10));
  const giro = Math.abs((rumbo - g.rumbo + 540) % 360 - 180);
  // a menos de 100 m manda el redondeo de las coordenadas
  assert(giro < (g.d < 100 ? 0.3 : 0.1), `${m.id}: rumbo ${rumbo} frente a ${g.rumbo}`);
  assert(Math.abs(d - g.d) < Math.max(0.3, g.d * 0.001), `${m.id}: distancia ${d} frente a ${g.d}`);

  // mirando de frente a la marca sale en el centro; de espaldas, nunca
  const ojo = { x: 0, y: 1.6, z: 0 }, { p } = ancla(m, centro, ojo);
  camara.position.set(ojo.x, ojo.y, ojo.z);
  camara.lookAt(new Vector3(...p));
  camara.updateMatrixWorld();
  const q = proyectar(p, camara.matrixWorldInverse.elements, camara.projectionMatrix.elements, 1600, 900);
  assert(q && Math.abs(q[0] - 800) < 0.5 && Math.abs(q[1] - 450) < 0.5, `${m.id}: de frente sale en ${q}`);
  camara.rotateY(Math.PI);
  camara.updateMatrixWorld();
  assert.equal(proyectar(p, camara.matrixWorldInverse.elements, camara.projectionMatrix.elements, 1600, 900), null, `${m.id}: sale por detrás`);
}
assert(Math.abs(caida(10000) - 6.83) < 0.1);
const sube = repartir([{ x: 100, y: 500, an: 80, al: 60 }, { x: 110, y: 500, an: 80, al: 60 }]);
assert(sube[0] === 14 && sube[1] >= 14 + 60, 'dos marcas juntas se pisan: ' + sube);
const g = agrupar([{ grupo: 'G', x: 10 }, { grupo: 'G', x: 40 }, { grupo: 'G', x: 500 }, { x: 12 }, { grupo: 'G', x: 20, mirada: true }]);
assert.deepEqual(g, ['G (2)', '', 'G (1)', null, null]);
assert.equal(repartir([{ x: 100, y: 40, an: 80, al: 60, fija: true }], [[0, 0, 400, 90]])[0], 14, 'el grupo se cae sin sitio');
// los principales van antes que las islas en el fichero: al repartir, mandan
assert(marcas.findIndex(m => m.grupo) > marcas.findLastIndex(m => m.nivel === 1), 'una isla se cuela delante de un lugar principal');
// desde el centro, a la altura de los ojos y girando: cada isla se ve con su nombre o contada en un «grupo (n)»
const islas = marcas.filter(m => m.grupo);
assert(islas.every(m => Math.hypot(m.x, m.y) < 60000), 'hay una isla a más de 60 km');
for (let giro = 0; giro < 360; giro += 15) {
  camara.position.set(0, 1.6, 0);
  camara.rotation.set(0, -giro * R, 0);
  camara.updateMatrixWorld();
  const ven = islas.flatMap(m => {
    const q = proyectar(ancla(m, centro, camara.position).p, camara.matrixWorldInverse.elements, camara.projectionMatrix.elements, 1600, 900);
    return q ? [{ grupo: m.grupo, x: q[0], mirada: Math.hypot(q[0] - 800, q[1] - 450) < 160 }] : [];
  });
  const t = agrupar(ven), contadas = t.reduce((s, v) => s + (v ? +v.match(/\((\d+)\)/)[1] : 0), 0);
  assert.equal(contadas + ven.filter(v => v.mirada).length, ven.length, 'islas sin anunciar mirando a ' + giro);
}
console.log(`Bien: ${marcas.length} marcas.`);
