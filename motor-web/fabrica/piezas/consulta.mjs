// Consulta de colision.bin en el navegador o en node. Sin dependencias: se puede copiar tal cual a los mandos.
export class Colision {
  constructor(json, buffer) {
    Object.assign(this, json);
    this.d = new Int16Array(buffer);
  }

  /** Cota del piso bajo los pies en (x, y) viniendo de la altura z, o null si ahí no se puede estar. */
  suelo(x, y, z) {
    const [nx, ny] = this.n;
    const i = Math.floor((x - this.origen[0]) / this.paso), j = Math.floor((y - this.origen[1]) / this.paso);
    if (i < 0 || j < 0 || i >= nx || j >= ny) return null;
    for (let c = 0; c < this.capas; c++) {
      const v = this.d[(c * ny + j) * nx + i];
      if (v === this.vacio) break;
      const h = this.z0 + v * this.escala;
      if (h <= z + this.escalon) return h >= z - 0.6 ? h : null;
    }
    return null;
  }

  /** Mueve los pies p = [x, y, z] en (dx, dy), resbalando por los obstáculos. Cambia p y devuelve lo avanzado. */
  mover(p, dx, dy) {
    const x = p[0], y = p[1], n = Math.ceil(Math.hypot(dx, dy) / (this.paso * 0.8)) || 1;
    for (let k = 0; k < n; k++) {
      for (const [a, b] of [[dx / n, dy / n], [dx / n, 0], [0, dy / n]]) {
        if (!a && !b) continue;
        const h = this.suelo(p[0] + a, p[1] + b, p[2]);
        if (h !== null) { p[0] += a; p[1] += b; p[2] = h; break; }
      }
    }
    return Math.hypot(p[0] - x, p[1] - y);
  }
}
