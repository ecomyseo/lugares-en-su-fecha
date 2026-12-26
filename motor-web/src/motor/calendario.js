import { diaJuliano, sol, horizonte, lunaVista, pasos, refraccion } from './astros.js';
import { Noche } from './noche.js';
import { comunes } from './luz.glsl.js';

// Latitud y longitud geográficas del lugar de juego, en grados. El rumbo de la cuadrícula va por separado.
const houston = ['Houston', 29.7215907, -95.3909695, 'America/Chicago'];
const lugares = {
  'boston-1981': ['Boston', 42.36785, -71.0548, 'America/New_York'],
  'brooklyn-1980': ['Brooklyn', 40.61136, -74.03331, 'America/New_York'],
  'san-francisco-1980': ['San Francisco', 37.79194, -122.41028, 'America/Los_Angeles'],
  'plaza-lafayette-1981': ['Nueva Orleans', 29.94845, -90.0709, 'America/Chicago'],
  'hermann-park-1981': houston, 'hermann-park-hoy': houston,
};
const DIA = 86400000, MINUTO = 60000;

export function ubicacion(nombre, zona) {
  const definicion = lugares[nombre];
  if (!definicion || !Number.isFinite(Date.parse(zona.sol?.momento_utc))) return null;
  const [ciudad, lat, lon, huso] = definicion;
  return { ciudad, lat, lon, huso, desvio: zona.desvio ?? 0, inicio: Date.parse(zona.sol.momento_utc) };
}

export class Efemerides {
  constructor(sitio) {
    this.sitio = sitio;
    this.reloj = new Intl.DateTimeFormat('sv-SE', {
      timeZone: sitio.huso, year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hourCycle:'h23',
    });
  }

  local(ms) {
    const p = Object.fromEntries(this.reloj.formatToParts(ms).map(c => [c.type, c.value]));
    return { fecha: [p.year, p.month, p.day].join('-'), hora: [p.hour, p.minute].join(':') };
  }

  instante(fecha, hora) {
    // Comprobar los dos desfases del día. Si se repite una hora en otoño se usa la primera.
    const literal = fecha + 'T' + hora, marca = Date.parse(literal + ':00Z');
    if (!Number.isFinite(marca) || new Date(marca).toISOString().slice(0,16) !== literal) throw Error('Revisa la fecha y la hora.');
    const posibilidades = [];
    for (const t of [marca - DIA, marca + DIA]) {
      const dato = this.local(t);
      const ms = marca + t - Date.parse(dato.fecha + 'T' + dato.hora + ':00Z');
      const p = this.local(ms);
      if (p.fecha === fecha && p.hora === hora) posibilidades.push(ms);
    }
    if (!posibilidades.length) throw Error('Esa hora no existe por el cambio de horario. Elige otra hora.');
    return Math.min(...posibilidades);
  }

  jornada(fecha) {
    if (this.dia?.fecha === fecha) return this.dia;
    const inicio = this.instante(fecha, '00:00');
    const fin = this.instante(this.local(inicio + DIA + 6 * 3600000).fecha, '00:00');
    const eventos = pasos(ms => {
      const j = diaJuliano(ms);
      return horizonte(sol(j), j, this.sitio).alt;
    }, inicio, fin, -0.833);
    const hora = t => t === null ? null : this.local(Math.round(t / MINUTO) * MINUTO).hora;
    return this.dia = { fecha, inicio, fin, salida: hora(eventos.sale), ocaso: hora(eventos.pone), mediodia: hora(eventos.culmina) };
  }

  calcular(ms) {
    const jd = diaJuliano(ms), s = horizonte(sol(jd), jd, this.sitio), luna = lunaVista(jd, this.sitio);
    return { ...this.local(ms), ms, sol: { ...s, aparente: s.alt + refraccion(s.alt) }, luna };
  }
}

export class Calendario {
  constructor(motor, sitio) {
    this.motor = motor;
    this.sitio = sitio;
    this.efemerides = new Efemerides(sitio);
    this.ms = sitio.inicio;
    this.activo = false;
    this.velocidad = 0;
    this.enPanel = false;
    motor.alCada?.(dt => this.avanzar(dt));
  }

  async preparar() {
    if (this.cielo) return;
    if (!this.carga) this.carga = fetch(new URL('./estrellas.json', import.meta.url)).then(async r => {
      if (!r.ok) throw Error('No se pudo cargar el catálogo de estrellas.');
      const {estrellas} = await r.json();
      this.cielo = new Noche(this.motor, { ...this.sitio, estrellas, resplandor: {az: 0, k: 0} });
      this.cielo.calendario = true;
    }).finally(() => { this.carga = null; });
    await this.carga;
  }

  async aplicar(ms, velocidad = 0) {
    if (!Number.isFinite(ms)) throw Error('Elige una fecha válida.');
    if (![0, 1, 60, 300].includes(velocidad)) throw Error('Elige una velocidad del reloj.');
    await this.preparar();
    if (this.motor.sirioActivo?.()) throw Error('Cierra primero la vista de Sirio con N.');
    if (!this.activo) {
      this.panoramas = comunes.uCalle.value.w;
      comunes.uCalle.value.w = 0; // Los panoramas de calle se calcularon con el Sol original.
    }
    this.activo = true;
    this.ms = ms;
    this.velocidad = velocidad;
    this.cielo.enMarcha = false;
    this.cielo.poner(ms);
    this.renovar();
  }

  avanzar(dt) {
    // Los fotogramas de una captura tienen dt = 0. No recuperar el tiempo en pausa.
    if (!this.velocidad || !this.activo || this.enPanel || !(dt > 0)) return;
    const real = dt >= .1 ? Math.max(this.motor.dtReal || 0, dt) : dt;
    this.ms += 1000 * this.velocidad * Math.min(real, 1);
    if (this.ms - this.cielo.ms < Math.max(1000, this.velocidad * 250)) return;
    this.cielo.enMarcha = true;
    this.cielo.poner(this.ms);
    this.cambio?.();
  }

  detener() {
    if (!this.velocidad) return;
    this.velocidad = 0;
    this.cielo.enMarcha = false;
    this.cielo.poner(this.ms);
    this.renovar();
  }

  restaurar() {
    if (!this.activo) return;
    this.ms = this.sitio.inicio;
    this.velocidad = 0;
    this.cielo.enMarcha = false;
    this.cielo.quitar();
    comunes.uCalle.value.w = this.panoramas;
    this.activo = false;
    this.renovar();
  }

  renovar() {
    this.cambio?.();
    this.motor.post.nuevo = true;
    comunes.uHayReflejo.value = 0;
    this.motor.ojo.x = Infinity;
    if (!this.motor.activo()) this.motor.pintar();
  }
}
