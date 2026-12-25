// Física del paseo y del vuelo, sin DOM: paso fijo y posición interpolada, así no depende de los fotogramas.
export const OJOS = 1.65, ANDAR = 1.6, CORRER = 4.5;
const H = 1 / 120, G = 9.81, SALTO = Math.sqrt(2 * G * 0.35);

export class Paseo {
  constructor(col) {
    this.col = col;
    this.p = [0, 0, 0];            // pies (andando) u ojos (volando)
    this.v = [0, 0, 0];
    this.rumbo = 0;                // radianes desde el norte, sentido horario
    this.cabeceo = 0;
    this.piso = 0;                 // cota del suelo pisado: saltar no cambia por dónde se puede ir
    this.salto = 0;
    this.suave = 0;                // el piso tal como lo sigue la vista: un escalón no da tirón
    this.enSuelo = true;
    this.volando = false;
    this.vueloVel = 8;
    this.andado = 0;
    this.acumulado = 0;
    this.previo = [0, 0, 0];
    this.zOjo = this.zAntes = 0;
    this.seguro = null;
  }

  quieto() {
    this.v = [0, 0, 0];
    this.salto = 0;
    this.enSuelo = true;
    this.piso = this.suave = this.p[2];
    this.zOjo = this.zAntes = this.p[2];
    this.previo = [...this.p];
  }

  // coloca los ojos en (x, y, z); andando, los pies bajan al suelo que haya
  poner(x, y, zOjos) {
    this.fija = null;
    if (!this.volando) {
      const s = this.col.sitio(x, y, zOjos - OJOS + 1) || this.col.cercano(x, y, zOjos) || this.seguro;
      if (s) { this.p = [...s]; this.seguro = [...s]; }
    } else this.p = [x, y, zOjos];
    this.acumulado = 0;
    this.quieto();
  }

  alternar() {
    if (!this.volando) {
      this.p = this.ojos();
      this.volando = true;
    } else {
      const [x, y, z] = this.p;
      const s = this.col.sitio(x, y, z) || this.col.cercano(x, y, z) || this.seguro;
      this.volando = false;
      if (s) this.p = [...s];
    }
    this.fija = null;
    this.quieto();
  }

  // m: {adelante, lado, subir, correr, saltar}, de -1 a 1
  avanzar(dt, m) {
    if (this.fija) {               // una vista puesta con ir() se queda clavada hasta que se toca algo
      if (!(m.adelante || m.lado || m.subir || m.saltar)) return;
      this.fija = null;
    }
    this.acumulado += Math.min(dt, 0.25);
    while (this.acumulado >= H) {
      this.previo = [...this.p];
      this.zAntes = this.zOjo;
      if (this.volando) this.volar(m); else this.andar(m);
      this.acumulado -= H;
    }
  }

  volar(m) {
    const s = Math.sin(this.rumbo), c = Math.cos(this.rumbo), cc = Math.cos(this.cabeceo);
    const vel = this.vueloVel * (m.correr ? 3 : 1), k = 1 - Math.exp(-6 * H);
    const t = [
      (s * cc * m.adelante + c * m.lado) * vel,
      (c * cc * m.adelante - s * m.lado) * vel,
      (Math.sin(this.cabeceo) * m.adelante + m.subir) * vel];
    for (let i = 0; i < 3; i++) { this.v[i] += (t[i] - this.v[i]) * k; this.p[i] += this.v[i] * H; }
  }

  andar(m) {
    const [x, y] = this.p;
    const s = Math.sin(this.rumbo), c = Math.cos(this.rumbo);
    let ix = s * m.adelante + c * m.lado, iy = c * m.adelante - s * m.lado;
    const l = Math.hypot(ix, iy);
    if (l > 1) { ix /= l; iy /= l; }
    const vel = m.correr ? CORRER : ANDAR, k = 1 - Math.exp(-(this.enSuelo ? 10 : 1.5) * H);
    this.v[0] += (ix * vel - this.v[0]) * k;
    this.v[1] += (iy * vel - this.v[1]) * k;
    if (m.saltar && this.enSuelo) { this.v[2] = SALTO; this.enSuelo = false; }

    let nx = x, ny = y;
    if (this.v[0] || this.v[1]) {
      const n = this.col.mover(x, y, this.piso, this.v[0] * H, this.v[1] * H);
      if (n) [nx, ny, this.piso] = n;
      // velocidad real: contra una pared no se sigue «corriendo»
      const rx = (nx - x) / H, ry = (ny - y) / H;
      if (Math.hypot(rx, ry) < Math.hypot(this.v[0], this.v[1]) * 0.98) { this.v[0] = rx; this.v[1] = ry; }
    }
    this.andado += Math.hypot(nx - x, ny - y);
    if (!this.enSuelo) {
      this.v[2] -= G * H;
      this.salto += this.v[2] * H;
      if (this.salto <= 0 && this.v[2] <= 0) { this.salto = this.v[2] = 0; this.enSuelo = true; }
    }
    this.p = [nx, ny, this.piso + this.salto];
    this.seguro = [nx, ny, this.piso];
    this.suave += (this.piso - this.suave) * (1 - Math.exp(-14 * H));
    this.suave = Math.max(this.piso - 0.5, Math.min(this.piso + 0.5, this.suave));
    this.zOjo = this.suave + this.salto;
  }

  // posición de los ojos para pintar, interpolada entre dos pasos
  ojos() {
    if (this.fija) return [...this.fija];
    const a = this.acumulado / H, p = this.p, q = this.previo;
    const r = [q[0] + (p[0] - q[0]) * a, q[1] + (p[1] - q[1]) * a, q[2] + (p[2] - q[2]) * a];
    if (this.volando) return r;
    const v = Math.min(Math.hypot(this.v[0], this.v[1]) / ANDAR, 1.6);
    const balanceo = this.enSuelo ? Math.sin(this.andado * 2 * Math.PI / 0.75) * 0.014 * v : 0;
    // la cota de la vista se interpola sola: los pies suben los escalones de golpe
    r[2] = this.zAntes + (this.zOjo - this.zAntes) * a + OJOS + balanceo;
    return r;
  }

  velocidad() { return Math.hypot(this.v[0], this.v[1]); }
}
