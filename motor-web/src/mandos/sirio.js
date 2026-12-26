// «Mostrar Sirio, la estrella»: noche de invierno con el cielo exacto del sitio, el día y la hora que se elijan. Se enciende con zona.sirio:
//   {lat, lon, utc: -6, pos: [x, y], desde: '1981-12-01', hasta: '1982-03-20', dia: '1982-01-15', estrellas: 'estrellas.json', sinHoja: 'regex', sinGente: 'regex'}
// Teclas: N encender o apagar · R día siguiente (Mayús, el anterior) · T hora adelante (Mayús, atrás) · Y mirar a Sirio · Z dejar correr la noche.
import * as THREE from 'three';
import { Noche } from '../motor/noche.js';
import { diaJuliano, estrella, horizonte, pasos } from '../motor/astros.js';
import { MANDOS } from './hud.js';

const DIA = 86400000, MINUTO = 60000;
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const SEMANA = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const PUNTOS = ['norte', 'nordeste', 'este', 'sudeste', 'sur', 'sudoeste', 'oeste', 'noroeste'];
const num = (v, d = 1) => v.toFixed(d).replace('.', ',').replace('-', '−');

const CSS = `
.sirio{position:fixed;right:24px;top:96px;z-index:12;font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;color:#ebe6d6;user-select:none}
.sirio button{font:inherit;color:inherit;background:rgba(10,12,20,.72);border:1px solid rgba(235,230,214,.28);border-radius:4px;padding:6px 11px;cursor:pointer}
.sirio button:hover,.sirio button:focus-visible{background:rgba(48,58,92,.85);outline:none;border-color:#cfe0ff}
.sirio button.puesto{background:#cfe0ff;color:#10141f;border-color:#cfe0ff}
.sirio .abrir{display:block;margin-left:auto}
.sirio .caja{width:316px;margin-top:8px;background:rgba(8,10,18,.8);border:1px solid rgba(207,224,255,.2);border-radius:6px;padding:14px 16px}
.sirio [hidden]{display:none!important}
.sirio .fecha{font-size:17px}.sirio .hora{font-size:28px;font-weight:300;letter-spacing:.02em;font-variant-numeric:tabular-nums}
.sirio label{display:block;margin-top:8px;font-size:12px;opacity:.8}
.sirio input{width:100%;margin:3px 0 0;accent-color:#cfe0ff;cursor:pointer}
.sirio .dias{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin-top:8px}.sirio .dias button{padding:4px 0;font-size:12.5px}
.sirio dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:12px 0 0}.sirio dt{opacity:.7}.sirio dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
.sirio .fila{display:flex;gap:6px;margin-top:12px}.sirio .fila button{flex:1;padding:6px 4px}
.sirio .nota{margin:10px 0 0;font-size:12.5px;opacity:.85}
.sirio-nombre{position:fixed;z-index:9;pointer-events:none;color:#dfe9ff;font:14px Roboto,"Segoe UI",Arial,sans-serif;letter-spacing:.06em;text-shadow:0 0 6px #000;transition:opacity 1.2s;opacity:0}
@media (max-height:760px){.sirio{top:78px;font-size:13px}.sirio .caja{padding:10px 14px}.sirio .hora{font-size:23px}}`;

