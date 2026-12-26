// salida/<pieza>/ -> web/datos/ (mundo.json, mallas, instancias, texturas KTX2, colisión y alturas), según web/zona.json.
//   node fabrica.mjs D:/dev/central-park-1981/web [--min]        (--min: la muestra pequeña, en datos_min/)
import {existsSync, mkdirSync, readFileSync, writeFileSync, readdirSync, rmSync, statSync, openSync, readSync, closeSync} from 'node:fs';
import {join, resolve, basename} from 'node:path';
import {spawnSync} from 'node:child_process';
import {zstdCompressSync, constants} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import os from 'node:os';
import {Document, NodeIO, Logger} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {weld, meshopt} from '@gltf-transform/functions';
import {MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier} from 'meshoptimizer';
import {createDefaultContainer, write as escribirKtx} from 'ktx-parse';
import {construir, rasterizar, dentro} from './colision.mjs';
import {rejillaGrande} from './colision_grande.mjs';

os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL);
const AQUI = fileURLToPath(new URL('.', import.meta.url));
const WEB = resolve(process.argv[2] ?? '.');
const MIN = process.argv.includes('--min');
const PROYECTO = resolve(WEB, '..');
const SALIDA = join(PROYECTO, 'salida');
const Z = leer(join(WEB, 'zona.json'));
const F = Z.fabrica;
const DATOS = join(WEB, MIN ? 'datos_min' : 'datos');
const [CX, CY, CZ] = Z.centro;
const AVISOS = [];
const avisar = t => { AVISOS.push(t); console.log('AVISO', t); };

function leer(f) { return JSON.parse(readFileSync(f, 'utf8').replace(/^﻿/, '')); }
function cabecera(f) {                       // el JSON de un GLB sin leer lo demás
  const d = openSync(f, 'r'), b = Buffer.alloc(20);
  readSync(d, b, 0, 20, 0);
  const j = Buffer.alloc(b.readUInt32LE(12));
  readSync(d, j, 0, j.length, 20);
  closeSync(d);
  return JSON.parse(j);
}
const casa = (patrones, clave) => (patrones ?? []).some(p => clave.startsWith(p));
const porPrefijo = (tabla, clave, defecto) => Object.entries(tabla ?? {}).find(([p]) => clave.startsWith(p))?.[1] ?? defecto;

// ---------------------------------------------------------------- geometría del plano
const LIM = Z.limite;
function distPunto(px, py, [x0, y0, x1, y1]) { return Math.hypot(Math.max(x0 - px, 0, px - x1), Math.max(y0 - py, 0, py - y1)); }
function distSegmento(px, py, [ax, ay], [bx, by]) {
  const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}
/** Distancia en planta de la zona por la que se anda a un rectángulo. */
function distAndar(r) {
  const [x0, y0, x1, y1] = r;
  if (LIM.some(([x, y]) => x >= x0 && x <= x1 && y >= y0 && y <= y1) || dentro(LIM, (x0 + x1) / 2, (y0 + y1) / 2)) return 0;
  let m = Math.min(...LIM.map(([x, y]) => distPunto(x, y, r)));
  for (const [x, y] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) {
    if (dentro(LIM, x, y)) return 0;
    for (let i = 0; i < LIM.length; i++) m = Math.min(m, distSegmento(x, y, LIM[i], LIM[(i + 1) % LIM.length]));
  }
  return m;
}

// ---------------------------------------------------------------- piezas
const materiales = {}, mallas = [];
for (const pieza of readdirSync(SALIDA).sort()) {
  if (!statSync(join(SALIDA, pieza)).isDirectory()) continue;
  const fi = join(SALIDA, pieza, 'instancias.json');
  if (!existsSync(fi)) { // una carpeta sin mallas (los dibujos del plano) no es una pieza
    if (readdirSync(join(SALIDA, pieza)).some((f) => f.endsWith(".glb"))) avisar(`${pieza} sin instancias.json: no entra`);
    continue;
  }
  const inst = leer(fi);
  const fm = join(SALIDA, pieza, 'materiales.json');
  for (const [r, d] of Object.entries(existsSync(fm) ? leer(fm) : {})) materiales[r] = {...d, pieza};
  const nombres = new Set([...Object.keys(inst.mallas ?? {}), ...Object.keys(inst.instancias ?? {})]);
  for (const nombre of nombres) {
    const colores = inst.colores?.[nombre];            // el color de chapa de cada coche viaja pegado a su copia
    const todas = (inst.instancias?.[nombre] ?? []).map((i, k) => colores?.[k] ? Object.assign([...i], {chapa: colores[k]}) : i);
    mallas.push({pieza, nombre, clave: `${pieza}/${nombre}`, info: inst.mallas?.[nombre] ?? {}, todas});
  }
}

/** Niveles que hay en disco, con sus triángulos, y la caja del nivel 0 en ejes del juego (locales). */
function mirar(m) {
  m.niveles = [];
  const caja = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
  for (const suf of ['', '_lod1', '_lod2']) {
    const f = join(SALIDA, m.pieza, m.nombre + suf + '.glb');
    if (!existsSync(f)) { if (!suf) return false; continue; }
    const j = cabecera(f);
    let tri = 0;
    for (const me of j.meshes) for (const p of me.primitives) {
      const a = j.accessors[p.attributes.POSITION];
      tri += j.accessors[p.indices ?? p.attributes.POSITION].count / 3;
      if (!suf) {
        const lo = [a.min[0], -a.max[2], a.min[1]], hi = [a.max[0], -a.min[2], a.max[1]];
        for (let k = 0; k < 3; k++) { caja[k] = Math.min(caja[k], lo[k]); caja[k + 3] = Math.max(caja[k + 3], hi[k]); }
      }
    }
    m.niveles.push({f, tri});
  }
  const saltar = porPrefijo(F.desde_nivel, m.clave, 0);         // p. ej. edificios a los que nunca se llega: sin su nivel más fino
  if (saltar) m.niveles.splice(0, Math.min(saltar, m.niveles.length - 1));
  if (j0(m.niveles[0].f)) avisar(`${m.clave}: el GLB trae nodos con transformación; no se esperaba`);
  m.caja = caja;
  // lo que la pieza no trae reducido se simplifica aquí: niveles que no bajan, objetos pesados de un solo nivel y topes del primero
  const radio = Math.hypot(caja[3] - caja[0], caja[4] - caja[1], caja[5] - caja[2]) / 2;
  const t0 = m.niveles[0].tri, parte = [1, 0.3, 0.08];
  const topeObj = porPrefijo(F.tope, m.clave, F.tope_objeto);
  if (radio < 6 && t0 > topeObj) Object.assign(m.niveles[0], {r: topeObj / t0, tri: topeObj, e: 0.004});
  if (radio < 15 && m.niveles.length === 1 && t0 > 1500) m.niveles.push({...m.niveles[0]}, {...m.niveles[0]});
  for (let k = 1; k < m.niveles.length; k++) {
    const a = m.niveles[k - 1], n = m.niveles[k], tope = m.niveles[0].tri * parte[k];
    if (m.niveles[0].tri > 100 && n.tri > a.tri * 0.6) m.niveles[k] = {f: a.f, r: (a.r ?? 1) * Math.min(1, tope / a.tri), tri: Math.min(a.tri, tope), e: k === 1 ? 0.02 : 0.08};
  }
  return true;
}
function j0(f) { return (cabecera(f).nodes ?? []).some(n => n.translation || n.rotation || n.scale || n.matrix); }

/** Giro de una copia [x, y, z, giro, escala, cabeceo, alabeo], en grados, como matriz 3x3 en ejes de three: cabeceo sube el morro (+x) y alabeo el costado izquierdo (+y). */
function girar(i) {
  const [g, p, r] = [i?.[3] ?? 0, i?.[5] ?? 0, i?.[6] ?? 0].map(q => q * Math.PI / 180);
  const cg = Math.cos(g), sg = Math.sin(g), cp = Math.cos(p), sp = Math.sin(p), cr = Math.cos(r), sr = Math.sin(r);
  return [cg * cp, sg * sr - cg * sp * cr, cg * sp * sr + sg * cr, sp, cp * cr, -cp * sr, -sg * cp, sg * sp * cr + cg * sr, cg * cr - sg * sp * sr];
}

