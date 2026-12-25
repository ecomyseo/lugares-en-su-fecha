// Iconos flotantes sobre los lugares emblemáticos. Opcional: solo lo usa el juego que llame a crearMarcas y tenga mandos/marcas.json.
//
//   const marcas = await crearMarcas(motor, mandos, {zona});          // null si no hay marcas.json
//
// marcas.json: {marcas: [{id, n, icono, nivel (1 principal, 2 discreto), grupo (opcional), x, y, z (cota del ancla)}]}, por orden de importancia y en
// metros del juego. La capa va dentro de hud.raiz: se esconde con el plano abierto y con el HUD oculto. Tecla I: ponerlos o quitarlos.
const RADIO = 6371000, REFRACCION = 0.13;

// cuánto baja por la curvatura de la Tierra (con la refracción corriente) algo que está a d metros
export const caida = d => d * d * (1 - REFRACCION) / (2 * RADIO);

export const distancia = d => d < 1000 ? `${Math.round(d / 10) * 10 || Math.round(d)} m` : `${(d / 1000).toFixed(1).replace('.', ',')} km`;

// p en el mundo de three; vista = matrixWorldInverse y proy = projectionMatrix (elements). null si está detrás o fuera de la pantalla.
export function proyectar(p, vista, proy, ancho, alto) {
  const por = (m, [x, y, z]) => [0, 1, 2, 3].map(i => m[i] * x + m[i + 4] * y + m[i + 8] * z + m[i + 12]);
  const v = por(vista, p);
  if (v[2] > -0.5) return null;
  const c = por(proy, v), x = c[0] / c[3], y = c[1] / c[3];
  if (Math.abs(x) > 1 || Math.abs(y) > 1) return null;
  return [(x + 1) / 2 * ancho, (1 - y) / 2 * alto];
}

// punto del mundo de three donde se ancla una marca, visto desde la cámara (en three: x este, y arriba, -z norte)
export function ancla(m, centro, camara) {
  const x = m.x - centro[0], z = centro[1] - m.y, d = Math.hypot(x - camara.x, z - camara.z);
  return { p: [x, m.z - centro[2] - caida(d), z], d };
}

// Sube cada etiqueta hasta que no pise a las ya puestas (van por orden de importancia). cajas: [{x, y, an, al}] con (x, y) el ancla.
// Devuelve por cada una cuánto se sube en píxeles, o null si no cabe (las de «fija» se quedan abajo antes que desaparecer).
export function repartir(cajas, ocupado = []) {
  const puestas = [...ocupado];
  return cajas.map(({ x, y, an, al, fija }) => {
    for (let sube = 14, n = 0; n < 12; n++) {
      const r = [x - an / 2, y - sube - al, x + an / 2, y - sube];
      const choca = puestas.find(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]);
      if (!choca) { puestas.push(r); return sube; }
      sube = y - choca[1] + 3;
      if (y - sube - al < 0) break;
    }
    return fija ? 14 : null;
  });
}

// Las de un grupo solo dicen su nombre al mirarlas; las demás que caen juntas se quedan en un solo icono «grupo (n)».
// puntos: [{grupo, x, mirada}]. Devuelve por cada uno: null (se pinta como siempre), '' (se esconde, ya la cuenta otra),
// o el texto que lleva la que representa al montón (también si es una sola: siempre se sabe que las hay).
export function agrupar(puntos, junto = 200) {
  const r = puntos.map(() => null), montones = [];
  puntos.map((p, i) => [p, i]).filter(([p]) => p.grupo && !p.mirada).sort((a, b) => a[0].x - b[0].x).forEach(([p, i]) => {
    const m = montones.find(q => q.grupo === p.grupo && p.x - q.x < junto);
    if (m) { m.ids.push(i); r[i] = ''; } else montones.push({ grupo: p.grupo, x: p.x, ids: [i] });
  });
  for (const m of montones) r[m.ids[0]] = `${m.grupo} (${m.ids.length})`;
  return r;
}