export async function ponerSirio(motor, mandos, zona) {
  const cfg = zona.sirio, leida = await fetch(cfg.estrellas || 'estrellas.json', { cache: 'no-cache' });
  if (!leida.ok) throw new Error(`Estrellas: ${leida.status}`);
  const lista = (await leida.json()).estrellas, S = lista.find(e => e.n === 'Sirio');
  if (!S) throw new Error('El catálogo no trae a Sirio');
  // las estampas de lejos sin hoja (arboles80.py pelado)
  let lejosPelado = null;
  if (cfg.lejosPelado) {
    lejosPelado = await new THREE.TextureLoader().loadAsync(cfg.lejosPelado);
    lejosPelado.flipY = false;
    lejosPelado.colorSpace = THREE.SRGBColorSpace;
    lejosPelado.anisotropy = 4;
  }
  const noche = new Noche(motor, { ...cfg, desvio: zona.desvio || 0, estrellas: lista,
    sinHoja: cfg.sinHoja ? new RegExp(cfg.sinHoja) : null, sinHojaDesde: Object.entries(cfg.sinHojaDesde || {}).map(([re, d]) => [new RegExp(re), Date.parse(d + 'T12:00:00Z')]), lejosPelado, sinGente: cfg.sinGente ? new RegExp(cfg.sinGente) : null });
  const utc = cfg.utc * 3600000, medianoche = iso => Date.parse(iso + 'T00:00:00Z') - utc;          // ms UTC de las 0 h locales
  const primero = medianoche(cfg.desde), dias = Math.round((medianoche(cfg.hasta) - primero) / DIA);
  let dia = Math.round((medianoche(cfg.dia || cfg.desde) - primero) / DIA), ms = 0, corre = false, tramo = null, reloj = 0;

  const local = t => new Date(t + utc), hora = t => t === null ? '—' : local(Math.round(t / MINUTO) * MINUTO).toISOString().slice(11, 16);
  const fecha = t => { const d = local(t); return `${SEMANA[d.getUTCDay()]} ${d.getUTCDate()} de ${MESES[d.getUTCMonth()]} de ${d.getUTCFullYear()}`; };
  const jdDe = t => diaJuliano(t);

  // la noche del día elegido: del final del crepúsculo civil de la tarde al principio del de la mañana, y los pasos de Sirio
  function preparar(k) {
    dia = Math.max(0, Math.min(dias, k));
    const mediodia = primero + dia * DIA + DIA / 2;
    const s = pasos(t => -noche.alturaSol(t), mediodia, mediodia + DIA, 6);
    const p = pasos(t => noche.altura(S, t), mediodia, mediodia + DIA, -0.5667);
    tramo = { desde: s.sale, hasta: s.pone, ...p };
  }

  // panel
  const e = (tipo, clase, texto, padre) => { const n = document.createElement(tipo); if (clase) n.className = clase; if (texto) n.textContent = texto; padre?.append(n); return n; };
  e('style', '', CSS, document.head);
  const raiz = e('div', 'sirio', '', document.body), abrir = e('button', 'abrir', '★ Mostrar Sirio, la estrella (N)', raiz), caja = e('div', 'caja', '', raiz);
  caja.hidden = true;
  const vFecha = e('div', 'fecha', '', caja), vHora = e('div', 'hora', '', caja);
  const rango = (texto, max) => { const l = e('label', '', texto, caja), i = e('input', '', '', l); i.type = 'range'; i.min = 0; i.max = max; i.step = 1; return i; };
  const rDia = rango('Día (R, el siguiente; Mayús + R, el anterior)', dias), rHora = rango('Hora (T, más tarde; Mayús + T, más temprano)', 100);
  const cDias = e('div', 'dias', '', caja), botones = [];
  for (const iso of cfg.dias || []) {
    const k = Math.round((medianoche(iso) - primero) / DIA), d = local(medianoche(iso)), b = e('button', '', `${d.getUTCDate()} ${MESES[d.getUTCMonth()].slice(0, 3)}`, cDias);
    b.onclick = () => ponerDia(k);
    botones.push([k, b]);
  }
  const dl = e('dl', '', '', caja), dato = n => { e('dt', '', n, dl); return e('dd', '', '', dl); };
  const vAz = dato('Dirección'), vAlt = dato('Altura'), vSale = dato('Sale'), vSur = dato('Pasa por el sur'), vPone = dato('Se pone'), vLuna = dato('Luna');
  const fila = e('div', 'fila', '', caja), bMirar = e('button', '', 'Mirar a Sirio (Y)', fila), bCorre = e('button', '', 'Correr la noche (Z)', fila);
  const nota = e('p', 'nota', '', caja), nombre = e('div', 'sirio-nombre', 'Sirio', document.body);

  function escribir() {
    const s = noche.sirio, L = noche.luna;
    vFecha.textContent = fecha(ms); vHora.textContent = hora(ms);
    rDia.value = dia; rHora.max = Math.round((tramo.hasta - tramo.desde) / MINUTO); rHora.value = Math.round((ms - tramo.desde) / MINUTO);
    vAz.textContent = `${num(s.az)}° ${PUNTOS[Math.round(s.az / 45) % 8]}`;
    vAlt.textContent = s.alt > 0 ? `${num(s.alt)}° sobre el horizonte` : 'bajo el horizonte';
    vSale.textContent = hora(tramo.sale); vPone.textContent = hora(tramo.pone);
    vSur.textContent = `${hora(tramo.culmina)}, a ${num(tramo.max)}°`;
    vLuna.textContent = `${Math.round(L.fase * 100)} %, ${L.vista > 0 ? `a ${num(L.vista, 0)}° de altura` : 'no se ve'}`;
    nota.textContent = s.alt > 0 ? '' : ms < tramo.culmina ? `Aún no ha salido: sale a las ${hora(tramo.sale)} por el este-sudeste.` : `Ya se ha puesto, a las ${hora(tramo.pone)}, por el oeste-sudoeste.`;
    nota.hidden = !nota.textContent;
    bCorre.classList.toggle('puesto', corre);
    for (const [k, b] of botones) b.classList.toggle('puesto', k === dia);
  }

  function poner(t) {
    ms = Math.max(tramo.desde, Math.min(tramo.hasta, t));
    noche.poner(ms);
    escribir();
    if (!motor.activo()) motor.pintar();
  }
  // al cambiar de día se conserva la hora, que es como se ve que Sirio va cada noche unos cuatro minutos adelantada
  function ponerDia(k) {
    const antes = ms - (primero + dia * DIA);
    preparar(k);
    poner(primero + dia * DIA + antes);
  }

  // enLaOrilla: lleva a la orilla sur del lago; si no, se mira desde donde se esté
  function mirar(enLaOrilla = false) {
    const s = noche.sirio, [cx, cy, cz] = motor.mundo.centro, [x, y] = cfg.pos;
    const piso = mandos.colision.sitio(x - cx, y - cy, 1e9) || mandos.colision.cercano(x - cx, y - cy, 1e9, 6);
    const [px, py, pz] = enLaOrilla === true && piso ? [piso[0], piso[1], piso[2] + 1.65] : mandos.paseo.ojos();
    // Sirio en el tercio de arriba y el parque abajo
    const fov = 62, alto = Math.max(4, s.alt - (s.alt > 30 ? 17 : 8)), a = (s.az - (zona.desvio || 0)) * Math.PI / 180, d = 1000;
    mandos.ir(px + cx, py + cy, pz + cz, px + cx + Math.sin(a) * d, py + cy + Math.cos(a) * d, pz + cz + Math.tan(alto * Math.PI / 180) * d, fov);
    senalar(5);
    if (!motor.activo()) motor.pintar();
  }
  let ensena = 0;
  function senalar(s) { ensena = s; }

  motor.sirioActivo = () => noche.puesta;
  function alternar() {
    if (noche.puesta) {
      corre = false;
      noche.quitar();
      caja.hidden = true;
      nombre.style.opacity = 0;
      abrir.textContent = '★ Mostrar Sirio, la estrella (N)';
      abrir.classList.remove('puesto');
      if (!motor.activo()) motor.pintar();
      return;
    }
    mandos.calendario?.restaurar();
    preparar(dia);
    poner(tramo.culmina);                       // de entrada, justo al sur y en lo más alto
    caja.hidden = false;
    abrir.textContent = '★ Volver al día (N)';
    abrir.classList.add('puesto');
    mirar(true);
  }

  abrir.onclick = alternar;
  rDia.oninput = () => ponerDia(+rDia.value);
  rHora.oninput = () => poner(tramo.desde + rHora.value * MINUTO);
  bMirar.onclick = () => mirar();
  const correr = () => { corre = !corre; if (corre && ms >= tramo.hasta - MINUTO) poner(tramo.desde); escribir(); };
  bCorre.onclick = correr;
  // el teclado sigue siendo del juego después de pulsar en el panel
  raiz.addEventListener('pointerup', () => setTimeout(() => document.activeElement?.blur?.()));
  for (const t of ['click', 'mousedown', 'wheel']) raiz.addEventListener(t, q => q.stopPropagation());

  addEventListener('keydown', q => {
    if (mandos.atlas?.abierto || q.ctrlKey || q.metaKey || q.altKey) return;
    const signo = q.shiftKey ? -1 : 1;
    if (q.code === 'KeyN' && !q.repeat) alternar();
    else if (!noche.puesta) return;
    else if (q.code === 'KeyR') ponerDia(dia + signo);
    else if (q.code === 'KeyT') poner(ms + signo * 10 * MINUTO);
    else if (q.code === 'KeyY' && !q.repeat) mirar();
    else if (q.code === 'KeyZ' && !q.repeat) correr();
    else return;
    q.preventDefault();
  });
  MANDOS.push(['N', 'mostrar Sirio (noche de invierno) o volver al día'], ['R · T · Y · Z', 'con Sirio: día · hora · mirarla · correr la noche']);
  const tabla = mandos.hud.ayuda.querySelector('table');
  for (const [t, q] of MANDOS.slice(-2)) { const f = tabla.insertRow(); f.insertCell().textContent = t; f.insertCell().textContent = q; }

  motor.alCada(dt => {
    raiz.hidden = !!mandos.atlas?.abierto || mandos.hud.raiz.hidden;
    if (!noche.puesta) return;
    if (corre) {
      // una noche entera en un par de minutos; el cielo se recalcula cinco veces por segundo
      if ((reloj += dt) > 0.2) {
        const t = ms + reloj * 6 * MINUTO;
        reloj = 0;
        if (t >= tramo.hasta) corre = false;
        poner(t);
      }
    }
    ensena -= dt;
    const c = motor.camara, p = noche.sirio.dir.clone().multiplyScalar(100).add(c.position).project(c);
    const dentro = p.z < 1 && Math.abs(p.x) < 1 && Math.abs(p.y) < 1 && noche.sirio.alt > 0;
    nombre.style.opacity = dentro && ensena > 0 ? 0.9 : 0;
    if (dentro) { nombre.style.left = `${(p.x + 1) / 2 * innerWidth + 16}px`; nombre.style.top = `${(1 - p.y) / 2 * innerHeight + 10}px`; }
  });

  return { noche, alternar, mirar, ponerDia, poner, fecha: () => fecha(ms), estado: () => ({ ms, hora: hora(ms), dia, tramo, sirio: noche.sirio, luna: noche.luna }),
    azimutAltura: t => horizonte(estrella(S, jdDe(t)), jdDe(t), cfg) };
}