function cajaMundo(m, [x, y, z, giro = 0, e = 1]) {
  const c = Math.cos(giro * Math.PI / 180), s = Math.sin(giro * Math.PI / 180);
  const r = [1e9, 1e9, -1e9, -1e9];
  for (const a of [m.caja[0], m.caja[3]]) for (const b of [m.caja[1], m.caja[4]]) {
    const u = x + (a * c - b * s) * e, v = y + (a * s + b * c) * e;
    r[0] = Math.min(r[0], u); r[1] = Math.min(r[1], v); r[2] = Math.max(r[2], u); r[3] = Math.max(r[3], v);
  }
  return r;
}

const BANDAS = [25, 40, 60, 100, 160, 260, 420, 700];
const banda = d => BANDAS.reduce((a, b) => Math.abs(Math.log(b / d)) < Math.abs(Math.log(a / d)) ? b : a);

/** [{i, desde, hasta}] que de verdad se pueden llegar a ver estando a `dw` metros como mínimo. */
function rangos(m, dw, radio) {
  const fijos = porPrefijo(F.niveles, m.clave, null);
  const pant = m.info.pantallas ?? [1, 0.25, 0.08];
  const cortes = m.niveles.slice(1).map((_, i) => fijos?.[i] ?? banda(radio / ((pant[i + 1] ?? pant[i] / 3) * 0.62)));
  for (let i = 1; i < cortes.length; i++) cortes[i] = Math.max(cortes[i], cortes[i - 1] * 1.6);
  const dm = m.info.distancia_max || Infinity;
  const out = [];
  let desde = 0;
  m.niveles.forEach((_, i) => {
    const hasta = Math.min(cortes[i] ?? Infinity, dm);
    if (hasta > dw && hasta > desde) out.push({i, desde, hasta});
    desde = Math.max(desde, cortes[i] ?? Infinity);
  });
  if (out.length) out[0].desde = 0;
  return out;
}

// ---------------------------------------------------------------- lo que circula (datos/trafico*.json); sin ellos no hace nada
const TRAFICO = ['trafico.json', 'trafico_coches.json'].map(n => join(PROYECTO, 'datos', n)).filter(f => existsSync(f)).map(leer);
const junto = k => TRAFICO.flatMap(t => t[k] ?? []);
// un tranvía que vuelve a salir en un fichero posterior (misma malla) sustituye al anterior
const tranvias = () => [...new Map(junto('tranvias').map(t => [t.malla, t])).values()];
const QUITAR = junto('quitar');                 // puestos quietos que ahora andan o estorban a los que andan
const fPasajeros = join(SALIDA, 'gente', 'pasajeros.json');
const PASAJEROS = TRAFICO.length && existsSync(fPasajeros) ? leer(fPasajeros) : {};

const RADIOS = F.radios;
const elegidas = [];
for (const m of mallas) {
  if (!m.todas.length || casa(F.fuera, m.clave) || casa(QUITAR, m.clave) || !mirar(m)) continue;
  const tope = porPrefijo(F.distancia_max, m.clave, 0);
  if (tope) m.info = {...m.info, distancia_max: tope};
  const rmax = porPrefijo(RADIOS, m.clave, RADIOS['*']);
  const dm = m.info.distancia_max || Infinity;
  m.puestas = [];
  for (const i of m.todas) {
    const r = cajaMundo(m, i);
    const dc = distPunto(CX, CY, r), dw = distAndar(r);
    if (dc <= rmax && dw <= dm) m.puestas.push({i, r, dc, dw});
  }
  if (m.puestas.length) elegidas.push(m);
}

if (MIN) {
  const M = F.muestra;
  const cerca = (p, r) => distPunto(M.centro[0], M.centro[1], p.r) <= r;
  const dist = p => Math.hypot(p.i[0] - M.centro[0], p.i[1] - M.centro[1]);
  for (const m of elegidas) m.puestas = m.puestas.filter(p => cerca(p, M.radio) && casa(M.enteras, m.clave));
  for (const patron of M.sueltas) {          // una instancia de cada: la más cercana al centro de la muestra
    const [prefijo, n] = patron;
    const todas = mallas.filter(m => m.clave === prefijo && m.puestas);
    for (const m of todas) m.puestas = m.todas.map(i => ({i, r: cajaMundo(m, i), dc: 0, dw: 0})).map(p => ({...p, dw: distAndar(p.r), dc: distPunto(CX, CY, p.r)})).sort((a, b) => dist(a) - dist(b)).slice(0, n);
  }
}
const vivas = elegidas.filter(m => m.puestas.length);

// ---------------------------------------------------------------- lectura de GLB
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder});
const CACHE = new Map();

await MeshoptSimplifier.ready;
/**
 * La parte `r` de los triángulos sin apartarse más de `e` metros de la malla de origen. Mandan la forma, las normales y la textura: si con ese error no
 * se llega a la meta, se queda con más triángulos. (Antes soldaba por posición y acababa con simplifySloppy: abría agujeros y torcía normales y UV.)
 */
function simplificar(g, r, e) {
  const meta = Math.max(4, Math.round(g.idx.length / 3 * r)) * 3;
  if (meta >= g.idx.length) return g;
  // vértices iguales en todo, a uno; las posiciones se ajustan a medio milímetro para que las costuras casen
  const cuantos = g.pos.length / 3, sitio = new Map(), igual = new Uint32Array(cuantos), quedan = [];
  const pos = Float32Array.from(g.pos, v => Math.round(v * 2e3) / 2e3);
  const clave = (a, i, l, k) => { let s = ''; for (let c = 0; c < l; c++) s += Math.round(a[i * l + c] * k) + ','; return s; };
  for (let i = 0; i < cuantos; i++) {
    const k = clave(pos, i, 3, 2e3) + (g.nor ? clave(g.nor, i, 3, 50) : '') + (g.uv ? clave(g.uv, i, 2, 4096) : '') + (g.col ? clave(g.col, i, 4, 64) : '');
    let n = sitio.get(k);
    if (n === undefined) { n = quedan.length; sitio.set(k, n); quedan.push(i); }
    igual[i] = n;
  }
  const tomar = (a, l) => { const s = new Float32Array(quedan.length * l); quedan.forEach((de, k) => s.set(a.subarray(de * l, de * l + l), k * l)); return s; };
  const P = tomar(pos, 3), nor = g.nor && tomar(g.nor, 3), uv = g.uv && tomar(g.uv, 2), col = g.col && tomar(g.col, 4);
  // peso de cada dato en metros de error: la normal, según `e`; correr la textura, una parte de lo que se corre
  const porUv = uv && g.areaUv > 0 ? Math.sqrt(g.area / g.areaUv) * 0.25 : 0;
  const L = (nor ? 3 : 0) + (uv ? 2 : 0) + (col ? 3 : 0), datos = new Float32Array(quedan.length * L), pesos = [];
  if (nor) pesos.push(e * 2.5, e * 2.5, e * 2.5);
  if (uv) pesos.push(porUv, porUv);
  if (col) pesos.push(e * 2, e * 2, e * 2);
  for (let i = 0; i < quedan.length; i++) {
    let c = i * L;
    if (nor) for (let k = 0; k < 3; k++) datos[c++] = nor[i * 3 + k];
    if (uv) for (let k = 0; k < 2; k++) datos[c++] = uv[i * 2 + k];
    if (col) for (let k = 0; k < 3; k++) datos[c++] = col[i * 4 + k];
  }
  const [idx] = MeshoptSimplifier.simplifyWithAttributes(g.idx.map(i => igual[i]), P, 3, datos, L, pesos, null, meta, e, ['ErrorAbsolute', 'Prune']);
  const nuevo = new Map(), sale = {...g, idx: new Uint32Array(idx.length)};
  for (let k = 0; k < idx.length; k++) {
    if (!nuevo.has(idx[k])) nuevo.set(idx[k], nuevo.size);
    sale.idx[k] = nuevo.get(idx[k]);
  }
  for (const [n, l, de] of [['pos', 3, P], ['nor', 3, nor], ['uv', 2, uv], ['col', 4, col]]) {
    if (!de) continue;
    sale[n] = new Float32Array(nuevo.size * l);
    for (const [v, a] of nuevo) sale[n].set(de.subarray(v * l, v * l + l), a * l);
  }
  return sale;
}

