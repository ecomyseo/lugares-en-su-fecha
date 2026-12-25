// Suelo por el que se anda (varios pisos por casilla) a partir de la geometría de verdad. La consulta está en consulta.mjs.
const PASO = 0.25, CAPAS = 3, VACIO = -32768;
export const ESCALON = 0.42, CABEZA = 1.7;

export function dentro(pol, x, y) {
  let s = false;
  for (let i = 0, j = pol.length - 1; i < pol.length; j = i++) {
    const [xi, yi] = pol[i], [xj, yj] = pol[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) s = !s;
  }
  return s;
}

// llama f(columna, fila, z) en cada centro de casilla que cubre el triángulo (juego: x, y, z arriba)
export function rasterizar(t, x0, y0, paso, nx, ny, f) {
  const [ax, ay, az, bx, by, bz, cx, cy, cz] = t;
  const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
  if (Math.abs(d) < 1e-9) return;
  const i0 = Math.max(0, Math.ceil((Math.min(ax, bx, cx) - x0) / paso - 0.5)), i1 = Math.min(nx - 1, Math.floor((Math.max(ax, bx, cx) - x0) / paso - 0.5));
  const j0 = Math.max(0, Math.ceil((Math.min(ay, by, cy) - y0) / paso - 0.5)), j1 = Math.min(ny - 1, Math.floor((Math.max(ay, by, cy) - y0) / paso - 0.5));
  for (let j = j0; j <= j1; j++) {
    const y = y0 + (j + 0.5) * paso;
    for (let i = i0; i <= i1; i++) {
      const x = x0 + (i + 0.5) * paso;
      const u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d;
      if (u >= -1e-4 && v >= -1e-4 && u + v <= 1.0001) f(i, j, u * az + v * bz + (1 - u - v) * cz);
    }
  }
}

function normalZ(t) {
  const ux = t[3] - t[0], uy = t[4] - t[1], uz = t[5] - t[2], vx = t[6] - t[0], vy = t[7] - t[1], vz = t[8] - t[2];
  const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  return z / (Math.hypot(x, y, z) || 1);
}

