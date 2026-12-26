// Lo que tools/caminar.py le pide al motor, sin tocarlo y sin navegador. Lee las mallas de <raíz>/salida y
//   node tools/caminar_rejilla.mjs rejilla <raíz> <zona.json> <carpeta>     monta colision.bin y colision.json igual que la fábrica
//   node tools/caminar_rejilla.mjs sondas  <raíz> <puntos.json> <salida.json>   qué hay en cada punto [x, y, z]: suelos, cosas macizas y tronco
import {existsSync, mkdirSync, readFileSync, writeFileSync, readdirSync, statSync} from 'node:fs';
import {join} from 'node:path';
import os from 'node:os';
import {rejillaGrande} from 'file:///D:/dev/motor-web/fabrica/piezas/colision_grande.mjs';
import {rasterizar} from 'file:///D:/dev/motor-web/fabrica/piezas/colision.mjs';

os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL);
const [modo, RAIZ, arg, destino] = process.argv.slice(2);
const SALIDA = join(RAIZ, 'salida');
const leer = f => JSON.parse(readFileSync(f, 'utf8').replace(/^\uFEFF/, ''));
const casa = (patrones, clave) => (patrones ?? []).some(p => clave.startsWith(p));

const materiales = {}, mallas = [];
for (const pieza of readdirSync(SALIDA).sort()) {
  const d = join(SALIDA, pieza);
  if (!statSync(d).isDirectory() || !existsSync(join(d, 'instancias.json'))) continue;
  const inst = leer(join(d, 'instancias.json'));
  if (existsSync(join(d, 'materiales.json'))) Object.assign(materiales, leer(join(d, 'materiales.json')));
  for (const [nombre, todas] of Object.entries(inst.instancias ?? {})) {
    const f = join(d, nombre + '.glb');
    if (todas.length && existsSync(f)) mallas.push({clave: `${pieza}/${nombre}`, f, todas, info: inst.mallas?.[nombre] ?? {}});
  }
}

/** Primitivas de un GLB sin comprimir: posiciones, índices y nombre del material. */
function primitivas(f) {
  const b = readFileSync(f), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), ini = 28 + n;
  const acceso = k => {
    const a = j.accessors[k], v = j.bufferViews[a.bufferView], N = {SCALAR: 1, VEC3: 3}[a.type];
    const [Tipo, t] = {5126: [Float32Array, 4], 5125: [Uint32Array, 4], 5123: [Uint16Array, 2], 5121: [Uint8Array, 1]}[a.componentType];
    const desde = b.byteOffset + ini + (v.byteOffset ?? 0) + (a.byteOffset ?? 0), salto = v.byteStride ?? N * t;
    if (salto === N * t) return new Tipo(b.buffer.slice(desde, desde + a.count * N * t));
    const out = new Tipo(a.count * N);
    for (let i = 0; i < a.count; i++) out.set(new Tipo(b.buffer.slice(desde + i * salto, desde + i * salto + N * t)), i * N);
    return out;
  };
  return (j.meshes ?? []).flatMap(me => me.primitives).map(p => {
    const pos = acceso(p.attributes.POSITION);
    return {pos, idx: p.indices === undefined ? Uint32Array.from({length: pos.length / 3}, (_, i) => i) : acceso(p.indices),
      ranura: j.materials?.[p.material]?.name, caja: j.accessors[p.attributes.POSITION]};
  });
}

/** Triángulos en el mundo (x, y, z arriba) de una malla en una de sus puestas. */
function* triangulos(prims, [x, y, z, giro = 0, e = 1]) {
  const c = Math.cos(giro * Math.PI / 180), s = Math.sin(giro * Math.PI / 180), t = new Array(9);
  for (const g of prims) for (let k = 0; k < g.idx.length; k += 3) {
    for (let v = 0; v < 3; v++) {
      const a = g.idx[k + v] * 3, u = g.pos[a] * e, w = -g.pos[a + 2] * e;
      t[v * 3] = x + u * c - w * s; t[v * 3 + 1] = y + u * s + w * c; t[v * 3 + 2] = z + g.pos[a + 1] * e;
    }
    yield {t: t.slice(), ranura: g.ranura};
  }
}
function normalZ(t) {
  const ux = t[3] - t[0], uy = t[4] - t[1], uz = t[5] - t[2], vx = t[6] - t[0], vy = t[7] - t[1], vz = t[8] - t[2];
  const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  return z / (Math.hypot(x, y, z) || 1);
}