const REDUCIDAS = new Map();
async function nivel({f, r = 1, e = 0.02}) {
  if (r >= 1) return primitivas(f);
  const k = `${f}|${r}|${e}`;
  if (!REDUCIDAS.has(k)) REDUCIDAS.set(k, (await primitivas(f)).map(g => simplificar(g, r, e)).filter(g => g.idx.length));
  return REDUCIDAS.get(k);
}

/** Primitivas de un GLB: {ranura, pos, nor, uv, col, idx, area, areaUv}. Ejes de three, locales. */
async function primitivas(f) {
  if (CACHE.has(f)) return CACHE.get(f);
  const doc = await io.read(f);
  const out = [];
  for (const nodo of doc.getRoot().listNodes()) {
    for (const p of nodo.getMesh()?.listPrimitives() ?? []) {
      const at = n => p.getAttribute(n);
      const n = at('POSITION').getCount();
      const sacar = (a, k) => {
        if (!a) return null;
        const v = new Float32Array(n * k), t = [0, 0, 0, 1];
        for (let i = 0; i < n; i++) { t[3] = 1; a.getElement(i, t); for (let c = 0; c < k; c++) v[i * k + c] = t[c]; }
        return v;
      };
      const ranura = p.getMaterial()?.getName().replace(/\.\d{3}$/, '') ?? 'sin_ranura';
      const idx = p.getIndices() ? Uint32Array.from(p.getIndices().getArray()) : Uint32Array.from({length: n}, (_, i) => i);
      const g = {ranura, pos: sacar(at('POSITION'), 3), nor: sacar(at('NORMAL'), 3), uv: sacar(at('TEXCOORD_0'), 2),
        col: sacar(at('COLOR_0'), 4), idx};
      let area = 0, areaUv = 0;
      for (let k = 0; k < idx.length && g.uv; k += 3) {
        const a = idx[k] * 3, b = idx[k + 1] * 3, c = idx[k + 2] * 3, P = g.pos;
        const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
        area += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2;
        const ta = idx[k] * 2, tb = idx[k + 1] * 2, tc = idx[k + 2] * 2, U = g.uv;
        areaUv += Math.abs((U[tb] - U[ta]) * (U[tc + 1] - U[ta + 1]) - (U[tc] - U[ta]) * (U[tb + 1] - U[ta + 1])) / 2;
      }
      g.area = area; g.areaUv = areaUv;
      out.push(g);
    }
  }
  CACHE.set(f, out);
  return out;
}

// recortes: rectángulos girados donde una pieza no debe poner geometría porque ya la pone otra (p. ej. el terreno bajo una escalinata)
/** Lo que queda de las primitivas de la malla colocada en `i` tras quitar los rectángulos; en sus coordenadas locales. */
function recortar(m, prims, i) {
  const cortes = (F.recortes ?? []).filter(c => casa(c.mallas, m.clave));
  if (!cortes.length) return prims;
  const [x, y, , giro = 0, e = 1] = i;
  const c = Math.cos(giro * Math.PI / 180), s = Math.sin(giro * Math.PI / 180);
  // fuera enseguida los cortes que no llegan a tocar la malla puesta ahí: son cientos, y las puestas, miles
  const caja = m.caja && cajaMundo(m, i);
  const tocan = !caja ? cortes : cortes.filter(q => {
    const g = q.giro * Math.PI / 180, [u0, v0, u1, v1] = q.rect;
    const X = [u0, u1].flatMap(u => [v0, v1].map(v => q.origen[0] + u * Math.cos(g) - v * Math.sin(g)));
    const Y = [u0, u1].flatMap(u => [v0, v1].map(v => q.origen[1] + u * Math.sin(g) + v * Math.cos(g)));
    return Math.max(...X) >= caja[0] && Math.min(...X) <= caja[2] && Math.max(...Y) >= caja[1] && Math.min(...Y) <= caja[3];
  });
  if (!tocan.length) return prims;
  return prims.map(g => {
    const atr = [['pos', 3], ['nor', 3], ['uv', 2], ['col', 4]].filter(([k]) => g[k]);
    let tris = [];
    for (let k = 0; k < g.idx.length; k += 3) tris.push([0, 1, 2].map(v => atr.flatMap(([n, l]) => Array.from(g[n].subarray(g.idx[k + v] * l, (g.idx[k + v] + 1) * l)))));
    let tocado = false;
    for (const corte of tocan) {
      const cg = Math.cos(corte.giro * Math.PI / 180), sg = Math.sin(corte.giro * Math.PI / 180);
      const [u0, v0, u1, v1] = corte.rect;
      const uv = q => {                                  // vértice local -> (u, v) del rectángulo
        const a = q[0] * e, b = -q[2] * e;
        const dx = x + a * c - b * s - corte.origen[0], dy = y + a * s + b * c - corte.origen[1];
        return [dx * cg + dy * sg, -dx * sg + dy * cg];
      };
      const lados = [q => uv(q)[0] - u0, q => u1 - uv(q)[0], q => uv(q)[1] - v0, q => v1 - uv(q)[1]];      // >= 0 dentro
      const quedan = [];
      for (const t of tris) {
        if (lados.some(f => t.every(q => f(q) <= 0))) { quedan.push(t); continue; }
        tocado = true;
        let dentroP = t;
        for (const f of lados) {
          const fuera = [], sigue = [];
          for (let k = 0; k < dentroP.length; k++) {
            const a = dentroP[k], b = dentroP[(k + 1) % dentroP.length], fa = f(a), fb = f(b);
            (fa < 0 ? fuera : sigue).push(a);
            if ((fa < 0) !== (fb < 0)) {
              const h = fa / (fa - fb), medio = a.map((v, n) => v + (b[n] - v) * h);
              fuera.push(medio); sigue.push(medio);
            }
          }
          for (let k = 2; k < fuera.length; k++) quedan.push([fuera[0], fuera[k - 1], fuera[k]]);
          dentroP = sigue;
          if (dentroP.length < 3) break;
        }
      }
      tris = quedan;
    }
    if (!tocado) return g;
    const n = tris.length * 3, sale = {ranura: g.ranura, area: g.area, areaUv: g.areaUv, pos: null, nor: null, uv: null, col: null, idx: Uint32Array.from({length: n}, (_, k) => k)};
    let desde = 0;
    for (const [nombre, l] of atr) {
      const v = new Float32Array(n * l);
      tris.forEach((t, k) => t.forEach((q, j) => v.set(q.slice(desde, desde + l), (k * 3 + j) * l)));
      sale[nombre] = v;
      desde += l;
    }
    return sale;
  }).filter(g => g.idx.length);
}

// qué se ve de cada ranura: la menor distancia y cuántos metros abarca una unidad de UV
const USOS = new Map();
function usar(prims, d, escala) {
  for (const g of prims) {
    const mpu = g.areaUv > 0 ? Math.sqrt(g.area / g.areaUv) * escala : 1;
    let u = USOS.get(g.ranura);
    if (!u) USOS.set(g.ranura, u = []);
    u.push({d: Math.max(1.2, d), mpu, area: g.area});
  }
}