/** suelos, obstaculos, agua: listas de triángulos (9 números); circulos: [x, y, radio, z0, z1]; inicio: [x, y, z] del que parte lo alcanzable. */
export function construir({limite, suelos, obstaculos, agua, circulos, vetos = [], inicio, z0}) {
  const xs = limite.map(p => p[0]), ys = limite.map(p => p[1]);
  const x0 = Math.floor(Math.min(...xs)), y0 = Math.floor(Math.min(...ys));
  const nx = Math.ceil((Math.max(...xs) - x0) / PASO), ny = Math.ceil((Math.max(...ys) - y0) / PASO);
  const pisos = Array.from({length: nx * ny}, () => []);

  const otros = [];
  for (const t of suelos) {
    if (normalZ(t) > 0.7) rasterizar(t, x0, y0, PASO, nx, ny, (i, j, z) => pisos[j * nx + i].push(z));
    else otros.push(t);
  }
  // capas a menos de un escalón son el mismo piso: manda la de arriba
  for (let k = 0; k < pisos.length; k++) {
    const l = pisos[k].sort((a, b) => b - a), out = [];
    for (const z of l) if (!out.length || out[out.length - 1] - z > ESCALON) out.push(z);
    pisos[k] = out.filter((z, n) => n === 0 || out[n - 1] - z > CABEZA);      // sin altura para pasar por debajo
  }

  const tapar = (x, y, z) => {
    const i = Math.floor((x - x0) / PASO), j = Math.floor((y - y0) / PASO);
    if (i < 0 || j < 0 || i >= nx || j >= ny) return;
    const l = pisos[j * nx + i];
    for (let n = l.length - 1; n >= 0; n--) if (z > l[n] + ESCALON && z < l[n] + CABEZA) l.splice(n, 1);
  };
  const xMax = x0 + nx * PASO, yMax = y0 + ny * PASO;
  for (const lista of [otros, obstaculos]) for (const t of lista) {
    if (Math.max(t[0], t[3], t[6]) < x0 || Math.min(t[0], t[3], t[6]) > xMax || Math.max(t[1], t[4], t[7]) < y0 || Math.min(t[1], t[4], t[7]) > yMax) continue;
    const lado = Math.max(Math.hypot(t[3] - t[0], t[4] - t[1], t[5] - t[2]), Math.hypot(t[6] - t[0], t[7] - t[1], t[8] - t[2]), Math.hypot(t[6] - t[3], t[7] - t[4], t[8] - t[5]));
    const n = Math.min(400, Math.ceil(lado / 0.1) || 1);
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) {
      const u = a / n, v = b / n, w = 1 - u - v;
      tapar(u * t[3] + v * t[6] + w * t[0], u * t[4] + v * t[7] + w * t[1], u * t[5] + v * t[8] + w * t[2]);
    }
  }
  for (const [cx, cy, r, za, zb] of circulos) {
    for (let y = cy - r; y <= cy + r; y += 0.1) for (let x = cx - r; x <= cx + r; x += 0.1) {
      if ((x - cx) ** 2 + (y - cy) ** 2 > r * r) continue;
      for (let z = za; z <= zb; z += 0.3) tapar(x, y, z);
    }
  }
  const hondo = new Float32Array(nx * ny).fill(-1e9);
  for (const t of agua) rasterizar(t, x0, y0, PASO, nx, ny, (i, j, z) => { hondo[j * nx + i] = Math.max(hondo[j * nx + i], z); });
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i, x = x0 + (i + 0.5) * PASO, y = y0 + (j + 0.5) * PASO;
    if (!dentro(limite, x, y) || vetos.some(v => (x - v[0]) ** 2 + (y - v[1]) ** 2 < v[2] * v[2])) pisos[k] = [];
    else pisos[k] = pisos[k].filter(z => z > hondo[k] + 0.02);
  }

  // medio cuerpo de margen: un piso vale si sus cuatro vecinas tienen otro a menos de un escalón
  const vecino = (i, j, z) => i >= 0 && j >= 0 && i < nx && j < ny && pisos[j * nx + i].some(w => Math.abs(w - z) <= ESCALON);
  const margen = pisos.map((l, k) => {
    const i = k % nx, j = (k / nx) | 0;
    return l.filter(z => vecino(i - 1, j, z) && vecino(i + 1, j, z) && vecino(i, j - 1, z) && vecino(i, j + 1, z));
  });

  // solo queda lo que se alcanza andando desde el inicio (fuera los tejados y pretiles sueltos)
  const ii = Math.floor((inicio[0] - x0) / PASO), ij = Math.floor((inicio[1] - y0) / PASO);
  const primero = margen[ij * nx + ii].findIndex(z => Math.abs(z - inicio[2]) < 1);
  if (primero < 0) throw new Error(`colisión: en el inicio ${inicio} no hay piso (hay ${margen[ij * nx + ii]})`);
  const visto = margen.map(l => l.map(() => false));
  const cola = [[ii, ij, primero]];
  visto[ij * nx + ii][primero] = true;
  while (cola.length) {
    const [i, j, n] = cola.pop(), z = margen[j * nx + i][n];
    for (const [a, b] of [[i - 1, j], [i + 1, j], [i, j - 1], [i, j + 1]]) {
      if (a < 0 || b < 0 || a >= nx || b >= ny) continue;
      const l = margen[b * nx + a];
      for (let m = 0; m < l.length; m++) if (!visto[b * nx + a][m] && Math.abs(l[m] - z) <= ESCALON) { visto[b * nx + a][m] = true; cola.push([a, b, m]); }
    }
  }

  const bin = new Int16Array(nx * ny * CAPAS).fill(VACIO);
  let casillas = 0, sobran = 0;
  margen.forEach((l, k) => {
    const v = l.filter((_, n) => visto[k][n]);
    casillas += v.length > 0;
    sobran += Math.max(0, v.length - CAPAS);
    v.slice(0, CAPAS).forEach((z, c) => { bin[c * nx * ny + k] = Math.round((z - z0) * 100); });
  });
  const json = {paso: PASO, origen: [x0, y0], n: [nx, ny], capas: CAPAS, z0, escala: 0.01, vacio: VACIO, escalon: ESCALON,
    formato: 'Int16 little-endian, capas seguidas; en cada capa x corre antes que y. cota = z0 + v * escala (metros, ejes del juego, z real). '
      + 'La casilla (i, j) cubre origen + [i, j] * paso. Capa 0 = piso más alto. El margen de medio cuerpo ya está quitado: se consulta un punto. '
      + 'Piso bajo los pies: el más alto que no pase de z + escalon (ver fabrica/piezas/consulta.mjs).'};
  return {json, bin, casillas, sobran};
}
