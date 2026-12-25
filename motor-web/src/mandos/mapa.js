// Plano a pantalla completa con los lugares del juego, su lista y su ficha. Solo se usa si existe mandos/lugares.json.
// No sabe nada de ningún juego: el plano (en rectángulo x0..y1 o en «marco» girado), los rótulos y los lugares salen de ese fichero.
const SERIF = "Georgia, 'Times New Roman', serif";
const TINTA = '#2b2118';

// [nombre del tipo, color, contorno de la chapa, dibujo de dentro]: cada tipo se distingue por la forma además de por el color
export const TIPOS = {
  estatua: ['Estatuas', '#7a3b2e', '<circle cx="16" cy="16" r="14"/>',
    '<circle cx="16" cy="9" r="3"/><path d="M12 21l1-8h6l1 8zM10 22h12v3H10z"/>'],
  monumento: ['Monumentos', '#4a3f63', '<path d="M16 1L31 13L26 30H6L1 13Z"/>',
    '<path d="M16 6l3 4v13h-6V10zM9 24h14v3H9z"/>'],
  fuente: ['Fuentes', '#1f6d8c', '<path d="M16 1C22 9 29 14 29 20a13 11 0 0 1-26 0C3 14 10 9 16 1Z"/>',
    '<path d="M15 12h2v8h-2zM15 13q-6-3-6 5h1.6q0-5 4.4-3zM17 13q6-3 6 5h-1.6q0-5-4.4-3zM8 21h16q-2 6-8 6t-8-6z"/>'],
  puente: ['Puentes y arcos', '#6b5a3a', '<rect x="1" y="7" width="30" height="19" rx="3"/>',
    '<path d="M4 11h24v11h-5q-1-7-7-7t-7 7H4z"/>'],
  edificio: ['Edificios', '#8c4a22', '<rect x="3" y="3" width="26" height="26"/>',
    '<path d="M7 15l9-8l9 8h-2v10h-5v-6h-4v6H9V15z"/>'],
  paisaje: ['Paisajes', '#4f6b2f', '<path d="M9 2h14l8 14l-8 14H9L1 16Z"/>',
    '<path d="M5 23l8-12l4 6l3-4l7 10z"/>'],
  lago: ['Lagos', '#2e5f9e', '<ellipse cx="16" cy="16" rx="15" ry="11"/>',
    '<path d="M6 13q2.5-3 5 0t5 0t5 0t5 0v2.5q-2.500 3-5 0t-5 0t-5 0t-5 0zM6 19q2.500-3 5 0t5 0t5 0t5 0v2.500q-2.500 3-5 0t-5 0t-5 0t-5 0z"/>'],
  jardin: ['Jardines', '#9a3f6b', '<path d="M16 1q6 0 6 6q8-1 8 6q0 4-3 4q5 5 0 10q-4 3-7-1q-4 7-9 1q-5 4-8-1q-3-5 1-9q-4-2-3-6q2-5 9-4q0-6 6-6Z"/>',
    '<circle cx="16" cy="10" r="3.500"/><circle cx="10" cy="15" r="3.500"/><circle cx="22" cy="15" r="3.500"/><circle cx="12.500" cy="22" r="3.500"/><circle cx="19.500" cy="22" r="3.500"/>'],
  juego: ['Juegos y deporte', '#b07a10', '<path d="M16 1L31 16L16 31L1 16Z"/>',
    '<circle cx="16" cy="16" r="7" fill="none" stroke="#fff" stroke-width="2"/><path d="M11 12q5 4 0 8M21 12q-5 4 0 8" fill="none" stroke="#fff" stroke-width="1.500"/>'],
  placa: ['Placas', '#3d4a45', '<rect x="5" y="1" width="22" height="30" rx="2"/>',
    '<path d="M10 8h12v2.500H10zM10 13h12v2H10zM10 17.500h12v2H10zM10 22h8v2h-8z"/>'],
};
const OTRO = ['Otros', '#555', '<circle cx="16" cy="16" r="13"/>', '<circle cx="16" cy="16" r="4"/>'];
const tipoDe = t => TIPOS[t] || OTRO;
export const icono = (t, lado = 30) => {
  const [, color, forma, dibujo] = tipoDe(t);
  return `<svg viewBox="-1 -1 34 34" width="${lado}" height="${lado}" aria-hidden="true"><g fill="${color}" stroke="#fdf8ea" stroke-width="2">${forma}</g><g fill="#fff">${dibujo}</g></svg>`;
};