// ---------------------------------------------------------------- reparto en lotes e instancias
const lotes = [], grupos = new Map(), instanciadas = [];
/** Caja de una puesta en ejes del juego, relativa al centro. */
const cajaTres = (m, p) => {
  const e = p.i[4] ?? 1;
  return [p.r[0] - CX, p.r[1] - CY, p.i[2] + m.caja[2] * e - CZ, p.r[2] - CX, p.r[3] - CY, p.i[2] + m.caja[5] * e - CZ];
};
const ENORME = 2500;               // m; 4 cm de redondeo
const celdaDe = (p, m) => {
  const lado = porPrefijo(F.celdas_pieza, m.clave, null) ?? (F.celdas ?? [128, 384, 1200])[p.dc < Z.radios.detalle ? 0 : p.dc < Z.radios.medio ? 1 : 2];       // más grandes: menos llamadas y más triángulos fuera de cuadro
  const x = (p.r[0] + p.r[2]) / 2, y = (p.r[1] + p.r[3]) / 2;
  // las posiciones van en 16 bits por lote: algo de kilómetros (el mar, 240 km) en el mismo lote redondearía a metros un mástil. Lo enorme, aparte
  // y una calle entera junto a una estatua la redondea a 13 mm: su placa parpadea contra la piedra. Lo que no cabe en su celda, en otro lote
  const ancho = Math.max(p.r[2] - p.r[0], p.r[3] - p.r[1]), clase = ancho > ENORME ? 'enorme_' : ancho > lado ? 'grande_' : '';
  return `${clase}${lado}_${Math.floor(x / lado)}_${Math.floor(y / lado)}`;
};
for (const m of vivas) {
  const radio = Math.hypot(m.caja[3] - m.caja[0], m.caja[4] - m.caja[1], m.caja[5] - m.caja[2]) / 2;
  const n = m.puestas.length;
  m.radio = radio;
  const suelta = MIN && F.muestra.sueltas.some(([c]) => c === m.clave);       // en la muestra, para probar las instancias
  // fabrica.unicas: lo que pesa mucho y va una sola vez (cada árbol calcado, cada estatua) lleva su propio nivel según su distancia; en un lote iría siempre entero
  if (suelta || casa(F.unicas, m.clave) || (n > 1 && ((casa(F.instanciar, m.clave) && m.niveles[0].tri > 100) || n * m.niveles[0].tri > 40000))) {
    const esc = m.puestas.map(p => p.i[4] ?? 1).sort()[n >> 1];
    const dw = Math.min(...m.puestas.map(p => p.dw));
    m.rangos = rangos(m, dw, radio * esc);
    if (m.rangos.length) instanciadas.push(m);
    for (const r of m.rangos) usar(await nivel(m.niveles[r.i]), Math.max(dw, r.desde), esc);
    continue;
  }
  const dm = m.info.distancia_max ? (m.info.distancia_max <= 80 ? 80 : 260) : 0;
  for (const p of m.puestas) {
    if (p.dw > Math.max(40, radio * (p.i[4] ?? 1) * F.alcance_por_radio)) continue;     // una colilla o un peatón a cientos de metros no ocupan ni un píxel
    const clave = `${celdaDe(p, m)}|${dm}`;
    let g = grupos.get(clave);
    if (!g) grupos.set(clave, g = {dm, miembros: [], caja: [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]});
    g.miembros.push({m, p});
    const c = cajaTres(m, p);
    for (let k = 0; k < 3; k++) { g.caja[k] = Math.min(g.caja[k], c[k]); g.caja[k + 3] = Math.max(g.caja[k + 3], c[k + 3]); }
  }
}
for (const [, g] of [...grupos].sort(([a], [b]) => a.localeCompare(b))) {
  const dw = Math.min(...g.miembros.map(x => x.p.dw));
  const paso = Math.max(g.caja[3] - g.caja[0], g.caja[4] - g.caja[1]) / 65535, fino = g.miembros.find(({m, p}) => p.dw < 60 && m.radio < 100);
  if (fino && paso > 0.06) avisar(`${fino.m.clave}: su lote mide tanto que se redondea a ${paso.toFixed(2)} m`);
  const cortes = g.dm ? [0, g.dm] : [0, ...F.cortes, Infinity];
  const bandas = [];
  for (let k = 0; k + 1 < cortes.length; k++) {
    if (cortes[k + 1] <= dw) continue;
    const niveles = g.miembros.map(({m, p}) => m.niveles[Math.min(Math.max(k, F.cortes.filter(c => c <= p.dw).length), m.niveles.length - 1)]);      // lo lejano no vuelve al nivel fino porque la celda sea grande
    const ant = bandas.at(-1);
    if (ant && ant.niveles.every((v, i) => v === niveles[i])) ant.hasta = cortes[k + 1];
    else bandas.push({desde: cortes[k], hasta: cortes[k + 1], niveles});
  }
  if (bandas.length) bandas[0].desde = 0;
  for (const b of bandas) {
    const l = {caja: g.caja, desde: b.desde, hasta: b.hasta, sombra: false, ranuras: new Map()};
    // en los niveles de lejos, lo menudo no se ve y sus ranuras son llamadas: fabrica.radio_min = {desde_m: radio}
    const menor = Math.max(0, ...Object.entries(F.radio_min ?? {}).filter(([d]) => b.desde >= +d).map(([, r]) => r));
    for (const [i, {m, p}] of g.miembros.entries()) {
      if (m.radio * (p.i[4] ?? 1) < menor) continue;
      l.sombra ||= m.info.sombra !== false;
      const prims = recortar(m, await nivel(b.niveles[i]), p.i);
      usar(prims, Math.max(p.dw, b.desde), p.i[4] ?? 1);
      for (const prim of prims) {
        let lista = l.ranuras.get(prim.ranura);
        if (!lista) l.ranuras.set(prim.ranura, lista = []);
        lista.push({g: prim, i: p.i});
      }
    }
    if (l.ranuras.size) lotes.push(l);
  }
}

// faldones: tiras verticales que tapan el canto entre dos suelos de piezas distintas (por la rendija se veía el cielo)
for (const d of F.faldones ?? []) {
  const [[x0, y0], [x1, y1], [z0, z1]] = [d.de, d.a, d.z], dx = x1 - x0, dy = y1 - y0, l = Math.hypot(dx, dy);
  const v = (x, y, z) => [x - CX, z - CZ, CY - y], n = [dy / l, 0, dx / l];      // mira a la derecha de «de» -> «a»
  const g = {pos: new Float32Array([v(x0, y0, z0), v(x1, y1, z0), v(x1, y1, z1), v(x0, y0, z1)].flat()), nor: new Float32Array([n, n, n, n].flat()),
    uv: new Float32Array([0, 0, l, 0, l, z1 - z0, 0, z1 - z0]), col: new Float32Array(16).fill(1), idx: new Uint32Array([0, 1, 2, 0, 2, 3])};
  lotes.push({caja: [x0 - CX, Math.min(y0, y1) - CY, z0 - CZ, x1 - CX, Math.max(y0, y1) - CY, z1 - CZ], desde: 0, hasta: Infinity, sombra: false,
    ranuras: new Map([[d.ranura, [{g, i: undefined}]]])});
}

// ---------------------------------------------------------------- escritura de mallas
function unir(partes) {
  let nv = 0, ni = 0;
  for (const {g} of partes) { nv += g.pos.length / 3; ni += g.idx.length; }
  const hay = k => partes.some(p => p.g[k]);
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = hay('uv') ? new Float32Array(nv * 2) : null;
  const col = hay('col') ? new Float32Array(nv * 4).fill(1) : null, idx = new Uint32Array(ni);
  const chapa = partes.some(p => p.i?.chapa) ? new Float32Array(nv * 4) : null;
  let v = 0, k = 0;
  for (const {g, i} of partes) {
    const n = g.pos.length / 3;
    const [x, y, z, , e = 1] = i ?? [CX, CY, CZ];
    const M = girar(i), tx = x - CX, ty = z - CZ, tz = -(y - CY);
    for (let a = 0; a < n; a++) {
      const px = g.pos[a * 3] * e, py = g.pos[a * 3 + 1] * e, pz = g.pos[a * 3 + 2] * e, o = (v + a) * 3;
      const nx = g.nor[a * 3], ny = g.nor[a * 3 + 1], nz = g.nor[a * 3 + 2];
      pos[o] = px * M[0] + py * M[1] + pz * M[2] + tx; pos[o + 1] = px * M[3] + py * M[4] + pz * M[5] + ty; pos[o + 2] = px * M[6] + py * M[7] + pz * M[8] + tz;
      nor[o] = nx * M[0] + ny * M[1] + nz * M[2]; nor[o + 1] = nx * M[3] + ny * M[4] + nz * M[5]; nor[o + 2] = nx * M[6] + ny * M[7] + nz * M[8];
    }
    if (g.uv) uv.set(g.uv, v * 2);
    if (g.col) col.set(g.col, v * 4);
    if (chapa && i?.chapa) for (let a = 0; a < n; a++) chapa.set(i.chapa, (v + a) * 4);
    for (let a = 0; a < g.idx.length; a++) idx[k + a] = g.idx[a] + v;
    v += n; k += g.idx.length;
  }
  return {pos, nor, uv, col, chapa, idx};
}

