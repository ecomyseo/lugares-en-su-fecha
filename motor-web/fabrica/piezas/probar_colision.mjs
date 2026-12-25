// Anda por la zona con la misma consulta que el juego y comprueba que no se cae, no atraviesa nada y llega.
//   node probar_colision.mjs D:/dev/central-park-1981/web [datos|datos_min]
// Los recorridos van en zona.json: {"nombre", "puntos": [[x, y], ...], "desde": z, "acaba": z, "obstaculos": [[x, y]]} (puntos en coordenadas del juego).
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {Colision} from './consulta.mjs';

const web = resolve(process.argv[2] ?? '.'), datos = join(web, process.argv[3] ?? 'datos');
const zona = JSON.parse(readFileSync(join(web, 'zona.json'), 'utf8'));
const col = new Colision(JSON.parse(readFileSync(join(datos, 'colision.json'))), new Uint8Array(readFileSync(join(datos, 'colision.bin'))).slice().buffer);
let fallos = 0;
const mal = t => { fallos++; console.log('FALLO', t); };

for (const r of zona.recorridos) {
  const p = [r.puntos[0][0], r.puntos[0][1], r.desde];
  const h = col.suelo(p[0], p[1], p[2]);
  if (h === null) { mal(`${r.nombre}: no hay piso donde empieza ${p}`); continue; }
  p[2] = h;
  let andado = 0, salto = 0, zMin = h, zMax = h, llega = true;
  for (const [x, y] of r.puntos.slice(1)) {
    for (let n = 0; n < 4000; n++) {
      const dx = x - p[0], dy = y - p[1], d = Math.hypot(dx, dy);
      if (d < 0.3) break;
      const antes = p[2], avance = col.mover(p, dx / d * Math.min(d, 0.15), dy / d * Math.min(d, 0.15));
      andado += avance;
      salto = Math.max(salto, Math.abs(p[2] - antes));
      zMin = Math.min(zMin, p[2]); zMax = Math.max(zMax, p[2]);
      if (avance < 0.01) break;
    }
    if (Math.hypot(x - p[0], y - p[1]) > 1) { mal(`${r.nombre}: atascado en ${p.map(v => v.toFixed(1))} camino de ${x},${y}`); llega = false; break; }
  }
  if (llega && r.acaba !== undefined && Math.abs(p[2] - r.acaba) > 0.6) mal(`${r.nombre}: acaba a ${p[2].toFixed(2)} y se esperaba ${r.acaba}`);
  if (salto > col.escalon + 0.01) mal(`${r.nombre}: salto de ${salto.toFixed(2)} m`);
  console.log(`${r.nombre}: ${andado.toFixed(0)} m, cota ${zMin.toFixed(2)}..${zMax.toFixed(2)}, mayor escalón ${salto.toFixed(2)} m, ${llega ? 'llega' : 'NO llega'}`);
}

// contra lo sólido: desde un sitio pisable, andar recto hacia cada obstáculo no debe meterse en él
for (const o of zona.solidos ?? []) {
  const p = [o.desde[0], o.desde[1], col.suelo(o.desde[0], o.desde[1], o.desde[2]) ?? o.desde[2]];
  let cerca = Infinity;
  for (let n = 0; n < 600; n++) {
    const dx = o.centro[0] - p[0], dy = o.centro[1] - p[1], d = Math.hypot(dx, dy);
    cerca = Math.min(cerca, d);
    if (d < 0.2 || col.mover(p, dx / d * 0.15, dy / d * 0.15) < 0.01) break;
  }
  if (cerca < o.radio) mal(`${o.nombre}: se llega a ${cerca.toFixed(2)} m del centro (radio ${o.radio})`);
  else console.log(`${o.nombre}: parado a ${cerca.toFixed(2)} m del centro (radio ${o.radio})`);
}
console.log(fallos ? `${fallos} FALLOS` : 'TODO BIEN');
process.exit(fallos ? 1 : 0);