if (modo === 'rejilla') {
  const Z = leer(arg), F = Z.fabrica, LIM = Z.limite;
  const G = rejillaGrande({limite: LIM, paso: F.colision.paso, capas: F.colision.capas, z0: Z.centro[2], inicio: Z.inicio, vetos: F.vetos});
  const vivas = mallas.filter(m => !casa(F.fuera, m.clave));
  const troncos = m => casa(F.troncos.mallas, m.clave);
  for (const m of vivas) {
    if (troncos(m) || !casa(F.suelo, m.clave)) continue;
    const pr = primitivas(m.f);
    for (const p of m.todas) for (const {t, ranura} of triangulos(pr, p)) materiales[ranura]?.tipo === 'agua' ? G.agua(t) : G.suelo(t);
  }
  for (const [a, b, c, d] of F.rampas ?? []) { G.suelo([...a, ...b, ...c]); G.suelo([...a, ...c, ...d]); }
  for (const m of vivas) {
    if (troncos(m)) {
      const alto = Math.max(...primitivas(m.f).map(g => g.caja.max[1])) - Math.min(...primitivas(m.f).map(g => g.caja.min[1]));
      if (alto >= F.troncos.alto_min) for (const p of m.todas) G.circulo(p[0], p[1], F.troncos.radio * (p[4] ?? 1), p[2], p[2] + 1.5);
      continue;
    }
    if (casa(F.suelo, m.clave)) continue;
    const dura = (m.info.colision ?? 'ninguna') !== 'ninguna';
    const pr = primitivas(m.f);
    if (!dura && !pr.some(g => materiales[g.ranura]?.tipo === 'agua')) continue;
    for (const p of m.todas) for (const {t, ranura} of triangulos(pr, p)) {
      if (materiales[ranura]?.tipo === 'agua') G.agua(t);
      else if (dura) G.obstaculo(t);
    }
  }
  const col = G.terminar();
  mkdirSync(destino, {recursive: true});
  writeFileSync(join(destino, 'colision.bin'), col.bin);
  writeFileSync(join(destino, 'colision.json'), JSON.stringify(col.json));
  console.log(`${col.casillas} casillas con piso (${Math.round(col.casillas * col.json.paso ** 2)} m2), ${col.sueltas} a las que no se llega`);
} else {
  // sondas: rejilla de 1 m sobre los puntos para no mirar cada triángulo contra todos
  const P = leer(arg), R = 0.25, cubos = new Map();
  P.forEach(([x, y], i) => { const k = `${Math.floor(x)},${Math.floor(y)}`; let l = cubos.get(k); if (!l) cubos.set(k, l = []); l.push(i); });
  const res = P.map(() => ({s: {}, m: {}}));
  let xm = 1e9, xM = -1e9, ym = 1e9, yM = -1e9;
  for (const [x, y] of P) { xm = Math.min(xm, x); xM = Math.max(xM, x); ym = Math.min(ym, y); yM = Math.max(yM, y); }
  const recortar = (pol, z, arriba) => {                       // la parte del polígono por encima (o debajo) de z
    const out = [];
    for (let i = 0; i < pol.length; i++) {
      const a = pol[i], b = pol[(i + 1) % pol.length], da = arriba ? a[2] - z : z - a[2], db = arriba ? b[2] - z : z - b[2];
      if (da >= 0) out.push(a);
      if (da * db < 0) { const u = da / (da - db); out.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]); }
    }
    return out;
  };
  const lejos = (x, y, pol) => {                               // distancia en planta de (x, y) al polígono
    let d = 1e9, dentro = false;
    for (let i = 0; i < pol.length; i++) {
      const [ax, ay] = pol[i], [bx, by] = pol[(i + 1) % pol.length], dx = bx - ax, dy = by - ay;
      const u = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
      d = Math.min(d, Math.hypot(x - ax - u * dx, y - ay - u * dy));
      if ((ay > y) !== (by > y) && x < ax + (y - ay) * dx / dy) dentro = !dentro;
    }
    return dentro ? 0 : d;
  };
  for (const m of mallas) {
    const pr = primitivas(m.f), tronco = m.clave.startsWith('arboles/'), dura = (m.info.colision ?? 'ninguna') !== 'ninguna';
    const radio = Math.max(...pr.map(g => Math.hypot(Math.max(-g.caja.min[0], g.caja.max[0]), Math.max(-g.caja.min[2], g.caja.max[2]))));
    for (const p of m.todas) {
      const r = radio * (p[4] ?? 1) + 1;
      if (p[0] + r < xm || p[0] - r > xM || p[1] + r < ym || p[1] - r > yM) continue;
      if (tronco) {
        P.forEach(([x, y], i) => { if (Math.hypot(x - p[0], y - p[1]) < 0.3 * (p[4] ?? 1)) res[i].m[m.clave] = 1; });
        continue;
      }
      for (const {t, ranura} of triangulos(pr, p)) {
        if (materiales[ranura]?.tipo === 'agua') continue;
        const x0 = Math.floor(Math.min(t[0], t[3], t[6]) - R), x1 = Math.floor(Math.max(t[0], t[3], t[6]) + R);
        const y0 = Math.floor(Math.min(t[1], t[4], t[7]) - R), y1 = Math.floor(Math.max(t[1], t[4], t[7]) + R);
        if (x1 < xm - 1 || x0 > xM + 1 || y1 < ym - 1 || y0 > yM + 1 || (x1 - x0) * (y1 - y0) > 4e4) continue;
        let n;
        for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++) for (const i of cubos.get(`${cx},${cy}`) ?? []) {
          const [x, y, z] = P[i];
          n ??= normalZ(t);
          const pol = [[t[0], t[1], t[2]], [t[3], t[4], t[5]], [t[6], t[7], t[8]]];
          if (n > 0.7) {                                       // suelo: el que cubre el punto
            const d = (t[4] - t[7]) * (t[0] - t[6]) + (t[6] - t[3]) * (t[1] - t[7]);
            const u = ((t[4] - t[7]) * (x - t[6]) + (t[6] - t[3]) * (y - t[7])) / d, v = ((t[7] - t[1]) * (x - t[6]) + (t[0] - t[6]) * (y - t[7])) / d;
            if (u >= -1e-4 && v >= -1e-4 && u + v <= 1.0001) {
              const h = u * t[2] + v * t[5] + (1 - u - v) * t[8];
              if (Math.abs(h - z) < 1.7) (res[i].s[m.clave] ??= []).push(+h.toFixed(3));
            }
          }
          // algo entre la rodilla y la cabeza a menos de R del eje del cuerpo
          const q = recortar(recortar(pol, z + 0.45, true), z + 1.65, false);
          if (q.length >= 3 && lejos(x, y, q) < R) res[i].m[m.clave] = dura ? 1 : 0;
        }
      }
    }
  }
  writeFileSync(destino, JSON.stringify(res));
}