// quita los bits de la mantisa que no se ven: las coordenadas largas se comprimen mucho mejor
function redondear(a, bits) {
  const u = new Uint32Array(a.buffer), m = (0xffffffff << (23 - bits)) >>> 0;
  for (let i = 0; i < u.length; i++) u[i] = (u[i] + (1 << (22 - bits))) & m;
  return a;
}

let BYTES_MALLAS = 0;
async function escribir(f, ranuras) {                // ranuras: Map ranura -> {pos, nor, uv, col, idx}
  const doc = new Document().setLogger(new Logger(Logger.Verbosity.ERROR));
  const buf = doc.createBuffer(), malla = doc.createMesh('m');
  const acc = (arr, tipo, norm = false) => doc.createAccessor().setArray(arr).setType(tipo).setNormalized(norm).setBuffer(buf);
  let tri = 0;
  for (const [ranura, g] of ranuras) {
    if (!g.idx.length) continue;
    const d = materiales[ranura];
    if (!d) avisar(`ranura sin ficha: ${ranura}`);
    const p = doc.createPrimitive().setMaterial(doc.createMaterial(ranura))
      .setAttribute('POSITION', acc(g.pos, 'VEC3')).setAttribute('NORMAL', acc(g.nor, 'VEC3')).setIndices(acc(g.idx, 'SCALAR'));
    if (g.uv) p.setAttribute('TEXCOORD_0', acc(redondear(g.uv.slice(), 18), 'VEC2'));
    if (g.col && (d?.color_vertice || d?.tipo === 'hierba')) {
      const c = new Uint8Array(g.col.length);
      for (let i = 0; i < c.length; i++) c[i] = Math.max(0, Math.min(255, Math.round(g.col[i] * 255)));
      p.setAttribute('COLOR_0', acc(c, 'VEC4', true));
    }
    if (g.chapa && d?.pintura) p.setAttribute('_PINTURA', acc(Uint8Array.from(g.chapa, v => Math.round(Math.sqrt(v) * 255)), 'VEC4', true));     // en raíz, como src/materiales/chapa.js
    malla.addPrimitive(p);
    tri += g.idx.length / 3;
  }
  doc.createScene().addChild(doc.createNode('n').setMesh(malla));
  await doc.transform(weld(), meshopt({encoder: MeshoptEncoder, level: F.compresion ?? 'medium', quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 16, quantizeColor: 8}));
  let bytes = 0;
  for (const p of malla.listPrimitives()) {
    for (const a of p.listAttributes()) bytes += a.getCount() * Math.ceil(a.getElementSize() * a.getComponentSize() / 4) * 4;
    bytes += p.getIndices().getCount() * p.getIndices().getComponentSize();
  }
  BYTES_MALLAS += bytes;
  await io.write(join(DATOS, f), doc);
  return tri;
}

for (const d of ['mallas', 'inst', 'tex']) {
  if (d !== 'tex') rmSync(join(DATOS, d), {recursive: true, force: true});       // las texturas se reaprovechan
  mkdirSync(join(DATOS, d), {recursive: true});
}

const mundo = {version: 1, centro: Z.centro, limite: LIM, texturas: {}, materiales: {}, lotes: [], mallas: {}, instancias: {}};
let nl = 0;
for (const l of lotes) {
  const ranuras = new Map([...l.ranuras].map(([r, partes]) => [r, unir(partes)]));
  const caja = l.caja;
  const f = `mallas/lote_${nl++}.glb`;
  const tri = await escribir(f, ranuras);
  mundo.lotes.push({f, caja: caja.map(v => +v.toFixed(2)), ranuras: [...ranuras.keys()], tri, desde_m: l.desde, hasta_m: l.hasta === Infinity ? null : l.hasta, sombra: l.sombra});
}

function guardarInstancias(nombre, lista) {          // [[x, y, z, giro_grados, escala]] -> Float32 relativo al centro, ordenado por celdas de 32 m
  const celda = p => Math.floor(p[1] / 32) * 4096 + Math.floor(p[0] / 32);
  lista.sort((a, b) => celda(a) - celda(b));
  const campos = lista.some(p => p[5] || p[6]) ? 7 : 5, b = new Float32Array(lista.length * campos);
  lista.forEach(([x, y, z, giro = 0, e = 1, cabeceo = 0, alabeo = 0], i) => b.set([x - CX, y - CY, z - CZ, giro * Math.PI / 180, e, cabeceo * Math.PI / 180, alabeo * Math.PI / 180].slice(0, campos), i * campos));
  writeFileSync(join(DATOS, 'inst', nombre + '.bin'), b);
  mundo.instancias[nombre] = {f: `inst/${nombre}.bin`, n: lista.length, ...(campos > 5 && {campos}), ...(lista.some(p => p.chapa) && {chapa: lista.map(p => p.chapa ?? null)})};
}

async function mallaRepetida(nombre, niveles, sombra, dm) {       // niveles: [{f (glb de origen), r, hasta}]
  const lods = [];
  let caja;
  for (const [k, n] of niveles.entries()) {
    const porRanura = new Map();
    for (const g of await nivel(n)) {
      if (!porRanura.has(g.ranura)) porRanura.set(g.ranura, []);
      porRanura.get(g.ranura).push({g, i: null});
    }
    const f = `mallas/${nombre}${k ? '_lod' + k : ''}.glb`;
    const ranuras = new Map([...porRanura].map(([r, partes]) => [r, unir(partes)]));
    if (!caja) {
      caja = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
      for (const g of ranuras.values()) for (let i = 0; i < g.pos.length; i += 3) {
        const q = [g.pos[i], -g.pos[i + 2], g.pos[i + 1]];
        for (let c = 0; c < 3; c++) { if (q[c] < caja[c]) caja[c] = q[c]; if (q[c] > caja[c + 3]) caja[c + 3] = q[c]; }
      }
    }
    lods.push({f, tri: await escribir(f, ranuras), hasta_m: n.hasta === Infinity || k === niveles.length - 1 ? null : n.hasta});
  }
  const radio = Math.hypot(caja[3] - caja[0], caja[4] - caja[1], caja[5] - caja[2]) / 2;
  mundo.mallas[nombre] = {lods, caja: caja.map(v => +v.toFixed(2)), radio: +radio.toFixed(2), sombra, ...(dm && dm !== Infinity ? {distancia_max: dm} : {})};
}

for (const m of instanciadas) {
  const dm = Math.min(m.info.distancia_max || Infinity, m.rangos.at(-1).hasta);
  await mallaRepetida(m.nombre, m.rangos.map(r => ({...m.niveles[r.i], hasta: r.hasta})), m.info.sombra !== false, dm);
  guardarInstancias(m.nombre, m.puestas.map(p => p.i));
}

// los móviles van en mundo.mallas sin instancias: los coloca el motor (moviles.js), con su nivel más fino entero
if (TRAFICO.length && !MIN) {
  const circulan = [...tranvias(), ...junto('coches'), ...junto('trenes').flatMap(t => t.coches)];
  const suben = circulan.flatMap(v => (PASAJEROS[v.malla] ?? []).map(p => p[0]));
  const hechas = new Set();
  for (const nombre of new Set([...circulan.map(v => v.malla), ...suben])) {
    const m = mallas.find(x => x.nombre === nombre);
    if (!m || !mirar(m)) { avisar(`móvil o pasajero sin malla: ${nombre}`); continue; }
    if (mundo.mallas[nombre]) { avisar(`${nombre}: ya está puesta quieta; el móvil o pasajero usa la misma malla`); hechas.add(nombre); continue; }
    delete m.niveles[0].r;
    const niveles = m.niveles.map((n, k) => ({...n, hasta: [22, 70][k] ?? Infinity}));
    for (const n of niveles) usar(await nivel(n), 2, 1);
    await mallaRepetida(nombre, niveles, m.info.sombra !== false, Infinity);
    hechas.add(nombre);
  }
  const vale = v => hechas.has(v.malla);
  mundo.moviles = {marco: TRAFICO.find(t => t.marco)?.marco, cruces: junto('cruces'), tranvias: tranvias().filter(vale),
    coches: junto('coches').filter(vale), trenes: junto('trenes').map(t => ({...t, coches: t.coches.filter(vale)})), pasajeros: PASAJEROS};
}