const DIBUJOS = {
  libertad: 'M11 2l1 3 2-2v4l-2 2 2 3v6h2v4H6v-4h2v-6l2-3-1-2 1-1zM12 1h2v3h-2z',
  torres: 'M6 4h5v18H6zM13 4h5v18h-5zM8 1h1v3H8z',
  puente: 'M5 4h2v10h10V4h2v10h3v3h-3v5h-2v-5H7v5H5v-5H2v-3h3zM7 6q5 9 10 0v2q-5 9-10 0z',
  rascacielos: 'M11 1h2v4h1v4h2v5h2v8H6v-8h2V9h2V5h1z',
  canon: 'M3 9l15-4 2 5-12 5zM9 14a4 4 0 100 8 4 4 0 000-8z',
  obelisco: 'M12 1l3 4 1 14h2v3H6v-3h2L9 5z',
  mastil: 'M11 2h2v20h-2zM6 7h12v2H6zM13 2h7l-2 2 2 2h-7z',
  fuerte: 'M3 8h3V5h3v3h2V5h2v3h2V5h3v3h3v14h-7v-5a2 2 0 00-4 0v5H3z',
  castillo: 'M4 9h16v13H4zM4 5h3v4H4zM10 5h4v4h-4zM17 5h3v4h-3z',
  paracaidas: 'M11 6h2l2 16H9zM4 8q8-10 16 0l-2 1q-6-4-12 0z',
  isla: 'M5 10h2V6h3v4h4V6h3v4h2v8H5zM2 20h20v2H2z',
  barco: 'M2 14h20l-3 7H5zM6 9h12v5H6zM11 4h3v5h-3z',
};

const CSS = `
.hud .marcas{position:absolute;inset:0;overflow:hidden}
.hud .marca{position:absolute;left:0;top:0;display:flex;flex-direction:column;align-items:center;white-space:nowrap;line-height:1.2;will-change:transform}
.hud .marca svg{width:28px;height:28px;padding:4px;border-radius:50%;background:rgba(12,12,10,.88);border:1.5px solid #ffc01a;fill:#f6f1e1}
.hud .marca span{display:flex;gap:7px;align-items:baseline;margin-top:3px;padding:2px 8px;border-radius:9px;background:rgba(12,12,10,.72)}
.hud .marca b{font-size:14px;font-weight:500}
.hud .marca small{font-size:12px;color:#ffd97a}
.hud .marca i{position:absolute;top:100%;left:50%;width:1.5px;margin-left:-.75px;background:rgba(255,192,26,.75)}
.hud .marca.menor svg{width:18px;height:18px;padding:3px;border-width:1px;border-color:rgba(255,255,255,.65)}
.hud .marca.menor b{font-size:12px;font-weight:400}
.hud .marca.menor small{font-size:11px}
.hud .marca.menor i{background:rgba(255,255,255,.45);width:1px}
`;

