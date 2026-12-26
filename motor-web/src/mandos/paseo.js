// Física del paseo y del vuelo, sin DOM: paso fijo y posición interpolada, así no depende de los fotogramas.
export const OJOS = 1.65, ANDAR = 1.85, CORRER = 5.8;
const ACELERACION = 2.7, PASO = 0.88, PASO_CORRIENDO = 1.52;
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
    this.pasos = 0;
    this.fisica = true;
    this.pideSalto = this.pulsabaSalto = false;
    this.acumulado = 0;
    this.previo = [0, 0, 0];
    this.zOjo = this.zAntes = 0;
    this.seguro = null;
  }

  quieto() {
    this.acumulado = 0;
    this.pideSalto = false;
    this.v = [0, 0, 0];
    this.salto = 0;
    this.enSuelo = true;
    this.piso = this.suave = this.p[2];
    this.zOjo = this.zAntes = this.p[2];
    this.previo = [...this.p];
  }

  // El paseo sencillo comparte las superficies y las barreras del normal.
  cambiarFisica(activa) {
    if (this.fisica === activa) return;
    this.fisica = activa;
    this.pideSalto = false;
    if (this.volando) return;
    this.p[2] = this.piso;
    this.quieto();
  }

  // coloca los ojos en (x, y, z); andando, los pies bajan al suelo que haya
  poner(x, y, zOjos) {
    this.fija = null;
    if (!this.volando) {
      const s = this.col.sitio(x, y, zOjos - OJOS + 1) || this.col.cercano(x, y, zOjos) || this.seguro;
      if (s) { this.p = [...s]; this.seguro = [...s]; }
    } else this.p = [x, y, zOjos];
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
    if (m.saltar && !this.pulsabaSalto && this.fisica && !this.volando && this.enSuelo) this.pideSalto = true;
    this.pulsabaSalto = !!m.saltar;
    if (this.fija) {               // una vista puesta con ir() se queda clavada hasta que se toca algo
      if (!(m.adelante || m.lado || (this.volando && m.subir) || this.pideSalto)) return;
      this.fija = null;
    }
    this.acumulado += Math.min(dt, 0.25);
    while (this.acumulado + 1e-12 >= H) {
      this.previo = [...this.p];
      this.zAntes = this.zOjo;
      if (this.volando) this.volar(m); else this.andar(m);
      this.acumulado = Math.max(0, this.acumulado - H);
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
    const anterior = this.velocidad();
    const vel = m.correr ? CORRER : ANDAR;
    const respuesta = !this.enSuelo ? 1.5 : l ? 10 : 16;
    const k = this.fisica ? 1 - Math.exp(-respuesta * H) : 1;
    this.v[0] += (ix * vel - this.v[0]) * k;
    this.v[1] += (iy * vel - this.v[1]) * k;
    // La carrera se gana con distancia libre. Al chocar se pierde el impulso.
    const tope = this.enSuelo ? Math.max(ANDAR, anterior + ACELERACION * H) : anterior;
    const rapidez = this.velocidad();
    if (rapidez > tope) {
      this.v[0] *= tope / rapidez;
      this.v[1] *= tope / rapidez;
    } else if (rapidez < 0.001) this.v[0] = this.v[1] = 0;
    if (this.pideSalto && this.enSuelo) { this.v[2] = SALTO; this.enSuelo = false; }
    this.pideSalto = false;

    let nx = x, ny = y;
    if (this.v[0] || this.v[1]) {
      const n = this.col.mover(x, y, this.piso, this.v[0] * H, this.v[1] * H);
      if (n) [nx, ny, this.piso] = n;
      // velocidad real: contra una pared no se sigue «corriendo»
      const rx = (nx - x) / H, ry = (ny - y) / H;
      if (Math.hypot(rx, ry) < Math.hypot(this.v[0], this.v[1]) * 0.98) { this.v[0] = rx; this.v[1] = ry; }
    }
    const recorrido = Math.hypot(nx - x, ny - y);
    const carrera = Math.min(1, Math.max(0, (recorrido / H - ANDAR) / (CORRER - ANDAR)));
    if (this.enSuelo) {
      this.andado += recorrido;
      this.pasos += recorrido / (PASO + (PASO_CORRIENDO - PASO) * carrera);
    }
    if (!this.enSuelo) {
      // La trayectoria sigue la gravedad en coordenadas del mundo, incluso sobre escaleras.
      this.v[2] -= G * H;
      this.salto = this.p[2] + this.v[2] * H - this.piso;
      if (this.salto <= 0) { this.salto = this.v[2] = 0; this.enSuelo = true; }
    }
    this.p = [nx, ny, this.piso + this.salto];
    this.seguro = [nx, ny, this.piso];
    const maximo = (1.95 + 3.2 * carrera) * H;
    const ajuste = (this.piso - this.suave) * (1 - Math.exp(-14 * H));
    this.suave = this.enSuelo ? this.suave + Math.max(-maximo, Math.min(maximo, ajuste)) : this.piso;
    this.zOjo = this.suave + this.salto;
  }

  // posición de los ojos para pintar, interpolada entre dos pasos
  ojos() {
    if (this.fija) return [...this.fija];
    const a = this.acumulado / H, p = this.p, q = this.previo;
    const r = [q[0] + (p[0] - q[0]) * a, q[1] + (p[1] - q[1]) * a, q[2] + (p[2] - q[2]) * a];
    if (this.volando) return r;
    const v = Math.min(Math.hypot(this.v[0], this.v[1]) / ANDAR, 1.6);
    const balanceo = this.fisica && this.enSuelo ? Math.sin(this.pasos * 2 * Math.PI) * 0.014 * v : 0;
    // la cota de la vista se interpola sola: los pies suben los escalones de golpe
    r[2] = this.zAntes + (this.zOjo - this.zAntes) * a + OJOS + balanceo;
    return r;
  }

  velocidad() { return Math.hypot(this.v[0], this.v[1]); }
}