const CSS = `
.atlas{position:fixed;inset:0;z-index:50;display:flex;background:#e9e1ca;color:${TINTA};font:14px/1.45 ${SERIF};user-select:none;text-shadow:none}
.atlas[hidden],.atlas [hidden]{display:none!important}
.atlas button,.atlas input{font:inherit;color:inherit}
.atlas button{background:#f6f0dd;border:1px solid #7b6a4c;border-radius:2px;cursor:pointer;padding:3px 9px}
.atlas button:hover:not(:disabled){background:#fffaea}
.atlas :focus-visible{outline:2px solid #b3261a;outline-offset:1px}
.atlas .lat{width:290px;flex:none;display:flex;flex-direction:column;border-right:3px double #7b6a4c;background:#f1ead4;min-height:0}
.atlas .lat h1{margin:0;padding:10px 14px 2px;font-size:20px;font-weight:normal;letter-spacing:.06em;text-transform:uppercase}
.atlas .lat .sub{padding:0 14px 8px;font-style:italic;font-size:12px}
.atlas .lat input[type=search]{margin:0 14px 8px;padding:5px 8px;background:#fffaea;border:1px solid #7b6a4c;user-select:text}
.atlas .filtros{display:flex;flex-wrap:wrap;gap:4px;padding:0 14px 8px;border-bottom:1px solid #b5a47f}
.atlas .filtros button{display:flex;align-items:center;gap:3px;padding:1px 5px 1px 2px;font-size:12px}
.atlas .filtros button[aria-pressed=false]{opacity:.42;text-decoration:line-through}
.atlas .lista{overflow-y:auto;flex:1;min-height:80px;padding-bottom:12px}
.atlas .lista h2{margin:10px 14px 2px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;border-bottom:1px solid #b5a47f}
.atlas .lista button{display:flex;gap:7px;align-items:center;width:100%;border:0;background:none;text-align:left;padding:3px 14px}
.atlas .lista button[aria-current=true]{background:#e0d3ad}
.atlas .lista button svg{flex:none}
.atlas .lista p{margin:12px 14px}
.atlas .zona{position:relative;flex:1;min-width:0;overflow:hidden;cursor:grab;touch-action:none}
.atlas .zona.arrastrando{cursor:grabbing}
.atlas canvas{position:absolute;inset:0;width:100%;height:100%}
.atlas .marcas{position:absolute;inset:0}
.atlas .marca{position:absolute;width:30px;height:30px;margin:-15px 0 0 -15px;padding:0;border:0;background:none;line-height:0}
.atlas .marca:hover:not(:disabled){background:none;transform:scale(1.18)}
.atlas .marca.elegida{filter:drop-shadow(0 0 4px #e0271a) drop-shadow(0 0 3px #e0271a);z-index:2}
.atlas .marca.grupo{width:32px;height:32px;margin:-16px 0 0 -16px;border-radius:50%;border:3px double #fdf8ea;background:#2b2118;color:#fdf8ea;font-weight:bold;line-height:1}
.atlas .marca.grupo:hover:not(:disabled){background:#4a3a2a}
.atlas .nom{position:absolute;white-space:nowrap;font-size:13px;font-weight:bold;pointer-events:none;line-height:16px;
  text-shadow:0 0 2px #f8f2e0,0 0 2px #f8f2e0,0 0 3px #f8f2e0,0 0 3px #f8f2e0}
.atlas .botones{position:absolute;left:10px;top:10px;display:flex;gap:5px;cursor:default}
.atlas .botones button{min-width:30px;box-shadow:0 1px 3px rgba(0,0,0,.3)}
.atlas .ficha{width:420px;flex:none;overflow-y:auto;background:#f6f0dd;border-left:3px double #7b6a4c;padding:12px 18px 20px;user-select:text}
.atlas .ficha .cab{display:flex;gap:9px;align-items:flex-start}
.atlas .ficha h2{margin:0;font-size:21px;line-height:1.2;flex:1;font-weight:normal}
.atlas .ficha .orig{font-style:italic}
.atlas .ficha .dato{font-size:13px;margin-top:4px}
.atlas .ficha h3{margin:16px 0 6px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;border-bottom:1px solid #b5a47f}
.atlas .ficha figure{margin:0 0 12px}
.atlas .ficha figure button{display:block;width:100%;padding:3px;background:#fff;line-height:0;cursor:zoom-in}
.atlas .ficha figure img{width:100%;height:auto;max-height:340px;object-fit:contain;background:#ddd3b8}
.atlas .ficha figcaption{font-size:12px;margin-top:3px}
.atlas .ficha blockquote{margin:6px 0;padding:10px 12px;border:1px solid #7b6a4c;background:#ece3c8;white-space:pre-wrap;text-align:center}
.atlas .ficha .trad{white-space:pre-wrap}
.atlas .ficha .ir{width:100%;padding:9px;font-size:17px;background:#7a2a1c;color:#fdf8ea;border-color:#4a150c;margin:12px 0 2px}
.atlas .ficha .ir:hover:not(:disabled){background:#923526}
.atlas .ficha .ir:disabled{background:#cfc5a9;color:#5d5340;border-color:#9b8d6c;cursor:default;font-size:14px}
.atlas .ficha a{color:#6b2a1c;overflow-wrap:anywhere}
.atlas .ficha details{font-size:12px;margin-top:12px}
.atlas .ampliada{position:fixed;inset:0;z-index:3;background:rgba(18,14,8,.93);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:16px;color:#f2ead4}
.atlas .ampliada img{max-width:96vw;max-height:calc(100vh - 130px);object-fit:contain}
.atlas .ampliada div{display:flex;gap:8px;align-items:center;color:${TINTA}}
.atlas .ampliada p{margin:0;text-align:center;max-width:900px}
.atlas-fundido{position:fixed;inset:0;z-index:60;background:#000;opacity:0;pointer-events:none;transition:opacity .18s;display:flex;align-items:center;justify-content:center;color:#e9e2d0;font:18px ${SERIF}}
@media (max-width:1400px){.atlas .lat{width:250px}.atlas .ficha{width:360px}}
@media (max-height:760px){.atlas{font-size:13px}.atlas .lat h1{font-size:17px;padding-top:6px}.atlas .lat .sub{padding-bottom:4px}.atlas .filtros button{font-size:11px}.atlas .filtros svg{width:15px;height:15px}}
`;

