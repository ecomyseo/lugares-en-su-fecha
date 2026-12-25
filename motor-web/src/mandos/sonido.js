// Fuente, hojas, ciudad lejana, pájaros, patos y pasos con los .wav del juego; volumen por distancia y lado por la mirada.
const PAJAROS = 33, PASOS = 5;

export class Sonido {
  constructor(base, datos) {
    this.base = base;
    this.datos = datos;              // mandos.json: fuente (absoluta)
    this.ctx = null;
    this.callado = false;
    this.zancada = 0;
    this.proximo = 3;
    this.avisos = 0;
  }

  // solo puede arrancar tras un gesto del usuario
  async arrancar() {
    if (this.ctx) return;
    const ctx = this.ctx = new AudioContext();
    this.todo = ctx.createGain();
    this.todo.gain.value = this.callado ? 0 : 1;
    this.todo.connect(ctx.destination);
    const cargar = async n => {
      try {
        const r = await fetch(`${this.base}${n}.wav`);
        if (!r.ok) throw new Error(r.status);
        return await ctx.decodeAudioData(await r.arrayBuffer());
      } catch (e) {
        console.error(`No se pudo cargar el sonido ${n}: ${e.message}`);
        return null;
      }
    };
    const varios = async (pre, n, dos) => (await Promise.all(Array.from({ length: n }, (_, i) =>
      cargar(pre + String(i + 1).padStart(dos, '0'))))).filter(Boolean);
    const [agua, viento, ciudad, pato] = await Promise.all(['agua', 'viento', 'ciudad', 'pato_01'].map(cargar));
    const bucle = buf => {
      const g = ctx.createGain(), p = ctx.createStereoPanner();
      g.gain.value = 0;
      g.connect(p).connect(this.todo);
      if (buf) {
        const s = ctx.createBufferSource();
        s.buffer = buf; s.loop = true;
        s.connect(g);
        s.start(0, Math.random() * buf.duration);
      }
      return { g: g.gain, p: p.pan };
    };
    this.agua = bucle(agua); this.viento = bucle(viento); this.ciudad = bucle(ciudad);
    this.pato = pato;
    [this.pajaros, this.duro, this.hierba, this.hojas] = await Promise.all([
      varios('pajaro_', PAJAROS, 2), varios('paso_duro_', PASOS, 1), varios('paso_hierba_', PASOS, 1), varios('paso_hojas_', PASOS, 1)]);
  }

  silenciar(si = !this.callado) {
    this.callado = si;
    if (this.ctx) this.todo.gain.setTargetAtTime(si ? 0 : 1, this.ctx.currentTime, 0.05);
    return si;
  }

  pausar(si) { if (this.ctx) si ? this.ctx.suspend() : this.ctx.resume(); }

  suelto(buf, volumen, lado = 0, tono = 1) {
    if (!buf) return;
    const s = this.ctx.createBufferSource(), g = this.ctx.createGain(), p = this.ctx.createStereoPanner();
    s.buffer = buf; s.playbackRate.value = tono;
    g.gain.value = volumen; p.pan.value = lado;
    s.connect(g).connect(p).connect(this.todo);
    s.start();
  }

  // ojos en coordenadas absolutas del juego
  actualizar(dt, x, y, z, rumbo, paseo, blando) {
    if (!this.hierba) return;
    const t = this.ctx.currentTime, poner = (a, v) => a.setTargetAtTime(v, t, 0.15);
    const alto = Math.max(0, z - 20);
    const [fx, fy, fz] = this.datos.fuente;
    const d = Math.hypot(fx - x, fy - y, fz - z);
    poner(this.agua.g, 0.8 / (1 + (d / 11) ** 2));
    poner(this.agua.p, Math.sin(Math.atan2(fx - x, fy - y) - rumbo) * Math.min(1, d / 8) * 0.8);
    poner(this.viento.g, 0.2 + Math.min(0.5, alto / 90));
    poner(this.ciudad.g, 0.14 + Math.min(0.3, alto / 200));

    if ((this.proximo -= dt) <= 0) {
      this.proximo = 1.8 + Math.random() * 6;
      const lejos = Math.random();
      this.suelto(this.pajaros[Math.random() * this.pajaros.length | 0], 0.32 * (1 - 0.75 * lejos) / (1 + alto / 30), Math.random() * 1.6 - 0.8, 0.93 + Math.random() * 0.13);
      if (d < 60 && Math.random() < 0.12) this.suelto(this.pato, 0.25, Math.random() - 0.5);
    }

    if (!paseo.volando && paseo.enSuelo && paseo.velocidad() > 0.3) {
      const corre = paseo.velocidad() > 2.6;
      if (paseo.andado - this.zancada >= (corre ? 1.25 : 0.75)) {
        this.zancada = paseo.andado;
        const uno = (de, v) => this.suelto(de[Math.random() * de.length | 0], v, 0, 0.92 + Math.random() * 0.16);
        const fuerza = corre ? 0.55 : 0.32;
        uno(blando ? this.hierba : this.duro, fuerza);
        // octubre: en la hierba casi siempre se pisan hojas; en la losa, de vez en cuando
        if (Math.random() < (blando ? 0.75 : 0.18)) uno(this.hojas, fuerza * 0.8);
      }
    }
  }
}