// ---------------------------------------------------------------- triángulos del mundo (colisión, alturas, césped)
/** Triángulos en ejes del juego, absolutos, de una malla colocada. */
async function* triangulos(m, puestas) {
  const enteras = await primitivas(m.niveles[0].f);
  for (const p of puestas) {
    const [x, y, z, , e = 1] = p.i, prims = recortar(m, enteras, p.i), M = girar(p.i);
    for (const g of prims) for (let k = 0; k < g.idx.length; k += 3) {
      const t = new Array(9);
      for (let v = 0; v < 3; v++) {
        const a = g.idx[k + v] * 3, px = g.pos[a] * e, py = g.pos[a + 1] * e, pz = g.pos[a + 2] * e;
        t[v * 3] = x + px * M[0] + py * M[1] + pz * M[2]; t[v * 3 + 1] = y - px * M[6] - py * M[7] - pz * M[8]; t[v * 3 + 2] = z + px * M[3] + py * M[4] + pz * M[5];
      }
      yield {t, ranura: g.ranura};
    }
  }
}

// alturas del suelo exterior a 1 m
const MEDIO = F.alturas.medio, PA = F.alturas.paso ?? 1, NA = Math.floor(MEDIO * 2 / PA) + 1;
const alturas = new Float32Array(NA * NA).fill(-1e9);
const ax0 = Math.floor(CX) - MEDIO - PA / 2, ay0 = Math.floor(CY) - MEDIO - PA / 2;
for (const m of vivas) {
  if (!casa(F.alturas.mallas, m.clave)) continue;
  const puestas = m.puestas.filter(p => p.r[2] > ax0 && p.r[0] < ax0 + NA * PA && p.r[3] > ay0 && p.r[1] < ay0 + NA * PA);
  for await (const {t, ranura} of triangulos(m, puestas)) {
    if (materiales[ranura]?.tipo === 'agua') continue;
    rasterizar(t, ax0, ay0, PA, NA, NA, (i, j, z) => { if (z > alturas[j * NA + i]) alturas[j * NA + i] = z; });
  }
}
// los huecos se rellenan desde sus bordes, en anchura
const vecinas = k => [k % NA ? k - 1 : -1, k % NA < NA - 1 ? k + 1 : -1, k - NA, k + NA < NA * NA ? k + NA : -1].filter(q => q >= 0);
const cola = new Int32Array(NA * NA), puesto = new Uint8Array(NA * NA);
let fin = 0, huecos = 0;
for (let k = 0; k < alturas.length; k++) if (alturas[k] > -1e8) puesto[k] = 1; else huecos++;
if (huecos === alturas.length) throw new Error('alturas: ninguna malla de suelo cae en la zona');
const encolar = k => { for (const q of vecinas(k)) if (!puesto[q]) { puesto[q] = 1; cola[fin++] = q; } };
for (let k = 0; k < alturas.length; k++) if (alturas[k] > -1e8) encolar(k);
for (let c = 0; c < fin; c++) {
  const k = cola[c];
  let s = 0, n = 0;
  for (const q of vecinas(k)) if (alturas[q] > -1e8) { s += alturas[q]; n++; }
  alturas[k] = s / n;
  encolar(k);
}
writeFileSync(join(DATOS, 'alturas.bin'), alturas);
mundo.alturas = {f: 'alturas.bin', origen: [ax0 + PA / 2, ay0 + PA / 2], paso: PA, n: [NA, NA]};
if (existsSync(join(DATOS, 'hierba.bin'))) mundo.hierba = {f: 'hierba.bin', json: 'hierba.json'};       // mapa propio de la hierba en relieve

// césped de cerca: solo las cuatro matas; las reparte alrededor del jugador crearHierba (src/materiales)
for (const n of F.matas ?? []) {
  const f = join(SALIDA, 'cesped', n + '.glb');
  await mallaRepetida(n, [{f, hasta: Infinity}], false, Infinity);
  usar(await primitivas(f), 1.2, 1);
}

// ---------------------------------------------------------------- colisión
const xs = LIM.map(p => p[0]), ys = LIM.map(p => p[1]);
const marco = [Math.min(...xs) - 2, Math.min(...ys) - 2, Math.max(...xs) + 2, Math.max(...ys) + 2];
const enMarco = m => m.puestas.filter(p => p.r[2] > marco[0] && p.r[0] < marco[2] && p.r[3] > marco[1] && p.r[1] < marco[3]);
const solidas = mallas.filter(m => m.puestas?.length && m.niveles);
const esAgua = prim => prim.some(g => materiales[g.ranura]?.tipo === 'agua');
let col;
if (F.colision) {
  // zonas de kilómetros: primero todo el suelo y después lo que estorba, sin guardar los triángulos
  const G = rejillaGrande({limite: LIM, paso: F.colision.paso, capas: F.colision.capas, z0: CZ, inicio: Z.inicio, vetos: F.vetos});
  for (const m of solidas) {
    if (casa(F.troncos.mallas, m.clave) || !casa(F.suelo, m.clave)) continue;
    for await (const {t, ranura} of triangulos(m, enMarco(m))) materiales[ranura]?.tipo === 'agua' ? G.agua(t) : G.suelo(t);
  }
  for (const [a, b, c, d] of F.rampas ?? []) { G.suelo([...a, ...b, ...c]); G.suelo([...a, ...c, ...d]); }
  for (const m of solidas) {
    const cerca = enMarco(m);
    if (!cerca.length) continue;
    if (casa(F.troncos.mallas, m.clave)) {
      if (m.caja[5] - m.caja[2] >= F.troncos.alto_min) for (const p of cerca) {
        const e = p.i[4] ?? 1;
        G.circulo(p.i[0], p.i[1], F.troncos.radio * e, p.i[2], p.i[2] + 1.5);
      }
    } else if (!casa(F.suelo, m.clave) && ((m.info.colision ?? 'ninguna') !== 'ninguna' || esAgua(await primitivas(m.niveles[0].f)))) {
      for await (const {t, ranura} of triangulos(m, cerca)) {
        if (materiales[ranura]?.tipo === 'agua') G.agua(t);
        else if ((m.info.colision ?? 'ninguna') !== 'ninguna') G.obstaculo(t);
      }
    }
  }
  col = G.terminar();
  console.log(`colisión: ${col.casillas} casillas con piso, ${col.sueltas} a las que no se llega`);
} else {
  const suelos = [], obstaculos = [], agua = [], circulos = [];
  for (const m of solidas) {
    const cerca = enMarco(m);
    if (!cerca.length) continue;
    if (casa(F.troncos.mallas, m.clave)) {
      if (m.caja[5] - m.caja[2] >= F.troncos.alto_min) for (const p of cerca) {
        const e = p.i[4] ?? 1;
        circulos.push([p.i[0], p.i[1], F.troncos.radio * e, p.i[2], p.i[2] + 1.5]);
      }
    } else if (casa(F.suelo, m.clave) || (m.info.colision ?? 'ninguna') !== 'ninguna' || esAgua(await primitivas(m.niveles[0].f))) {
      for await (const {t, ranura} of triangulos(m, cerca)) {
        if (materiales[ranura]?.tipo === 'agua') agua.push(t);
        else if (casa(F.suelo, m.clave)) suelos.push(t);
        else if ((m.info.colision ?? 'ninguna') !== 'ninguna') obstaculos.push(t);
      }
    }
  }
  for (const [a, b, c, d] of F.rampas ?? []) suelos.push([...a, ...b, ...c], [...a, ...c, ...d]);       // huecos entre piezas que no se pueden saltar
  col = construir({limite: LIM, suelos, obstaculos, agua, circulos, vetos: F.vetos, inicio: Z.inicio, z0: CZ});
}
if (col.corrido) avisar(`colisión: algo tapa el inicio ${Z.inicio}; el piso libre más cercano está a ${col.corrido[2].toFixed(1)} m, en ${col.corrido[0].toFixed(1)}, ${col.corrido[1].toFixed(1)}`);
if (col.sobran) avisar(`colisión: ${col.sobran} pisos no caben en ${col.json.capas} capas`);
{ // lo que el jugador tiene que poder pisar: las vistas a pie y los lugares del mapa. Una losa fuera de fabrica.suelo es un muro y nadie lo ve
  const {origen, n: [nx, ny], paso, z0, escala, vacio, capas} = col.json;
  const sePisa = (x, y, r, z) => {
    const i0 = Math.floor((x - r - origen[0]) / paso), i1 = Math.floor((x + r - origen[0]) / paso), j0 = Math.floor((y - r - origen[1]) / paso), j1 = Math.floor((y + r - origen[1]) / paso);
    for (let j = Math.max(0, j0); j <= Math.min(ny - 1, j1); j++) for (let i = Math.max(0, i0); i <= Math.min(nx - 1, i1); i++) for (let c = 0; c < capas; c++) {
      const v = col.bin[(c * ny + j) * nx + i];
      if (v === vacio) break;
      if (z === undefined || Math.abs(z0 + v * escala - z) < 2.5) return true;
    }
    return false;
  };
  const fl = join(WEB, 'mandos', 'lugares.json'), lugares = existsSync(fl) ? leer(fl) : [];
  const malos = (Z.vistas ?? []).filter(v => !v.aire && !/cenital|aire|vuelo/.test(v.nombre) && dentro(LIM, v.pos[0], v.pos[1]) && !sePisa(v.pos[0], v.pos[1], 2.5, v.pos[2] - 1.65)).map(v => `vista ${v.nombre}`);
  for (const l of Array.isArray(lugares) ? lugares : lugares.lugares ?? []) {
    const p = l.llegada ?? l.pos;
    if (p && dentro(LIM, p[0], p[1]) && !sePisa(p[0], p[1], l.llegada ? 2.5 : 15)) malos.push(l.nombre);
  }
  if (malos.length) avisar(`a pie no se llega a: ${malos.join(', ')} (fabrica/por_que_no_se_pasa.py dice qué lo corta)`);
}
writeFileSync(join(DATOS, 'colision.bin'), col.bin);
writeFileSync(join(DATOS, 'colision.json'), JSON.stringify(col.json));
mundo.colision = {f: 'colision.bin', json: 'colision.json'};