const limpio = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const llano = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const credito = f => [f.ano, f.autor, f.licencia].filter(Boolean).map(limpio).join(' · ');
const enlace = (u, texto) => /^https?:\/\//.test(u || '') ? `<a href="${limpio(u)}" target="_blank" rel="noopener noreferrer">${texto}</a>` : '';

// lugares.json o null: sin él el juego se queda con el plano de siempre
export async function leerLugares(base) {
  try {
    const r = await fetch(base + 'lugares.json', { cache: 'no-cache' });
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`lugares.json: ${r.status}`);
    const d = await r.json();
    if (!Array.isArray(d.lugares) || !d.lugares.length) return null;
    return d;
  } catch (e) {
    console.error('No se pudo leer el plano de lugares:', e.message);
    return null;
  }
}

export class Atlas {
  // datos: lugares.json; base: carpeta de sus rutas; plano: el de mandos.json si lugares.json no trae otro;
  // estado() -> {x, y, rumbo, lugar}; disponible(lugar) -> bool; ir(lugar); cerrar()
  constructor({ datos, base, plano, rotulos, estado, disponible, ir, cerrar }) {
    Object.assign(this, { datos, base, estado, disponible, alIr: ir, alCerrar: cerrar });
    this.plano = datos.plano || plano;
    this.rotulos = datos.rotulos || rotulos || [];
    this.lugares = datos.lugares.filter(l => Array.isArray(l.pos)).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'));
    this.ocultos = new Set();
    this.busca = '';
    this.elegido = null;
    this.abierto = false;
    this.vista = null;                 // {s: puntos de pantalla por metro, x, y: esquina del plano en pantalla}
    this.anchos = new Map();
    this.montar();
  }

