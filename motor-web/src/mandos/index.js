// Los mandos del juego. Desde index.html, después de cargar el motor:
//
//   import {crearMandos} from '/src/mandos/index.js';
//   await motor.cargar(...);
//   const mandos = await crearMandos(motor, {lienzo, zona});        // zona = zona.json ya leído (opcional)
//   window.juego = {motor, mandos, ver: n => mandos.ver(n), ir: (...a) => mandos.ir(...a)};
//   motor.empezar();                                                // o, con ?quieto=1: mandos.ver(vista); motor.pintar()
//
// zona.vistas (o zona.camaras): [{nombre, titulo, pos: [x, y] o [x, y, z], altura, mira: [x, y, z], fov (vertical)}], en coordenadas del juego.
// Con z en pos, las dos cotas son absolutas; sin ella, «altura» y la z de «mira» son sobre el suelo. Teclas 1 a 9 = vistas en ese orden.
import { cargarColision, dentro } from './colision.js';
import { Paseo, OJOS } from './paseo.js';
import { Hud } from './hud.js';
import { Video } from './video.js';
import { Sonido } from './sonido.js';
import { Atlas, leerLugares } from './mapa.js';
import { Aerea, leerAerea } from './aerea.js';
import { crearPanel } from './calendario.js';

const SENSIBILIDAD = 0.0022, FOV = 52;
const TECLAS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight', 'Space', 'KeyC']);
const CALIDADES = { KeyJ: 'ahorro', KeyK: 'normal', KeyL: 'fluido', Semicolon: 'tope', KeyU: 'fsr' };

