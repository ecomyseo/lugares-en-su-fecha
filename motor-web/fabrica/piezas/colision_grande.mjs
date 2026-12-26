// La misma rejilla de pisos que colision.mjs (mismo colision.bin y colision.json) para zonas de kilómetros: sin una lista por casilla
// y sin guardar los triángulos. Se usa con fabrica.colision = {paso} en zona.json. Primero todos los suelos y después los obstáculos.
import {dentro, rasterizar, ESCALON, CABEZA} from './colision.mjs';

const VACIO = -32768, HUECOS = 5;

function normalZ(t) {
  const ux = t[3] - t[0], uy = t[4] - t[1], uz = t[5] - t[2], vx = t[6] - t[0], vy = t[7] - t[1], vz = t[8] - t[2];
  const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  return z / (Math.hypot(x, y, z) || 1);
}

export function rejillaGrande({limite, paso, z0, inicio, vetos = [], capas: CAPAS = 3}) {
  const xs = limite.map(p => p[0]), ys = limite.map(p => p[1]);
  const x0 = Math.floor(Math.min(...xs)), y0 = Math.floor(Math.min(...ys));
  const nx = Math.ceil((Math.max(...xs) - x0) / paso), ny = Math.ceil((Math.max(...ys) - y0) / paso), N = nx * ny;
  const xMax = x0 + nx * paso, yMax = y0 + ny * paso;
  const pisos = new Int16Array(N * HUECOS).fill(VACIO), hondo = new Int16Array(N).fill(VACIO);
  const escalon = Math.round(ESCALON * 100), cabeza = Math.round(CABEZA * 100);
  const cm = z => Math.max(-32000, Math.min(32000, Math.round((z - z0) * 100)));
  const empinados = [];
  let cerrado = false;

  // de mayor a menor; a menos de un escalón son el mismo piso y manda el de arriba
  function meter(k, v) {
    const b = k * HUECOS;
    for (let n = 0; n < HUECOS; n++) {
      const w = pisos[b + n];
      if (w !== VACIO && Math.abs(w - v) <= escalon) { if (v > w) pisos[b + n] = v; return; }
      if (w === VACIO || v > w) {
        for (let m = HUECOS - 1; m > n; m--) pisos[b + m] = pisos[b + m - 1];
        pisos[b + n] = v;
        return;
      }
    }
  }
  function quitar(k, n) {
    const b = k * HUECOS;
    for (let m = n; m < HUECOS - 1; m++) pisos[b + m] = pisos[b + m + 1];
    pisos[b + HUECOS - 1] = VACIO;
  }
  function tapar(x, y, v) {
    const i = Math.floor((x - x0) / paso), j = Math.floor((y - y0) / paso);
    if (i < 0 || j < 0 || i >= nx || j >= ny) return;
    const k = j * nx + i, b = k * HUECOS;
    for (let n = HUECOS - 1; n >= 0; n--) { const w = pisos[b + n]; if (w !== VACIO && v > w + escalon && v < w + cabeza) quitar(k, n); }
  }
  // sin altura para pasar por debajo no hay piso
  function cerrarSuelos() {
    if (cerrado) return;
    cerrado = true;
    for (let k = 0; k < N; k++) {
      const b = k * HUECOS;
      for (let n = 1; n < HUECOS && pisos[b + n] !== VACIO;) if (pisos[b + n - 1] - pisos[b + n] <= cabeza) quitar(k, n); else n++;
    }
    for (const t of empinados) obstaculo(t);
    empinados.length = 0;
  }
  function obstaculo(t) {
    cerrarSuelos();
    if (Math.max(t[0], t[3], t[6]) < x0 || Math.min(t[0], t[3], t[6]) > xMax || Math.max(t[1], t[4], t[7]) < y0 || Math.min(t[1], t[4], t[7]) > yMax) return;
    const lado = Math.max(Math.hypot(t[3] - t[0], t[4] - t[1], t[5] - t[2]), Math.hypot(t[6] - t[0], t[7] - t[1], t[8] - t[2]), Math.hypot(t[6] - t[3], t[7] - t[4], t[8] - t[5]));
    const n = Math.min(400, Math.ceil(lado / (paso * 0.4)) || 1);
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) {
      const u = a / n, v = b / n, w = 1 - u - v;
      tapar(u * t[3] + v * t[6] + w * t[0], u * t[4] + v * t[7] + w * t[1], cm(u * t[5] + v * t[8] + w * t[2]));
    }
  }

  return {
    suelo(t) {
      if (normalZ(t) > 0.7) rasterizar(t, x0, y0, paso, nx, ny, (i, j, z) => meter(j * nx + i, cm(z)));
      else empinados.push(t);
    },
    obstaculo,
    circulo(cx, cy, r, za, zb) {
      cerrarSuelos();
      const e = paso * 0.4;
      for (let y = cy - r; y <= cy + r; y += e) for (let x = cx - r; x <= cx + r; x += e) {
        if ((x - cx) ** 2 + (y - cy) ** 2 > r * r) continue;
        for (let z = za; z <= zb; z += 0.3) tapar(x, y, cm(z));
      }
    },
    agua(t) { rasterizar(t, x0, y0, paso, nx, ny, (i, j, z) => { const k = j * nx + i; hondo[k] = Math.max(hondo[k], cm(z)); }); },

    terminar() {
      cerrarSuelos();
      // límite, vetos y agua; las casillas fuera del polígono se miran por filas
      for (let j = 0; j < ny; j++) {
        const y = y0 + (j + 0.5) * paso;
        for (let i = 0; i < nx; i++) {
          const k = j * nx + i, b = k * HUECOS;
          if (pisos[b] === VACIO) continue;
          const x = x0 + (i + 0.5) * paso;
          if (!dentro(limite, x, y) || vetos.some(v => (x - v[0]) ** 2 + (y - v[1]) ** 2 < v[2] * v[2])) { pisos.fill(VACIO, b, b + HUECOS); continue; }
          if (hondo[k] !== VACIO) for (let n = HUECOS - 1; n >= 0; n--) if (pisos[b + n] !== VACIO && pisos[b + n] <= hondo[k] + 2) quitar(k, n);
        }
      }
      // medio cuerpo de margen: un piso vale si sus cuatro vecinas tienen otro a menos de un escalón
      const vecino = (i, j, v) => {
        if (i < 0 || j < 0 || i >= nx || j >= ny) return false;
        const b = (j * nx + i) * HUECOS;
        for (let n = 0; n < HUECOS && pisos[b + n] !== VACIO; n++) if (Math.abs(pisos[b + n] - v) <= escalon) return true;
        return false;
      };
      const margen = new Int16Array(N * HUECOS).fill(VACIO);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        const b = (j * nx + i) * HUECOS;
        for (let n = 0, m = 0; n < HUECOS && pisos[b + n] !== VACIO; n++) {
          const v = pisos[b + n];
          if (vecino(i - 1, j, v) && vecino(i + 1, j, v) && vecino(i, j - 1, v) && vecino(i, j + 1, v)) margen[b + m++] = v;
        }
      }
      // solo queda lo que se alcanza andando desde el inicio
      const ii = Math.floor((inicio[0] - x0) / paso), ij = Math.floor((inicio[1] - y0) / paso);
      let ik = -1, primero = -1, mejor = 8 * 8;             // si algo tapa el inicio (un coche aparcado), la casilla libre más cercana, hasta 8 m
      const radio = Math.ceil(8 / paso);
      for (let j = Math.max(0, ij - radio); j <= Math.min(ny - 1, ij + radio); j++) for (let i = Math.max(0, ii - radio); i <= Math.min(nx - 1, ii + radio); i++) {
        const d = ((i - ii) ** 2 + (j - ij) ** 2) * paso * paso, k = j * nx + i;
        if (d >= mejor) continue;
        for (let n = 0; n < HUECOS; n++) if (margen[k * HUECOS + n] !== VACIO && Math.abs(margen[k * HUECOS + n] - cm(inicio[2])) < 100) { ik = k; primero = n; mejor = d; break; }
      }
      if (primero < 0) throw new Error(`colisión: en el inicio ${inicio} no hay piso ni a 8 m`);
      const corrido = mejor > 0 ? [x0 + (ik % nx + 0.5) * paso, y0 + (Math.floor(ik / nx) + 0.5) * paso, Math.sqrt(mejor)] : null;
      const visto = new Uint8Array(N), cola = [ik * 8 + primero];
      visto[ik] = 1 << primero;
      while (cola.length) {
        const c = cola.pop(), k = c >>> 3, i = k % nx, j = (k - i) / nx, v = margen[k * HUECOS + (c & 7)];
        for (const q of [i > 0 ? k - 1 : -1, i < nx - 1 ? k + 1 : -1, j > 0 ? k - nx : -1, j < ny - 1 ? k + nx : -1]) {
          if (q < 0) continue;
          for (let m = 0; m < HUECOS; m++) {
            const w = margen[q * HUECOS + m];
            if (w !== VACIO && !(visto[q] >> m & 1) && Math.abs(w - v) <= escalon) { visto[q] |= 1 << m; cola.push(q * 8 + m); }
          }
        }
      }
      const bin = new Int16Array(N * CAPAS).fill(VACIO);
      let casillas = 0, sobran = 0, sueltas = 0;
      for (let k = 0; k < N; k++) {
        let m = 0, habia = false;
        for (let n = 0; n < HUECOS; n++) {
          if (margen[k * HUECOS + n] === VACIO) break;
          habia = true;
          if (!(visto[k] >> n & 1)) continue;
          if (m < CAPAS) bin[m++ * N + k] = margen[k * HUECOS + n];
          else sobran++;
        }
        casillas += m > 0;
        sueltas += habia && !m;
      }
      const json = {paso, origen: [x0, y0], n: [nx, ny], capas: CAPAS, z0, escala: 0.01, vacio: VACIO, escalon: ESCALON,
        formato: 'Int16 little-endian, capas seguidas; en cada capa x corre antes que y. cota = z0 + v * escala. Capa 0 = piso más alto. '
          + 'El margen de medio cuerpo ya está quitado.'};
      return {json, bin, casillas, sobran, sueltas, corrido};
    },
  };
}