  montar() {
    const estilo = document.createElement('style');
    estilo.textContent = CSS;
    document.head.appendChild(estilo);
    const r = this.raiz = document.createElement('div');
    r.className = 'atlas';
    r.hidden = true;
    r.setAttribute('role', 'dialog');
    r.setAttribute('aria-label', 'Plano');
    const presentes = [...new Set(this.lugares.map(l => l.tipo))].sort((a, b) => Object.keys(TIPOS).indexOf(a) - Object.keys(TIPOS).indexOf(b));
    r.innerHTML = `<aside class="lat"><h1>${limpio(this.datos.titulo || 'Plano')}</h1><div class="sub">${limpio(this.datos.subtitulo || '')}</div>
      <input type="search" placeholder="Buscar un lugar" aria-label="Buscar un lugar">
      <div class="filtros">${presentes.map(t => `<button type="button" data-tipo="${limpio(t)}" aria-pressed="true">${icono(t, 18)}${tipoDe(t)[0]}</button>`).join('')}
      <button type="button" data-todos="1">Todos</button><button type="button" data-todos="0">Ninguno</button></div>
      <nav class="lista" aria-label="Lugares"></nav></aside>
      <div class="zona" tabindex="0" aria-label="Plano: flechas para moverlo, más y menos para ampliar"><canvas></canvas><div class="marcas"></div>
      <div class="botones"><button type="button" data-v="mas" title="Acercar (+)">+</button><button type="button" data-v="menos" title="Alejar (−)">−</button>
      <button type="button" data-v="todo" title="Ver todo el plano (0)">Todo el plano</button><button type="button" data-v="yo">Dónde estoy</button>
      <button type="button" data-v="cerrar" title="Cerrar (M o Esc)">Cerrar (M)</button></div></div>
      <section class="ficha" aria-live="polite" hidden></section>
      <div class="ampliada" hidden><img alt=""><p></p><div><button type="button" data-a="-1">Anterior</button><button type="button" data-a="0">Cerrar</button><button type="button" data-a="1">Siguiente</button></div></div>`;
    document.body.appendChild(r);
    this.fundido = document.createElement('div');
    this.fundido.className = 'atlas-fundido';
    document.body.appendChild(this.fundido);
    const q = s => r.querySelector(s);
    this.zona = q('.zona'); this.lienzo = q('canvas'); this.marcas = q('.marcas'); this.lista = q('.lista');
    this.ficha = q('.ficha'); this.ampliada = q('.ampliada'); this.entrada = q('input');

    this.entrada.addEventListener('input', () => { this.busca = llano(this.entrada.value.trim()); this.refrescar(); });
    r.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      const d = b.dataset;
      if (d.tipo) { if (!this.ocultos.delete(d.tipo)) this.ocultos.add(d.tipo); this.refrescar(); }
      else if (d.todos) { this.ocultos = d.todos === '1' ? new Set() : new Set(presentes); this.refrescar(); }
      else if (d.id) this.elegir(d.id);
      else if (d.grupo) this.abrirGrupo(d.grupo.split(' '));
      else if (d.v === 'mas') this.ampliar(1.5);
      else if (d.v === 'menos') this.ampliar(1 / 1.5);
      else if (d.v === 'todo') { this.encajar(); this.pintar(); }
      else if (d.v === 'yo') { const { x, y } = this.estado(); this.centrar(x, y, Math.max(this.vista.s, 2)); }
      else if (d.v === 'cerrar') this.alCerrar();
      else if (d.v === 'cerrarficha') this.cerrarFicha();
      else if (d.v === 'ir') this.alIr(this.elegido);
      else if (d.foto) this.ampliarFoto(+d.foto);
      else if (d.a) { if (+d.a) this.ampliarFoto(this.foto + +d.a); else this.ampliada.hidden = true; }
    });
    this.zona.addEventListener('wheel', e => {
      e.preventDefault();
      const c = this.zona.getBoundingClientRect();
      this.ampliar(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0016)), e.clientX - c.left, e.clientY - c.top);
    }, { passive: false });
    let arrastre = null;
    this.zona.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('button')) return;
      arrastre = [e.clientX, e.clientY];
      this.zona.setPointerCapture(e.pointerId);
      this.zona.classList.add('arrastrando');
    });
    this.zona.addEventListener('pointermove', e => {
      if (!arrastre) return;
      this.vista.x += e.clientX - arrastre[0];
      this.vista.y += e.clientY - arrastre[1];
      arrastre = [e.clientX, e.clientY];
      this.pintar();
    });
    for (const n of ['pointerup', 'pointercancel']) this.zona.addEventListener(n, () => { arrastre = null; this.zona.classList.remove('arrastrando'); });
    // si cambia el hueco (ventana o ficha), el centro del plano sigue en el centro
    new ResizeObserver(() => {
      const w = this.zona.clientWidth, h = this.zona.clientHeight;
      if (!this.abierto || !this.vista || !w) return;
      this.vista.x += (w - this.vista.w) / 2;
      this.vista.y += (h - this.vista.h) / 2;
      this.vista.w = w; this.vista.h = h;
      this.pintar();
    }).observe(this.zona);
  }

  // metros del juego -> metros sobre el plano (desde su esquina de arriba a la izquierda)
  enPlano(x, y) {
    const p = this.plano, m = p.marco;
    if (!m) return [x - p.x0, p.y1 - y];
    const dx = x - m.origen[0], dy = y - m.origen[1];
    return [dx * m.cos + dy * m.sen, dx * m.sen - dy * m.cos];
  }

  medidasPlano() {
    const p = this.plano, m = p.marco;
    return m ? [m.ancho_m, m.alto_m] : [p.x1 - p.x0, p.y1 - p.y0];
  }

  pantalla(x, y) {
    const [u, v] = this.enPlano(x, y), t = this.vista;
    return [t.x + u * t.s, t.y + v * t.s];
  }

  async abrir() {
    this.abierto = true;
    this.raiz.hidden = false;
    if (!this.imagen && this.plano) {
      this.imagen = new Image();
      this.imagen.onload = () => this.abierto && this.pintar();
      this.imagen.onerror = () => console.error('No se pudo cargar el plano', this.imagen.src);
      // el de lugares.json va junto a él; el de mandos.json ya trae la ruta desde la web
      this.imagen.src = (this.plano === this.datos.plano ? this.base : '') + this.plano.f;
    }
    if (!this.vista || this.vista.w !== this.zona.clientWidth || this.vista.h !== this.zona.clientHeight) this.encajar();
    this.refrescar();
    this.zona.focus();
  }

  cerrar() {
    this.abierto = false;
    this.ampliada.hidden = true;
    this.raiz.hidden = true;
  }

  limites() {
    const [a, b] = this.medidasPlano(), min = Math.min(this.zona.clientWidth / a, this.zona.clientHeight / b);
    return [min * 0.9, Math.max(8, min * 6)];
  }

  encajar() {
    const [a, b] = this.medidasPlano(), w = this.zona.clientWidth, h = this.zona.clientHeight, s = Math.min(w / a, h / b) * 0.98;
    this.vista = { s, x: (w - a * s) / 2, y: (h - b * s) / 2, w, h };
  }

  ampliar(k, px = this.zona.clientWidth / 2, py = this.zona.clientHeight / 2) {
    const t = this.vista, [min, max] = this.limites(), s = Math.max(min, Math.min(max, t.s * k)), r = s / t.s;
    t.x = px - (px - t.x) * r;
    t.y = py - (py - t.y) * r;
    t.s = s;
    this.pintar();
  }

  centrar(x, y, s = this.vista.s) {
    const [u, v] = this.enPlano(x, y), t = this.vista;
    t.w = this.zona.clientWidth; t.h = this.zona.clientHeight;
    t.s = Math.min(s, this.limites()[1]);
    t.x = t.w / 2 - u * t.s;
    t.y = t.h / 2 - v * t.s;
    this.pintar();
  }

  abrirGrupo(ids) {
    const p = ids.map(i => this.enPlano(...this.lugares.find(l => l.id === i).pos));
    const us = p.map(q => q[0]), vs = p.map(q => q[1]), du = Math.max(...us) - Math.min(...us), dv = Math.max(...vs) - Math.min(...vs);
    const t = this.vista, w = this.zona.clientWidth, h = this.zona.clientHeight;
    t.s = Math.min(this.limites()[1], Math.max(t.s * 1.8, Math.min((w - 160) / (du || 1), (h - 160) / (dv || 1))));
    t.x = w / 2 - (Math.min(...us) + du / 2) * t.s;
    t.y = h / 2 - (Math.min(...vs) + dv / 2) * t.s;
    this.pintar();
    this.zona.focus();
  }

  visibles() {
    return this.lugares.filter(l => !this.ocultos.has(l.tipo) && (!this.busca || llano(`${l.nombre} ${l.original} ${l.autor} ${l.ano}`).includes(this.busca)));
  }

  refrescar() {
    for (const b of this.raiz.querySelectorAll('[data-tipo]')) b.setAttribute('aria-pressed', !this.ocultos.has(b.dataset.tipo));
    const v = this.visibles(), grupos = new Map();
    for (const t of [...Object.keys(TIPOS), ...v.map(l => l.tipo)]) if (!grupos.has(t)) grupos.set(t, v.filter(l => l.tipo === t));
    this.lista.innerHTML = [...grupos].filter(([, g]) => g.length).map(([t, g]) => `<h2>${tipoDe(t)[0]} (${g.length})</h2>` +
      g.map(l => `<button type="button" data-id="${limpio(l.id)}" aria-current="${l === this.elegido}">${icono(l.tipo, 20)}<span>${limpio(l.nombre)}</span></button>`).join('')).join('')
      || '<p>Ningún lugar coincide con la búsqueda y los filtros.</p>';
    this.pintar();
  }

  elegir(id) {
    const l = this.lugares.find(q => q.id === id);
    if (!l) return;
    this.elegido = l;
    const placa = l.placa, fotos = this.fotos = [...(placa?.foto ? [placa.foto] : []), ...(l.fotos || [])];
    const figura = (f, i) => `<figure><button type="button" data-foto="${i}" aria-label="Ampliar la foto"><img src="${limpio(this.base + f.f)}" alt="${limpio(f.pie || l.nombre)}"></button>
      <figcaption>${limpio(f.pie)}<br>${credito(f)} ${enlace(f.url, 'origen')}</figcaption></figure>`;
    const hay = this.disponible(l), resto = fotos.map(figura).slice(placa?.foto ? 1 : 0);
    this.ficha.innerHTML = `<div class="cab">${icono(l.tipo, 34)}<h2>${limpio(l.nombre)}</h2><button type="button" data-v="cerrarficha" aria-label="Cerrar la ficha">✕</button></div>
      ${l.original ? `<div class="orig">${limpio(l.original)}</div>` : ''}
      <div class="dato">${[l.ano && 'Año: ' + limpio(l.ano), l.autor && 'Autor: ' + limpio(l.autor)].filter(Boolean).join('<br>')}</div>
      <button type="button" class="ir" data-v="ir"${hay ? '' : ' disabled'}>${hay ? 'Ir allí' : 'Esa parte aún no está en el navegador'}</button>
      <p>${limpio(l.resumen)}</p>
      ${placa ? `<h3>La placa</h3>${placa.foto ? figura(placa.foto, 0) : '<p><i>No hay foto libre de esta placa.</i></p>'}
        ${placa.texto ? `<blockquote>${limpio(placa.texto)}</blockquote>` : '<p><i>La inscripción no se ha podido contrastar.</i></p>'}
        ${placa.traduccion ? `<p class="trad">${limpio(placa.traduccion)}</p>` : ''}` : ''}
      ${resto.length ? `<h3>Fotos</h3>${resto.join('')}` : ''}
      ${l.fuentes?.length ? `<details><summary>Fuentes</summary><ul>${l.fuentes.map(f => `<li>${/^https?:\/\/\S+$/.test(f) ? enlace(f, limpio(f)) : limpio(f)}</li>`).join('')}</ul></details>` : ''}`;
    this.ficha.hidden = false;
    this.ficha.scrollTop = 0;
    for (const b of this.lista.querySelectorAll('[data-id]')) b.setAttribute('aria-current', b.dataset.id === id);
    this.lista.querySelector('[aria-current=true]')?.scrollIntoView({ block: 'nearest' });
    this.centrar(l.pos[0], l.pos[1], Math.max(this.vista.s, Math.min(2.5, this.limites()[1])));
  }

  cerrarFicha() {
    this.ficha.hidden = true;
    this.elegido = null;
    for (const b of this.lista.querySelectorAll('[data-id]')) b.setAttribute('aria-current', 'false');
    this.pintar();
    this.zona.focus();
  }

  ampliarFoto(i) {
    const n = this.fotos.length;
    this.foto = (i + n) % n;
    const f = this.fotos[this.foto];
    this.ampliada.querySelector('img').src = this.base + f.f;
    this.ampliada.querySelector('p').innerHTML = `${limpio(f.pie)}<br>${credito(f)}`;
    for (const b of this.ampliada.querySelectorAll('[data-a="1"],[data-a="-1"]')) b.hidden = n < 2;
    this.ampliada.hidden = false;
    this.ampliada.querySelector('[data-a="0"]').focus();
  }

  // todas las teclas mientras el plano está abierto
  tecla(e) {
    const k = e.key, escribiendo = e.target === this.entrada;
    if (k === 'Escape') {
      if (!this.ampliada.hidden) this.ampliada.hidden = true;
      else if (escribiendo && this.entrada.value) { this.entrada.value = this.busca = ''; this.refrescar(); }
      else if (!this.ficha.hidden) this.cerrarFicha();
      else this.alCerrar();
    } else if (escribiendo) {
      if (k === 'Enter') { const v = this.visibles(); if (v.length) this.elegir(v[0].id); }
      else if (k === 'ArrowDown') this.lista.querySelector('button')?.focus();
      else return;
    } else if (e.code === 'KeyM') { if (!e.repeat) this.alCerrar(); }
    else if (!this.ampliada.hidden) { if (k === 'ArrowLeft') this.ampliarFoto(this.foto - 1); else if (k === 'ArrowRight') this.ampliarFoto(this.foto + 1); else return; }
    else if (k === '/') this.entrada.focus();
    else if (k === '+') this.ampliar(1.4);
    else if (k === '-') this.ampliar(1 / 1.4);
    else if (k === '0') { this.encajar(); this.pintar(); }
    else if ((k === 'ArrowDown' || k === 'ArrowUp') && this.lista.contains(e.target)) {
      const b = [...this.lista.querySelectorAll('button')];
      b[Math.max(0, Math.min(b.length - 1, b.indexOf(e.target) + (k === 'ArrowDown' ? 1 : -1)))]?.focus();
    } else if (k.startsWith('Arrow') && e.target === this.zona) {
      this.vista.x += k === 'ArrowLeft' ? 80 : k === 'ArrowRight' ? -80 : 0;
      this.vista.y += k === 'ArrowUp' ? 80 : k === 'ArrowDown' ? -80 : 0;
      this.pintar();
    } else return;
    e.preventDefault();
  }

  pintar() {
    if (!this.abierto || !this.vista || !this.plano) return;
    const w = this.zona.clientWidth, h = this.zona.clientHeight, dpr = devicePixelRatio || 1, c = this.lienzo, t = this.vista;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const g = c.getContext('2d'), [a, b] = this.medidasPlano();
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = '#e4dbc2';
    g.fillRect(0, 0, w, h);
    g.imageSmoothingQuality = 'high';
    if (this.imagen?.complete && this.imagen.naturalWidth) g.drawImage(this.imagen, t.x, t.y, a * t.s, b * t.s);
    g.strokeStyle = TINTA; g.lineWidth = 1.5; g.strokeRect(t.x, t.y, a * t.s, b * t.s);

    const ocupado = [];             // cajas [x0, y0, x1, y1] que un nombre no puede pisar
    const libre = q => q[0] >= 2 && q[2] <= w - 2 && q[1] >= 2 && q[3] <= h - 2 && !ocupado.some(o => q[0] < o[2] && q[2] > o[0] && q[1] < o[3] && q[3] > o[1]);
    ocupado.push([0, 0, 330, 46], [w - 96, 0, w, 100], [0, h - 52, 250, h]);
    const grupos = this.agrupar(w, h);
    for (const q of grupos) ocupado.push([q.x - 15, q.y - 15, q.x + 15, q.y + 15]);

    g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    for (const r of this.rotulos) {
      if ((r.min && t.s < r.min) || (r.max && t.s > r.max)) continue;
      const [px, py] = this.pantalla(...r.p);
      const [tam, estilo, color] = { agua: [14, 'italic ', '#1d4660'], calle: [12, '', '#4a3d2c'], zona: [15, 'bold ', '#2f3d18'] }[r.clase] || [14, 'bold ', TINTA];
      g.font = `${estilo}${tam}px ${SERIF}`;
      const ancho = g.measureText(r.n).width, caja = [px - ancho / 2, py - tam / 2, px + ancho / 2, py + tam / 2];
      if (!libre(caja)) continue;
      ocupado.push(caja);
      g.lineWidth = 3.5; g.strokeStyle = 'rgba(248,242,224,.9)'; g.strokeText(r.n, px, py);
      g.fillStyle = color; g.fillText(r.n, px, py);
    }

    // marcas y nombres
    const trozos = [], medir = s => {
      let n = this.anchos.get(s);
      if (n === undefined) { g.font = `bold 13px ${SERIF}`; this.anchos.set(s, n = g.measureText(s).width); }
      return n;
    };
    for (const q of grupos) {
      if (q.l.length > 1) {
        const n = `${q.l.length} lugares: ${q.l.map(l => l.nombre).join(', ')}`;
        trozos.push(`<button type="button" tabindex="-1" class="marca grupo${q.l.includes(this.elegido) ? ' elegida' : ''}" data-grupo="${limpio(q.l.map(l => l.id).join(' '))}" style="left:${q.x}px;top:${q.y}px" title="${limpio(n)}" aria-label="${limpio(n)}">${q.l.length}</button>`);
        continue;
      }
      const l = q.l[0];
      trozos.push(`<button type="button" tabindex="-1" class="marca${l === this.elegido ? ' elegida' : ''}" data-id="${limpio(l.id)}" style="left:${q.x}px;top:${q.y}px" title="${limpio(l.nombre)}" aria-label="${limpio(l.nombre)}">${icono(l.tipo)}</button>`);
      const n = medir(l.nombre);
      for (const [x, y] of [[q.x + 17, q.y - 8], [q.x - 17 - n, q.y - 8], [q.x - n / 2, q.y + 16], [q.x - n / 2, q.y - 32]]) {
        const caja = [x, y, x + n, y + 16];
        if (!libre(caja)) continue;
        ocupado.push(caja);
        trozos.push(`<span class="nom" style="left:${x}px;top:${y}px">${limpio(l.nombre)}</span>`);
        break;
      }
    }
    this.marcas.innerHTML = trozos.join('');
    this.jugador(g);
    this.brujula(g, w);
    this.escala(g, h);
  }

  // con poco aumento, lo que se pisaría se junta en un círculo con la cuenta; al máximo se abre en corro
  agrupar(w, h) {
    const max = this.limites()[1], alTope = this.vista.s >= max * 0.95, grupos = [];
    const lista = this.visibles().sort((a, b) => (b === this.elegido) - (a === this.elegido));
    for (const l of lista) {
      const [x, y] = this.pantalla(...l.pos);
      const q = grupos.find(o => Math.hypot(o.x - x, o.y - y) < 30);
      if (q && !alTope && l !== this.elegido && q.l[0] !== this.elegido) q.l.push(l);
      else if (q) {
        const n = q.n = (q.n || 0) + 1, giro = n * 2.4;
        grupos.push({ x: q.x + 32 * Math.cos(giro), y: q.y + 32 * Math.sin(giro), l: [l] });
      } else grupos.push({ x, y, l: [l] });
    }
    return grupos.filter(o => o.x > -20 && o.y > -20 && o.x < w + 20 && o.y < h + 20);
  }

  // hacia dónde cae en la pantalla un rumbo (radianes desde el norte, horario), como ángulo desde arriba
  angulo(rumbo) {
    const [x, y] = this.plano.marco ? this.plano.marco.origen : [this.plano.x0, this.plano.y1];
    const a = this.enPlano(x, y), b = this.enPlano(x + Math.sin(rumbo), y + Math.cos(rumbo));
    return Math.atan2(b[0] - a[0], a[1] - b[1]);
  }

  jugador(g) {
    const { x, y, rumbo, lugar } = this.estado(), [px, py] = this.pantalla(x, y), a = this.angulo(rumbo);
    g.save();
    g.translate(px, py);
    g.rotate(a);
    g.fillStyle = 'rgba(204,5,2,.2)';
    g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 52, -Math.PI / 2 - 0.6, -Math.PI / 2 + 0.6); g.fill();
    g.beginPath(); g.moveTo(0, -17); g.lineTo(11, 11); g.lineTo(0, 5); g.lineTo(-11, 11); g.closePath();
    g.fillStyle = '#cc0502'; g.strokeStyle = '#fff'; g.lineWidth = 2.5; g.stroke(); g.fill();
    g.restore();
    this.zona.dataset.jugador = `${x.toFixed(1)} ${y.toFixed(1)}`;
    const texto = lugar ? 'Estás en: ' + lugar : 'Estás aquí (flecha roja)';
    g.font = `bold 13px ${SERIF}`; g.textAlign = 'left';
    g.fillStyle = 'rgba(246,240,221,.94)';
    g.fillRect(10, this.zona.clientHeight - 74, g.measureText(texto).width + 16, 22);
    g.fillStyle = '#8c130c';
    g.fillText(texto, 18, this.zona.clientHeight - 63);
  }

  brujula(g, w) {
    g.save();
    g.translate(w - 50, 52);
    g.fillStyle = 'rgba(246,240,221,.94)'; g.strokeStyle = TINTA; g.lineWidth = 1;
    g.beginPath(); g.arc(0, 0, 40, 0, 7); g.fill(); g.stroke();
    g.rotate(this.angulo(0));
    for (let i = 0; i < 4; i++) {
      g.beginPath(); g.moveTo(0, -25); g.lineTo(5, 0); g.lineTo(-5, 0); g.closePath();
      g.fillStyle = i ? (i === 2 ? TINTA : '#9b8d6c') : '#b3261a'; g.fill();
      g.fillStyle = i ? TINTA : '#b3261a';
      g.font = `bold ${i ? 10 : 13}px ${SERIF}`; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(['N', 'E', 'S', 'O'][i], 0, -32);
      g.rotate(Math.PI / 2);
    }
    g.restore();
  }

  escala(g, h) {
    const s = this.vista.s, m = [1000, 500, 200, 100, 50, 20, 10, 5].find(v => v * s <= 170) || 5, largo = m * s, y = h - 22;
    g.fillStyle = 'rgba(246,240,221,.94)';
    g.fillRect(10, h - 46, Math.max(largo, 70) + 24, 36);
    for (let i = 0; i < 4; i++) { g.fillStyle = i % 2 ? '#fff' : TINTA; g.fillRect(22 + largo * i / 4, y, largo / 4, 5); }
    g.strokeStyle = TINTA; g.lineWidth = 1; g.strokeRect(22, y, largo, 5);
    g.fillStyle = TINTA; g.font = `12px ${SERIF}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillText(`${m} metros`, 22, y - 6);
    g.textBaseline = 'middle';
  }

  // funde a negro; con texto, lo enseña (cartel de carga)
  async negro(si, texto = '') {
    this.fundido.textContent = texto;
    this.fundido.style.opacity = si ? 1 : 0;
    await new Promise(s => setTimeout(s, 200));
  }
}