export async function crearMandos(motor, { lienzo = motor.lienzo || motor.renderer?.domElement || document.querySelector('canvas'),
  zona = {}, base = motor.base || 'datos/', baseMandos = 'mandos/', nombre = 'central-park-1981', sinHud = false } = {}) {
  const mundo = motor.mundo, [cx, cy, cz] = mundo.centro;
  const DESVIO = zona.desvio ?? 0.67;           // lo que se aparta la cuadrícula UTM del norte verdadero, en grados (0,67 en Nueva York)
  const col = await cargarColision(base, mundo);
  const paseo = new Paseo(col);
  const claveFisica = 'motor-web.fisica';
  try { paseo.cambiarFisica(localStorage.getItem(claveFisica) !== '0'); } catch { /* sin almacenamiento */ }
  const hud = new Hud();
  if (sinHud) hud.raiz.hidden = true;
  const video = new Video(lienzo, nombre, t => hud.decir(t, 6));

  // plano, nombres y sonido: si faltan, se juega igual, pero se avisa
  let datos = null, plano = null, blando = null;
  try {
    const leer = async f => {
      const r = await fetch(f);
      if (!r.ok) throw new Error(`${f}: ${r.status}`);
      return r;
    };
    datos = await (await leer(baseMandos + 'mandos.json')).json();
    const img = new Image();
    img.src = datos.plano.f;
    await img.decode();
    plano = { ...datos.plano, img, rotulos: datos.rotulos };
    blando = new Uint8Array(await (await leer(datos.blando.f)).arrayBuffer());
  } catch (e) {
    console.error('Faltan datos de los mandos (src/mandos/datos_zona.py):', e.message);
  }
  const sonido = datos ? new Sonido(baseMandos + 'sonido/', datos) : null;

  const pulsadas = new Set();
  let botonFisica = null;
  function indicarFisica() {
    if (!botonFisica) return;
    botonFisica.textContent = paseo.fisica ? 'Físicas activadas (G)' : 'Paseo sencillo (G)';
    botonFisica.setAttribute('aria-pressed', String(paseo.fisica));
    botonFisica.title = paseo.fisica ? 'Pasar al paseo sencillo, con suelo y paredes' : 'Activar inercia, balanceo y salto';
  }
  function alternarFisica() {
    paseo.cambiarFisica(!paseo.fisica);
    try { localStorage.setItem(claveFisica, paseo.fisica ? '1' : '0'); } catch { /* solo esta sesión */ }
    indicarFisica();
    hud.decir(paseo.fisica ? 'Físicas activadas. Espacio para saltar a pie' : 'Paseo sencillo. Se mantienen el suelo, las paredes y las escaleras', 4);
  }
  let pausado = false, mapa = false, soltado = false, medidas = false, tMedidas = 0, tLugar = 0, lugar = '';

  const absoluta = () => { const [x, y, z] = paseo.ojos(); return [x + cx, y + cy, z + cz]; };

  function nombreLugar(x, y, z) {
    if (!datos) return '';
    const l = datos.lugares, pies = z - OJOS;
    const vale = q => dentro(pares(q.p), x, y) && (!q.z || (pies >= q.z[0] && pies < q.z[1]));
    const propio = l.zonas.find(q => q.z && vale(q));
    if (propio) return propio.n;
    let menor = 9, n = '';
    for (const t of l.tramos) {
      const p = t.p;
      for (let i = 0; i + 3 < p.length; i += 2) {
        const dx = p[i + 2] - p[i], dy = p[i + 3] - p[i + 1], k = Math.max(0, Math.min(1, ((x - p[i]) * dx + (y - p[i + 1]) * dy) / (dx * dx + dy * dy || 1)));
        const d = Math.hypot(x - p[i] - k * dx, y - p[i + 1] - k * dy);
        if (d < menor) { menor = d; n = t.n; }
      }
    }
    return n || l.zonas.find(vale)?.n || '';
  }

  // viaje en tren: los ojos van en el asiento y el rumbo gira con el coche
  let viaje = null, botonTren = null;
  function subirBajar() {
    const m = motor.moviles;
    if (viaje) {
      const v = viaje.v, p = v.pos, d = v.derecha, lado = v.hw + 0.9;
      viaje = null;
      paseo.fija = null;
      paseo.volando = false;
      const [x, y] = [p.x + d.x * lado, -(p.z + d.z * lado)];
      paseo.poner(x, y, p.y + OJOS + 0.3);
      colocar();
      if (botonTren) botonTren.textContent = 'Subir al tren (E)';
      hud.decir('Has bajado del tren', 3);
      return true;
    }
    const q = m?.cocheCerca?.(motor.camara.position, 1e9);         // de lejos también: te lleva hasta él
    if (!q) return false;
    const asientos = q.v.def.asientos;
    viaje = { v: q.v, a: asientos[Math.floor(asientos.length / 2)], giro: Math.atan2(q.v.f.x, -q.v.f.z) };
    paseo.rumbo = viaje.giro;
    paseo.cabeceo = 0;
    m.salir?.(q.v.tren);
    if (botonTren) botonTren.textContent = 'Bajar del tren (E)';
    hud.decir('Vas en el tren. E para bajar', 5);
    return true;
  }
  function viajar() {
    const { v, a } = viaje, g = Math.atan2(v.f.x, -v.f.z), e = v.matriz.elements, o = [a[0], a[2] + 0.78, -a[1]];
    paseo.rumbo += Math.atan2(Math.sin(g - viaje.giro), Math.cos(g - viaje.giro));
    viaje.giro = g;
    const w = i => e[i] * o[0] + e[i + 4] * o[1] + e[i + 8] * o[2] + e[i + 12];
    paseo.fija = [w(0), -w(2), w(1)];
  }

  const rumboGrados = () => paseo.rumbo * 180 / Math.PI + DESVIO;

  // coloca la cámara y la interfaz según el paseo; vale también con el juego en pausa
  function colocar() {
    const [x, y, z] = paseo.ojos(), c = motor.camara;
    c.position.set(x, z, -y);
    c.rotation.order = 'YXZ';
    c.rotation.set(paseo.cabeceo, -paseo.rumbo, 0);
    c.updateMatrixWorld();
    hud.brujula(rumboGrados());
  }

  function fov(v) {
    motor.camara.fov = v;
    motor.camara.updateProjectionMatrix();
  }

  // ojos en (x, y, z) mirando a (mx, my, mz), todo absoluto; exacto, sin bajar al suelo
  function ir(x, y, z, mx, my, mz, angulo) {
    viaje = null;
    if (botonTren) botonTren.textContent = 'Subir al tren (E)';
    const dx = mx - x, dy = my - y, dz = mz - z;
    const piso = col.bajo(x - cx, y - cy, z - cz);
    paseo.volando = piso === null || z - cz - piso > 4;       // las vistas aéreas dejan volando
    paseo.poner(x - cx, y - cy, z - cz);
    paseo.fija = [x - cx, y - cy, z - cz];
    paseo.rumbo = Math.atan2(dx, dy);
    paseo.cabeceo = Math.atan2(dz, Math.hypot(dx, dy));
    if (angulo) fov(angulo);
    colocar();
    tLugar = 0;
  }

  const vistas = zona.vistas || zona.camaras || [];
  function ver(cual) {
    const v = typeof cual === 'number' ? vistas[cual] : vistas.find(q => q.nombre === cual);
    if (!v) return false;
    const suelo = (x, y) => (col.bajo(x - cx, y - cy, 1e9) ?? 0) + cz;
    const [x, y] = v.pos, abs = v.pos.length > 2;
    const z = abs ? v.pos[2] : suelo(x, y) + (v.altura ?? OJOS);
    const [mx, my, mz] = v.mira;
    paseo.volando = false;
    ir(x, y, z, mx, my, abs ? mz : suelo(mx, my) + mz, v.fov || FOV);
    hud.decir(v.titulo || v.nombre, 4);
    return true;
  }

  function inicio() {
    fov(FOV);
    if (vistas.length && ver(0)) return;
    // sin vistas: en la plaza, junto a la fuente, mirando a la arcada
    const s = col.cercano(52 - cx, -45 - cy, 1e9) || col.cercano(0, 0, 1e9);
    if (!s) throw new Error('No hay ningún sitio donde ponerse de pie: revisar colision.bin y el límite');
    paseo.poner(s[0], s[1], s[2] + OJOS);
    paseo.rumbo = Math.atan2(34 - 52, -81 + 45);
    colocar();
  }

  // Con mandos/lugares.json hay plano a pantalla completa (mapa.js); sin él, el plano pequeño de siempre.
  const lugares = await leerLugares(baseMandos);
  const atlas = lugares && new Atlas({
    datos: lugares, base: baseMandos, plano, rotulos: datos?.rotulos,
    estado: () => { const [x, y, z] = absoluta(); return { x, y, rumbo: paseo.rumbo, lugar: nombreLugar(x, y, z) }; },
    disponible: l => disponible((l.llegada || l).pos),
    ir: l => irA(l.llegada || { pos: l.pos, mira: l.pos.slice(0, 2) }).catch(e => { console.error(e); hud.decir('No se ha podido ir: ' + e.message, 8); }),
    cerrar: () => { abrirMapa(false); if (!pausado) capturarAvisando(); },
  });

  const fotos = await leerAerea();
  const aerea = fotos && new Aerea({
    datos: fotos, rotulos: datos?.rotulos,
    estado: () => { const [x, y, z] = absoluta(); return { x, y, rumbo: paseo.rumbo, lugar: nombreLugar(x, y, z) }; },
    cerrar: () => { abrirAerea(false); if (!pausado) capturarAvisando(); },
  });
  const tapado = () => !!(atlas?.abierto || aerea?.abierto);
  const calendario = motor.crearCalendario?.(nombre, zona);
  const cielo = calendario && !sinHud ? crearPanel(calendario, () => {
    pulsadas.clear();
    paseo.pideSalto = false;
    hud.ayuda.hidden = true;
    if (document.pointerLockElement) { soltado = true; document.exitPointerLock(); }
  }) : null;
  function abrirCielo() {
    if (tapado() || mapa) return;
    if (motor.sirioActivo?.()) { hud.decir('Pulsa N para salir de Sirio antes de cambiar el cielo.', 5); return; }
    cielo?.abrir();
  }

  // ¿se puede llegar hoy a pos? Con zonas lo dice el motor; sin ellas, tiene que haber suelo pisable al lado
  function disponible([x, y]) {
    if (motor.hayZona) return motor.hayZona([x, y]);
    if (motor.prepararZona) return true;
    return (!mundo.limite || dentro(mundo.limite, x, y)) && !!col.cercano(x - cx, y - cy, 1e9, 3);
  }

  const avisarRaton = () => setTimeout(() => {
    if (!document.pointerLockElement && !mapa) hud.decir('Haz clic en el juego para volver a mirar con el ratón', 6);
  }, 400);
  function capturarAvisando() { capturar(); avisarRaton(); }

  // Trasladarse: pos [x, y] o [x, y, z de los pies] y mira [x, y, z], en coordenadas del juego. false si allí no hay suelo.
  let viajando = false;
  async function irA({ pos, mira }) {
    if (viajando) return false;
    viajando = true;
    try {
      if (mapa) abrirMapa(false);
      pausar(false);
      capturar();                                   // ahora, que aún cuenta como gesto del usuario
      if (atlas) await atlas.negro(true, motor.prepararZona ? 'Cargando esa zona…' : '');
      if (motor.prepararZona) await motor.prepararZona(pos);
      const x = pos[0] - cx, y = pos[1] - cy;
      // el piso: el de pos si lo trae; si no, el más alto que no quede por encima de lo que se mira (bajo un tablero)
      const zMax = (pos[2] ?? mira[2] ?? 1e9) - cz + 0.5;
      const s = col.sitio(x, y, zMax) || col.sitio(x, y, 1e9) || col.cercano(x, y, 1e9, 6);
      if (!s) { hud.decir('Esa parte aún no está en el navegador', 6); return false; }
      paseo.volando = false;
      ir(s[0] + cx, s[1] + cy, s[2] + cz + OJOS, mira[0], mira[1], mira[2] ?? s[2] + cz + OJOS, FOV);
      hud.nombrar(nombreLugar(...absoluta()));
      return true;
    } finally {
      if (pausado) motor.pintar();
      if (atlas) await atlas.negro(false);
      viajando = false;
      avisarRaton();
    }
  }

  function abrirMapa(si) {
    mapa = si;
    if (atlas) {
      if (si === atlas.abierto) return;
      pulsadas.clear();
      paseo.pideSalto = false;
      hud.raiz.hidden = si || sinHud;
      if (botonera) botonera.hidden = si;
      video.pausar(si || pausado);
      sonido?.pausar(si || pausado);
      if (si) {
        if (document.pointerLockElement) { soltado = true; document.exitPointerLock(); }
        hud.ayuda.hidden = true;
        hud.pausa.hidden = true;
        motor.pausar();                             // con el plano abierto el mundo no se pinta
        atlas.abrir();
      } else {
        atlas.cerrar();
        hud.pausa.hidden = !pausado;
        if (!pausado) motor.empezar();
      }
      return;
    }
    hud.mapa.hidden = !si;
    if (si) {
      const [x, y, z] = absoluta();
      hud.verMapa(plano, x, y, paseo.rumbo, nombreLugar(x, y, z));
    }
  }

  function abrirAerea(si) {
    if (!aerea || si === aerea.abierto) return;
    if (si && mapa) abrirMapa(false);
    pulsadas.clear();
    paseo.pideSalto = false;
    hud.raiz.hidden = si || sinHud;
    if (botonera) botonera.hidden = si;
    video.pausar(si || pausado);
    sonido?.pausar(si || pausado);
    if (si) {
      if (document.pointerLockElement) { soltado = true; document.exitPointerLock(); }
      hud.ayuda.hidden = true;
      hud.pausa.hidden = true;
      motor.pausar();                               // con la foto abierta el mundo no se pinta
      aerea.abrir();
    } else {
      aerea.cerrar();
      hud.pausa.hidden = !pausado;
      if (!pausado) motor.empezar();
    }
  }

  function pausar(si) {
    if (pausado === si) return;
    pausado = si;
    hud.pausa.hidden = !si || mapa || !!aerea?.abierto || !hud.ayuda.hidden;
    pulsadas.clear();
    paseo.pideSalto = false;
    video.pausar(si || tapado());
    sonido?.pausar(si || tapado());
    if (si || tapado()) motor.pausar(); else motor.empezar();
  }

  const capturar = () => {
    soltado = false;
    // sin ajustes del sistema, para que el giro no dé saltos; donde no se pueda, el normal
    lienzo.requestPointerLock({ unadjustedMovement: true })?.catch(() => lienzo.requestPointerLock()?.catch(() => {}));
  };

  addEventListener('keydown', e => {
    const k = e.code;
    if (atlas?.abierto) return atlas.tecla(e);
    if (aerea?.abierto) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (TECLAS.has(k)) { pulsadas.add(k); e.preventDefault(); }
    if (e.repeat) return;
    if (k === 'Space' && !pausado && !mapa && !viaje && paseo.fisica && !paseo.volando && paseo.enSuelo) {
      // No perder una pulsación completa entre dos fotogramas lentos.
      paseo.pideSalto = true;
    }
    if (k === 'Tab') {
      if (document.pointerLockElement) { soltado = true; document.exitPointerLock(); hud.decir('Ratón suelto. Haz clic en el juego o pulsa Tab para volver a mirar', 5); }
      else capturar();
    } else if (k === 'KeyQ' && cielo) abrirCielo();
    else if (k === 'KeyG' && !mapa) alternarFisica();
    else if (k === 'KeyF' && !viaje) {
      paseo.alternar();
      hud.decir(paseo.volando ? 'Volando. Espacio sube, C baja, rueda cambia la velocidad' : 'A pie', 3);
    } else if (k === 'KeyE' && subirBajar()) { /* al tren o a tierra */ }
    else if (k === 'KeyM') abrirMapa(!mapa);
    else if (k === 'KeyV' && aerea) abrirAerea(true);
    else if (k === 'KeyH') { hud.ayuda.hidden = !hud.ayuda.hidden; hud.pausa.hidden = !pausado || !hud.ayuda.hidden; }
    else if (k === 'F9') video.alternar();
    else if (k === 'F3') { medidas = !medidas; hud.medidas.hidden = !medidas; if (medidas) hud.verMedidas(motor.medidas()); }
    else if (k === 'KeyP' || k === 'Escape') {
      if (k === 'Escape' && mapa) abrirMapa(false);
      else if (k === 'Escape') pausar(true);                  // Esc no puede volver a capturar el ratón
      else { pausar(!pausado); if (pausado) { soltado = true; document.exitPointerLock(); } else capturar(); }
    } else if (k === 'KeyX' && sonido) hud.decir(sonido.silenciar() ? 'Sonido callado' : 'Sonido puesto', 2);
    else if (CALIDADES[k]) { motor.calidad(CALIDADES[k]); hud.decir(k === 'KeyU' ? 'FSR 1 · Calidad ultra' : k === 'Semicolon' ? 'Calidad máxima nativa' : 'Calidad: ' + CALIDADES[k], 2); if (pausado) motor.pintar(); }
    else if (/^Digit[1-9]$/.test(k)) { if (ver(+k[5] - 1) && pausado) motor.pintar(); }
    else return;
    e.preventDefault();
  });
  addEventListener('keyup', e => pulsadas.delete(e.code));

  lienzo.addEventListener('click', () => {
    sonido?.arrancar();
    if (mapa) abrirMapa(false);
    hud.ayuda.hidden = true;
    pausar(false);
    capturar();
  });
  addEventListener('keydown', () => sonido?.arrancar(), { once: true });
  addEventListener('mousemove', e => {
    if (document.pointerLockElement !== lienzo || pausado) return;
    if (Math.abs(e.movementX) > 600 || Math.abs(e.movementY) > 600) return;          // saltos falsos de Chrome
    paseo.rumbo = (paseo.rumbo + e.movementX * SENSIBILIDAD) % (2 * Math.PI);
    paseo.cabeceo = Math.max(-1.53, Math.min(1.53, paseo.cabeceo - e.movementY * SENSIBILIDAD));
  });
  addEventListener('wheel', e => {
    if (!paseo.volando || tapado() || cielo?.panel.open) return;
    paseo.vueloVel = Math.max(1, Math.min(80, paseo.vueloVel * (e.deltaY < 0 ? 1.25 : 0.8)));
    hud.decir(`Velocidad de vuelo: ${Math.round(paseo.vueloVel * 3.6)} km/h`, 2);
  }, { passive: true });
  // Esc suelta el ratón sin avisar a la página: eso es pausa. Tab, no.
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && !soltado) pausar(true); });
  addEventListener('blur', () => pausar(true));
  document.addEventListener('visibilitychange', () => { if (document.hidden) pausar(true); });

  const de = (a, b) => (pulsadas.has(a) || pulsadas.has(b) ? 1 : 0);
  motor.alCada(function actualizarPaseo(dt) {
    if (viaje) viajar();
    // El motor recorta el tiempo del tráfico a 100 ms. El paseo integra hasta 250 ms
    // en pasos de 1/120 s y conserva dt = 0 para las capturas en pausa.
    else if (dt > 0) paseo.avanzar(dt >= 0.1 ? Math.max(dt, motor.dtReal || 0) : dt, {
      adelante: de('KeyW', 'ArrowUp') - de('KeyS', 'ArrowDown'), lado: de('KeyD', 'ArrowRight') - de('KeyA', 'ArrowLeft'),
      subir: de('Space') - de('KeyC'), correr: de('ShiftLeft', 'ShiftRight'), saltar: pulsadas.has('Space'),
    });
    colocar();
    const [x, y, z] = absoluta();
    if (sonido && blando) {
      const b = datos.blando, i = Math.floor(x - b.origen[0]), j = Math.floor(y - b.origen[1]);
      sonido.actualizar(dt, x, y, z, paseo.rumbo, paseo, i >= 0 && j >= 0 && i < b.n && j < b.n && !!blando[j * b.n + i]);
    }
    if ((tLugar -= dt) <= 0) {
      tLugar = 0.25;
      lugar = nombreLugar(x, y, z);
      hud.nombrar(lugar);
      if (mapa) hud.verMapa(plano, x, y, paseo.rumbo, lugar);
    }
    if (medidas && (tMedidas -= dt) <= 0) { tMedidas = 0.5; hud.verMedidas(motor.medidas()); }
    hud.grabando(video.segundos);
  });

  // botones para quien no conozca las teclas
  let botonera = null;
  if (!sinHud) {
    botonera = document.createElement('div');
    botonera.className = 'botonera';
    const pon = (texto, f) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = texto;
      b.onclick = () => { b.blur(); f(); };
      botonera.append(b);
      return b;
    };
    botonFisica = pon('', alternarFisica);
    botonFisica.setAttribute('aria-label', 'Físicas del paseo');
    indicarFisica();
    if (cielo) pon('Cielo y calendario (Q)', abrirCielo);
    if (aerea) pon('Foto aérea (V)', () => abrirAerea(true));
    if (motor.moviles?.trenes?.length) botonTren = pon('Subir al tren (E)', () => { pausar(false); subirBajar(); capturarAvisando(); });
    const estilo = document.createElement('style');
    estilo.textContent = `.botonera{position:fixed;right:24px;top:140px;z-index:12;display:flex;gap:4px}.botonera[hidden]{display:none}
.botonera button{font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;color:#ebe6d6;background:rgba(10,12,20,.72);border:1px solid rgba(235,230,214,.28);border-radius:4px;padding:6px 11px;cursor:pointer}
.botonera button[aria-pressed=true]{border-color:#ffc01a}
.botonera button:focus-visible,.botonera button:hover{background:#121921;outline:1px solid #fff}
@media (max-height:760px){.botonera{top:114px}.botonera button{font-size:13px}}
@media (max-width:1000px){.botonera{top:74px;right:10px;flex-direction:column}.hud:has(.panel:not([hidden]))~.botonera{display:none}}`;
    document.head.append(estilo);
    document.body.append(botonera);
    motor.alCada(() => { botonera.hidden = hud.raiz.hidden; });
  }

  inicio();
  hud.nombrar(nombreLugar(...absoluta()));
  hud.decir('Haz clic para mirar  ·  W A S D andar  ·  Mayús acelerar  ·  F volar  ·  M plano  ·  H todos los mandos', 14);

  return { ir, irA, atlas, aerea, abrirAerea, calendario, abrirCielo, ver, vistas, pausar, abrirMapa, paseo, colision: col, hud, video, sonido, pulsadas, lugar: () => nombreLugar(...absoluta()) };
}

const cachePares = new WeakMap();
function pares(p) {
  let r = cachePares.get(p);
  if (!r) cachePares.set(p, r = Array.from({ length: p.length / 2 }, (_, i) => [p[2 * i], p[2 * i + 1]]));
  return r;
}
