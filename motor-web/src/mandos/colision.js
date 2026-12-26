// Por dónde se anda: la rejilla de pisos que escribe «fabrica» (colision.json dice el formato; consulta.mjs la referencia).
// Ya viene sin obstáculos, sin agua, dentro del límite y con medio cuerpo de margen: basta con consultar un punto.
// Hacia fuera todo es relativo a centro, ejes del juego (z arriba).
const BAJADA = 0.6, EPS = 1e-6;

export function dentro(pol, x, y) {
  let d = false;
  for (let i = 0, j = pol.length - 1; i < pol.length; j = i++) {
    const [ax, ay] = pol[i], [bx, by] = pol[j];
    if ((ay > y) !== (by > y) && x < ax + (y - ay) * (bx - ax) / (by - ay)) d = !d;
  }
  return d;
}

export class Colision {
  constructor(json, datos, centro) {
    const { n, capas } = json;
    if (datos.length !== n[0] * n[1] * capas) throw new Error(`colision.bin tiene ${datos.length} casillas y colision.json pide ${n[0] * n[1] * capas}`);
    Object.assign(this, json);
    this.d = datos;
    this.centro = centro;
  }

  // el piso más alto de la casilla que no pase de zMax, o null
  bajo(x, y, zMax) {
    const [nx, ny] = this.n, [cx, cy, cz] = this.centro;
    const i = Math.floor((x + cx - this.origen[0]) / this.paso), j = Math.floor((y + cy - this.origen[1]) / this.paso);
    if (i < 0 || j < 0 || i >= nx || j >= ny) return null;
    for (let c = 0; c < this.capas; c++) {
      const v = this.d[(c * ny + j) * nx + i];
      if (v === this.vacio) break;
      const h = this.z0 + v * this.escala - cz;
      if (h <= zMax) return h;
    }
    return null;
  }

  // el piso bajo los pies viniendo de z: se sube un escalón y se baja como mucho BAJADA (de la terraza no se tira nadie)
  suelo(x, y, z) {
    const h = this.bajo(x, y, z + this.escalon + EPS);
    return h !== null && h >= z - BAJADA - EPS ? h : null;
  }

  // avanza (dx, dy); si de frente no se puede, prueba cada vez más de lado: así se resbala por muros en cualquier ángulo
  mover(x, y, z, dx, dy) {
    for (let g = 0; g <= 5; g++) {
      const c = Math.cos(g * Math.PI / 12), s = Math.sin(g * Math.PI / 12);
      for (const l of g ? [1, -1] : [1]) {
        const nx = x + (dx * c - dy * s * l) * c, ny = y + (dy * c + dx * s * l) * c, h = this.suelo(nx, ny, z);
        if (h === null) continue;
        // Ni siquiera en diagonal se puede cruzar la unión de dos obstáculos.
        if (nx !== x && ny !== y && this.suelo(nx, y, z) === null && this.suelo(x, ny, z) === null) continue;
        return [nx, ny, h];
      }
    }
    return null;
  }

  // ¿se puede estar de pie aquí? [x, y, z] o null
  sitio(x, y, zMax) {
    const z = this.bajo(x, y, zMax);
    return z === null ? null : [x, y, z];
  }

  // el sitio pisable más cercano, en anillos
  cercano(x, y, zMax, radio = 300) {
    for (let r = 0; r <= radio; r += r < 20 ? 0.5 : 4) {
      const n = r ? Math.min(96, Math.max(8, Math.round(r * 4))) : 1;
      for (let i = 0; i < n; i++) {
        const a = 2 * Math.PI * i / n, s = this.sitio(x + r * Math.cos(a), y + r * Math.sin(a), zMax);
        if (s) return s;
      }
    }
    return null;
  }
}

export async function cargarColision(base, mundo) {
  if (!mundo.colision) throw new Error('mundo.json no trae la colisión: rehacer los datos con fabrica/piezas/fabrica.mjs');
  const leer = async f => {
    const r = await fetch(base + f);
    if (!r.ok) throw new Error(`No se pudo leer ${f} (${r.status})`);
    return r;
  };
  const json = await (await leer(mundo.colision.json)).json();
  const datos = new Int16Array(await (await leer(mundo.colision.f)).arrayBuffer());
  return new Colision(json, datos, mundo.centro);
}
