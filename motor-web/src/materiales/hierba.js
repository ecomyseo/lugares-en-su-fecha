// Matas de césped alrededor del jugador (port de VHierba.cpp).
// Terreno: el de Central Park en tex/hierba.bin; los demás mundos traen el suyo en datos/hierba.json + hierba.bin (mundo.hierba), por zonas.
import * as THREE from 'three';

let datos = null;
export function leerHierba() {
  datos ??= fetch(new URL('tex/hierba.bin', import.meta.url)).then(async r => {
    if (!r.ok) throw new Error('hierba.bin: ' + r.status);
    const b = await r.arrayBuffer(), [lado, x0, y0] = new Int32Array(b, 0, 3);
    return { lado, x0, y0, cota: new Int16Array(b, 12, lado * lado), dens: new Uint8Array(b, 12 + lado * lado * 2, lado * lado) };
  });
  return datos;
}

// datos/hierba.json: {zonas: [{x0, y1, alto, cota: {n, m, paso, de}, dens: {n, m, paso, de}}]}; de = dónde empieza en el .bin (cota en cm, int16; densidad, u8)
export async function leerZonas(base) {
  const pide = async f => { const r = await fetch(base + f, { cache: 'no-cache' }); if (!r.ok) throw new Error(f + ': ' + r.status); return r; };
  const [j, b] = await Promise.all([pide('hierba.json').then(r => r.json()), pide('hierba.bin').then(r => r.arrayBuffer())]);
  return j.zonas.map(z => ({ ...z, cota: { ...z.cota, v: new Int16Array(b, z.cota.de, z.cota.n * z.cota.m) }, dens: { ...z.dens, v: new Uint8Array(b, z.dens.de, z.dens.n * z.dens.m) } }));
}

const azar = (x, y, s) => {
  let h = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(s, 83492791)) | 0;
  h ^= h >>> 13;
  h = Math.imul(h, 0x5bd1e995);
  return ((h ^ (h >>> 15)) >>> 0 & 0xffffff) / 0x1000000;
};

const lee = (g, i, j) => g.v[Math.min(g.m - 1, Math.max(0, j)) * g.n + Math.min(g.n - 1, Math.max(0, i))];
function terreno(zonas) {
  const dens = (z, x, y) => lee(z.dens, Math.floor((x - z.x0) / z.dens.paso), Math.floor((z.y1 - y) / z.dens.paso));
  // las cajas de dos zonas vecinas pueden pisarse: manda la que tiene hierba en ese punto
  const de = (x, y) => {
    let otra;
    for (const z of zonas) {
      if (!(x >= z.x0 && y <= z.y1 && x < z.x0 + z.dens.n * z.dens.paso && y > z.y1 - z.dens.m * z.dens.paso)) continue;
      if (dens(z, x, y)) return z;
      otra ??= z;
    }
    return otra;
  };
  return {
    alto: (x, y) => de(x, y)?.alto ?? 1,
    altura(x, y) {
      const z = de(x, y);
      if (!z) return -1e4;
      const g = z.cota, c = (x - z.x0) / g.paso - 0.5, f = (z.y1 - y) / g.paso - 0.5, i = Math.floor(c), j = Math.floor(f), a = c - i, b = f - j;
      return ((lee(g, i, j) * (1 - a) + lee(g, i + 1, j) * a) * (1 - b) + (lee(g, i, j + 1) * (1 - a) + lee(g, i + 1, j + 1) * a) * b) / 100;
    },
    densidad(x, y) {
      const z = de(x, y);
      return z ? dens(z, x, y) / 255 : 0;
    },
  };
}

// geometrias: [cerca_a, cerca_b, lejos_a, lejos_b] de salida/cesped; centro: el de mundo.json; zonas: leerZonas(), o nada en Central Park.
// Cuatro llamadas de dibujo.
export async function crearHierba({ geometrias, material, centro, zonas, radio = 21, paso = 0.85, maximo = 2000 }) {
  if (!zonas) {
    const { lado, x0, y0, cota, dens } = await leerHierba();
    zonas = [{ x0, y1: y0, alto: 1, cota: { n: lado, m: lado, paso: 1, v: cota }, dens: { n: lado, m: lado, paso: 1, v: dens } }];
  }
  const { altura, densidad, alto } = terreno(zonas);
  const grupo = new THREE.Group();
  const mallas = geometrias.map(g => {
    const m = new THREE.InstancedMesh(g, material, maximo);
    m.count = 0;
    m.frustumCulled = false;
    grupo.add(m);
    return m;
  });
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), P = new THREE.Vector3(), E = new THREE.Vector3(), N = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  let ultima = '';

  function actualizar(camara) {
    const gx = camara.position.x + centro[0], gy = centro[1] - camara.position.z, gz = camara.position.y + centro[2];
    const suelo = altura(gx, gy), alcance = suelo > -1e3 && gz - suelo > 25 ? 0 : radio;
    const clave = `${Math.round(gx / 3)},${Math.round(gy / 3)},${alcance}`;
    if (clave === ultima) return;
    ultima = clave;
    const n = [0, 0, 0, 0], k = Math.ceil(alcance / paso), cx = Math.round(gx / paso), cy = Math.round(gy / paso);
    for (let i = cx - k; alcance && i <= cx + k; i++) for (let j = cy - k; j <= cy + k; j++) {
      const x = (i + (azar(i, j, 1) - 0.5) * 0.7) * paso, y = (j + (azar(i, j, 2) - 0.5) * 0.7) * paso;
      const d = Math.hypot(x - gx, y - gy);
      if (d > alcance) continue;
      const D = densidad(x, y);
      if (D < 0.05 || azar(i, j, 3) > D * 1.15) continue;
      // que ninguna mata asome sobre la acera
      if (densidad(x + 0.6, y) < 0.05 || densidad(x - 0.6, y) < 0.05 || densidad(x, y + 0.6) < 0.05 || densidad(x, y - 0.6) < 0.05) continue;
      const cual = Math.floor(azar(i, j, 6) * 2) + (d > alcance * 0.36 ? 2 : 0);
      if (n[cual] >= maximo) continue;
      N.set(altura(x - 0.5, y) - altura(x + 0.5, y), 1, -(altura(x, y - 0.5) - altura(x, y + 0.5))).normalize();
      q.setFromUnitVectors(UP, N).multiply(q2.setFromAxisAngle(UP, azar(i, j, 4) * Math.PI * 2));
      P.set(x - centro[0], altura(x, y) - 0.012 - centro[2], centro[1] - y);
      E.set(1, (0.8 + azar(i, j, 5) * 0.5) * (0.7 + 0.3 * D) * alto(x, y), 1);
      mallas[cual].setMatrixAt(n[cual]++, M.compose(P, q, E));
    }
    mallas.forEach((m, c) => { m.count = n[c]; m.instanceMatrix.needsUpdate = true; });
  }
  return { grupo, actualizar, altura };
}