// ---------------------------------------------------------------- texturas
for (const u of USOS.keys()) if (materiales[u]) mundo.materiales[u] = materiales[u];
const pedidas = new Map();         // clave -> {origen, uso, alfa, necesita (píxeles por lado)}
function pedir(clave, origen, uso, alfa, usos, metros) {
  if (!existsSync(origen)) { avisar(`falta la textura ${clave}`); return; }
  const px = usos.length ? Math.max(...usos.map(u => metros(u) / Math.max(F.texel.min, u.d * F.texel.por_metro))) : F.texel.lado_sin_uso;
  const t = pedidas.get(clave) ?? {origen, uso, alfa, necesita: 0};
  t.necesita = Math.max(t.necesita, px);
  pedidas.set(clave, t);
}
for (const [ranura, d] of Object.entries(mundo.materiales)) {
  const base = join(SALIDA, d.pieza);
  // fuera los trozos degenerados: menos del 2 % del área de la ranura no decide el tamaño
  const todos = USOS.get(ranura), total = todos.reduce((s, u) => s + u.area, 0);
  const usos = todos.filter(u => u.area > total * 0.002);
  const poner = (rel, uso, alfa, metros = u => u.mpu) => pedir(`${d.pieza}/${rel}`, join(base, rel), uso, alfa, usos, metros);
  if (d.tipo === 'suelo') {
    for (const [l, mapas] of [['a', ['', '_n', '_r']], ['b', ['']]]) {
      if (!d[l]) continue;
      const m = u => u.mpu / (d['e' + l] || 1);
      for (const s of mapas) {
        const k = s === '_n' ? F.texel.normal_suelo : s === '_r' ? F.texel.rugosidad : 1;
        poner(`tex/${d[l]}${s}.png`, s === '_n' ? 'normal' : s === '_r' ? 'rugosidad' : 'color', false, u => m(u) * k);
      }
    }
    if (typeof d.desgaste === 'string') poner(d.desgaste, 'datos', false, () => 1e6);       // a su tamaño: cubre toda la calle
    continue;
  }
  if (['vidrio', 'agua', 'hierba', 'cristal'].includes(d.tipo)) continue;     // los calcula el sombreador
  const recorte = d.tipo === 'hoja' || d.tipo === 'recortado';
  if (typeof d.color === 'string') poner(d.color, 'color', recorte);
  if (typeof d.normal === 'string' && d.tipo !== 'ventana') poner(d.normal, 'normal', false);
  if (typeof d.rugosidad === 'string' && d.tipo !== 'hoja') poner(d.rugosidad, 'rugosidad', false, u => u.mpu * F.texel.rugosidad);
  if (typeof d.pintura === 'string') poner(d.pintura, 'rugosidad', false);       // chapa de los coches
  if (typeof d.detalle === 'string') {
    poner(d.detalle, 'datos', false, () => d.detalle_m || 2);
    if (typeof d.detalle_normal === 'string') poner(d.detalle_normal, 'normal', false, () => d.detalle_m || 2);
  }
}
function medidasPng(f) {
  const d = openSync(f, 'r'), b = Buffer.alloc(26);
  readSync(d, b, 0, 26, 0);
  closeSync(d);
  return {w: b.readUInt32BE(16), h: b.readUInt32BE(20), alfa: b[25] === 6 || b[25] === 4 || b[25] === 3};
}
const fHechos = join(DATOS, 'tex', '_hechos.json');
const hechos = existsSync(fHechos) ? leer(fHechos) : {};
const trabajos = [];
const VERSION = statSync(join(AQUI, 'texturas.py')).mtimeMs;
for (const [clave, t] of pedidas) {
  const {w, h, alfa} = medidasPng(t.origen);
  const lado = Math.sqrt(w * h);
  const tope = MIN ? F.muestra.lado_max : porPrefijo(F.lado_max, clave, 2048);
  const reducir = 2 ** Math.max(0, Math.floor(Math.log2(lado / Math.min(lado, tope, Math.max(t.necesita, 64))) + 0.2));
  const [pieza, , nombre] = clave.split('/');
  // una textura prestada de otra pieza ('entorno/tex/../../suelo/tex/asf_a.png') lleva el nombre de las dos: con '..' se pisaban
  const f = clave.includes('..')
    ? `tex/${pieza}_de_${clave.split('/').slice(1).filter(x => x !== '..' && x !== 'tex').join('_').replace(/\.png$/, '')}.ktx2`
    : `tex/${pieza}_${basename(nombre ?? clave, '.png')}.ktx2`;
  const rejilla = porPrefijo(F.rejillas_alfa, clave, 1);
  const firma = [statSync(t.origen).mtimeMs, reducir, rejilla, t.uso, t.alfa && alfa, VERSION].join('|');
  trabajos.push({clave, f, firma, origen: t.origen, destino: join(DATOS, f + '.raw'), uso: t.uso, alfa: t.alfa && alfa, reducir, rejilla});
}
const repetidos = trabajos.map(t => t.f).filter((f, i, l) => l.indexOf(f) !== i);
if (repetidos.length) throw new Error('dos texturas con el mismo fichero: ' + [...new Set(repetidos)].join(', '));
const nuevos = trabajos.filter(t => hechos[t.clave]?.firma !== t.firma || !existsSync(join(DATOS, t.f)));
const BLOQUE = {bc7: [145, 134, 16], bc5: [141, 132, 16], bc4: [139, 131, 8]};

function ktx2(t, r, crudo) {
  const [vk, modelo, bytes] = BLOQUE[r.formato];
  const srgb = t.uso === 'color';
  const c = createDefaultContainer();
  c.vkFormat = vk + (srgb ? 1 : 0);
  c.typeSize = 1;
  c.pixelWidth = r.ancho; c.pixelHeight = r.alto;
  c.levelCount = r.tam.length;
  c.supercompressionScheme = 2;
  let p = 0;
  c.levels = r.tam.map(n => {
    const nivel = crudo.subarray(p, p += n);
    return {levelData: zstdCompressSync(nivel, {params: {[constants.ZSTD_c_compressionLevel]: 9}}), uncompressedByteLength: n};
  });
  const d = c.dataFormatDescriptor[0];
  d.colorModel = modelo;
  d.colorPrimaries = 1;
  d.transferFunction = srgb ? 2 : 1;
  d.texelBlockDimension = [3, 3, 0, 0];
  d.bytesPlane = [bytes, 0, 0, 0, 0, 0, 0, 0];
  const muestra = (bitOffset, canal, bits) => ({bitOffset, bitLength: bits - 1, channelType: canal, samplePosition: [0, 0, 0, 0], sampleLower: 0, sampleUpper: 0xffffffff});
  d.samples = r.formato === 'bc5' ? [muestra(0, 0, 64), muestra(64, 1, 64)] : [muestra(0, 0, bytes * 8)];
  return escribirKtx(c);
}