export async function crearMarcas(motor, mandos, { zona = {}, baseMandos = 'mandos/' } = {}) {
  const r = await fetch(baseMandos + 'marcas.json', { cache: 'no-cache' });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error('marcas.json: ' + r.status);
  const { marcas } = await r.json();
  const centro = motor.mundo.centro, hud = mandos.hud;

  const estilo = document.createElement('style');
  estilo.textContent = CSS;
  document.head.appendChild(estilo);
  const capa = document.createElement('div');
  capa.className = 'marcas';
  hud.raiz.prepend(capa);                                 // la primera: brújula, avisos y paneles quedan encima
  hud.ayuda.querySelector('table').insertAdjacentHTML('beforeend', '<tr><td>I</td><td>iconos de los lugares</td></tr>');

  const nodos = marcas.map(m => {
    const n = document.createElement('div');
    n.className = 'marca' + (m.nivel > 1 ? ' menor' : '');
    n.hidden = true;
    n.innerHTML = `<svg viewBox="0 0 24 24"><path d="${DIBUJOS[m.icono] || DIBUJOS.isla}"/></svg><span><b></b><small></small></span><i></i>`;
    n.querySelector('b').textContent = m.n;
    capa.appendChild(n);
    return { n, nombre: n.querySelector('b'), texto: n.querySelector('span'), lejos: n.querySelector('small'), pie: n.querySelector('i'), medida: {} };
  });

  function actualizar() {
    if (capa.hidden || hud.raiz.hidden) return;
    const c = motor.camara, vista = c.matrixWorldInverse.elements, proy = c.projectionMatrix.elements;
    const ancho = innerWidth, alto = innerHeight, ven = [];
    marcas.forEach((m, i) => {
      const o = nodos[i], { p, d } = ancla(m, centro, c.position), q = d > 6 && proyectar(p, vista, proy, ancho, alto);
      o.n.hidden = !q;
      if (!q) return;
      // cuanto más lejos del centro de la mirada, más tenue; las discretas solo dicen el nombre al mirarlas
      const fuera = Math.min(1, Math.hypot(q[0] - ancho / 2, q[1] - alto / 2) / (ancho / 2));
      ven.push({ o, m, d, fuera, x: q[0], y: q[1], grupo: m.grupo, mirada: fuera < 0.2 });
    });
    const montones = agrupar(ven);
    ven.forEach((v, i) => {
      const { o, m, d, fuera } = v, monton = montones[i];
      o.n.hidden = monton === '';
      if (o.n.hidden) return;
      const nombrada = !!monton || (m.grupo ? v.mirada : m.nivel === 1 || fuera < 0.35);
      o.texto.hidden = !nombrada;
      v.fija = !!monton;
      o.n.style.opacity = monton ? '1' : ((m.nivel === 1 ? 1 : 0.9) * (1 - 0.2 * fuera)).toFixed(2);
      const nombre = monton || m.n, t = monton ? '' : distancia(d);
      if (o.nombre.textContent !== nombre) o.nombre.textContent = nombre;
      if (o.lejos.textContent !== t) o.lejos.textContent = t;
      const clave = nombrada ? nombre : '';
      [v.an, v.al] = o.medida[clave] ||= [o.n.offsetWidth, o.n.offsetHeight];
    });
    // los principales eligen sitio primero; detrás, el anuncio del grupo
    const turno = v => v.m.nivel === 1 ? 0 : v.fija ? 1 : 2;
    const puestas = ven.filter(v => !v.o.n.hidden).sort((a, b) => turno(a) - turno(b));
    // la brújula (hud.js) ocupa arriba en el centro
    const k = Math.max(0.65, alto / 900), brujula = [ancho / 2 - 330 * k, 0, ancho / 2 + 330 * k, 92 * k];
    repartir(puestas, [brujula]).forEach((sube, i) => {
      const { o, x, y, an, al } = puestas[i];
      o.n.hidden = sube === null;
      if (sube === null) return;
      o.n.style.transform = `translate(${Math.round(x - an / 2)}px,${Math.round(y - sube - al)}px)`;
      o.pie.style.height = Math.round(sube) + 'px';
    });
  }

  const luego = () => requestAnimationFrame(actualizar);
  motor.alCada(actualizar);
  // en pausa no hay alCada, pero las vistas (1 a 9) y el tamaño de la ventana cambian lo que se ve
  addEventListener('keydown', e => {
    if (e.code === 'KeyI' && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !mandos.atlas?.abierto) {
      capa.hidden = !capa.hidden;
      hud.decir(capa.hidden ? 'Iconos de los lugares quitados' : 'Iconos de los lugares puestos', 2);
    }
    luego();
  });
  addEventListener('resize', luego);
  addEventListener('click', luego);
  actualizar();
  return { marcas, actualizar, capa };
}