if (nuevos.length) {
  console.log(`${nuevos.length} texturas por comprimir`);
  const fj = join(DATOS, 'tex', '_trabajos.json');
  writeFileSync(fj, JSON.stringify(nuevos));
  const r = spawnSync('python', ['-X', 'utf8', join(AQUI, 'texturas.py'), fj], {stdio: ['ignore', 'inherit', 'inherit']});
  if (r.status !== 0) throw new Error('texturas.py falló');
  const res = leer(fj + '.hecho.json');
  nuevos.forEach((t, i) => {
    writeFileSync(join(DATOS, t.f), ktx2(t, res[i], readFileSync(t.destino)));
    rmSync(t.destino);
    hechos[t.clave] = {firma: t.firma, ...res[i]};
  });
  rmSync(fj); rmSync(fj + '.hecho.json');
  writeFileSync(fHechos, JSON.stringify(hechos));
}
// En WebGL, los formatos comprimidos por bloques requieren una base múltiplo de cuatro.
// Los dos modos ligeros pueden empezar en la primera o la segunda reducción de la imagen.
function bloquesValidos(w, h) {
  for (let nivel = 0; ; nivel++) {
    if (w % 4 || h % 4) return false;
    if (nivel === 2 || w <= 128) return true;
    w = Math.max(1, w >> 1);
    h = Math.max(1, h >> 1);
  }
}
let bytesGpu = 0;
const usadas = new Set(trabajos.map(t => basename(t.f)).concat('_hechos.json'));
for (const t of trabajos) {
  const h = hechos[t.clave];
  mundo.texturas[t.clave] = {f: t.f, uso: t.uso, alfa: t.alfa, ancho: h.ancho, alto: h.alto, ...(t.alfa && t.uso === 'color' ? {corte: 0.4} : {})};
  if (t.uso === 'color' && !bloquesValidos(h.ancho, h.alto)) {
    const png = t.f.replace(/\.ktx2$/, '.png');
    const {w, h: alto} = medidasPng(t.origen);
    writeFileSync(join(DATOS, png), readFileSync(t.origen));
    usadas.add(basename(png));
    Object.assign(mundo.texturas[t.clave], {f: png, ancho: w, alto});
    bytesGpu += Math.ceil(w * alto * 4 * 4 / 3);
  } else {
    bytesGpu += h.tam.reduce((a, b) => a + b, 0);
  }
}
for (const f of readdirSync(join(DATOS, 'tex'))) if (!usadas.has(f)) rmSync(join(DATOS, 'tex', f));
writeFileSync(join(DATOS, 'mundo.json'), JSON.stringify(mundo));

// ---------------------------------------------------------------- gasto
function pesa(d) { return readdirSync(d, {withFileTypes: true}).reduce((s, e) => s + (e.isDirectory() ? (e.name === 'luz' ? 0 : pesa(join(d, e.name))) : statSync(join(d, e.name)).size), 0); }

function vista(v) {                            // lo que entraría en pantalla: descarte por pirámide y nivel por distancia
  const ojo = v.pos, mira = v.mira;
  const d = [mira[0] - ojo[0], mira[1] - ojo[1], mira[2] - ojo[2]], n = Math.hypot(...d);
  const f = d.map(x => x / n), r = [f[1], -f[0], 0].map(x => x / Math.hypot(f[0], f[1])), u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  const tv = Math.tan(v.fov * Math.PI / 360), th = tv * 16 / 9;
  const ve = (c, radio) => {
    const q = [c[0] - ojo[0], c[1] - ojo[1], c[2] - ojo[2]], dot = a => q[0] * a[0] + q[1] * a[1] + q[2] * a[2];
    const z = dot(f);
    return z > -radio && Math.abs(dot(r)) < z * th + radio * Math.hypot(1, th) && Math.abs(dot(u)) < z * tv + radio * Math.hypot(1, tv);
  };
  let tri = 0, llamadas = 0;
  for (const l of mundo.lotes) {
    const c = [0, 1, 2].map(k => (l.caja[k] + l.caja[k + 3]) / 2 + Z.centro[k]);
    const radio = Math.hypot(l.caja[3] - l.caja[0], l.caja[4] - l.caja[1], l.caja[5] - l.caja[2]) / 2;
    const dist = Math.hypot(...[0, 1, 2].map(k => Math.max(l.caja[k] + Z.centro[k] - ojo[k], 0, ojo[k] - l.caja[k + 3] - Z.centro[k])));
    if (dist >= l.desde_m && (l.hasta_m === null || dist < l.hasta_m) && ve(c, radio)) { tri += l.tri; llamadas += l.ranuras.length; }
  }
  for (const [nombre, m] of Object.entries(mundo.mallas)) {
    if (!mundo.instancias[nombre]) continue;
    const b = new Float32Array(new Uint8Array(readFileSync(join(DATOS, mundo.instancias[nombre].f))).buffer);
    const cuantas = m.lods.map(() => 0);
    for (let i = 0; i < b.length; i += mundo.instancias[nombre].campos ?? 5) {
      const c = [b[i] + CX, b[i + 1] + CY, b[i + 2] + CZ + (m.caja[2] + m.caja[5]) / 2 * b[i + 4]];
      const dist = Math.hypot(c[0] - ojo[0], c[1] - ojo[1], c[2] - ojo[2]);
      if ((m.distancia_max && dist > m.distancia_max) || !ve(c, m.radio * b[i + 4])) continue;
      const k = m.lods.findIndex(l => l.hasta_m === null || dist < l.hasta_m);
      if (k >= 0) cuantas[k]++;
    }
    cuantas.forEach((q, k) => {
      if (!q) return;
      tri += q * m.lods[k].tri;
      llamadas += 1 + (k === 0 && m.lods[0].tri > 3000 ? 1 : 0);
    });
  }
  return {vista: v.nombre, triangulos: tri, llamadas};
}

const porNivel = [0, 0, 0];
for (const l of mundo.lotes) porNivel[l.desde_m === 0 ? 0 : l.hasta_m === null ? 2 : 1] += l.tri;
for (const [n, m] of Object.entries(mundo.mallas)) m.lods.forEach((l, k) => { porNivel[k] += l.tri * (mundo.instancias[n]?.n ?? 0); });
const gasto = {
  disco_mb: +(pesa(DATOS) / 1e6).toFixed(1),
  gpu_texturas_mb: +(bytesGpu / 1048576).toFixed(1),
  gpu_mallas_mb: +((BYTES_MALLAS + Object.values(mundo.instancias).reduce((s, i) => s + i.n * 64, 0)) / 1048576).toFixed(1),
  texturas: trabajos.length, lotes: mundo.lotes.length, mallas_repetidas: Object.keys(mundo.mallas).length,
  instancias: Object.values(mundo.instancias).reduce((s, i) => s + i.n, 0),
  triangulos_colocados_por_nivel: porNivel,
  colision: {casillas_con_piso: col.casillas, m2: Math.round(col.casillas * col.json.paso ** 2)},
  alturas_huecos_rellenados: huecos,
  psnr_color_min: Math.min(...trabajos.filter(t => t.uso === 'color').map(t => hechos[t.clave].psnr)),
  psnr: Object.fromEntries(trabajos.map(t => [t.clave, hechos[t.clave].psnr])),
  vistas: (Z.vistas ?? []).map(vista),
  avisos: AVISOS,
};
writeFileSync(join(DATOS, 'gasto.json'), JSON.stringify(gasto, null, 1));
console.log(JSON.stringify({...gasto, psnr: undefined}, null, 1));
