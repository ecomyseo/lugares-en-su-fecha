// Tecla V: la foto aérea del sitio, a pantalla completa, con una flecha donde estás. Solo existe si el juego trae aerea/aerea.json
// (lo hace fabrica/aerea/aerea.py): {fotos: [{id, nombre, credito, m_px, ancho, alto, niveles, x0, y1}]}, norte arriba, en metros del juego.
// La foto va en teselas de 512 px por niveles, así que solo se baja lo que se ve y a la resolución que hace falta.
const LADO = 512, GUARDA = 240;                     // teselas que se conservan en memoria
const CSS = `.aerea{position:fixed;inset:0;z-index:51;background:#0d0f12;color:#ebe6d6;font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;user-select:none;cursor:grab;touch-action:none}
.aerea[hidden]{display:none!important}
.aerea.arrastrando{cursor:grabbing}
.aerea canvas{position:absolute;inset:0;width:100%;height:100%}
.aerea .barra{position:absolute;left:14px;top:14px;display:flex;gap:6px;flex-wrap:wrap;cursor:default}
.aerea button{font:inherit;color:inherit;background:rgba(10,12,20,.78);border:1px solid rgba(235,230,214,.35);border-radius:4px;padding:6px 11px;cursor:pointer}
.aerea button:hover{background:rgba(52,58,78,.9)}
.aerea button[aria-pressed=true]{background:#ebe6d6;color:#14161c}
.aerea :focus-visible{outline:2px solid #ffd257;outline-offset:1px}
.aerea .pie{position:absolute;left:14px;bottom:12px;max-width:62vw;background:rgba(10,12,20,.78);border-radius:4px;padding:6px 11px;cursor:default}
.aerea .pie b{color:#ffd257;font-weight:600}
.aerea .pie small{display:block;opacity:.8;font-size:12px}`;

// null si el juego no trae foto; un fallo de verdad se avisa
export async function leerAerea(base = 'aerea/') {
  try {
    const r = await fetch(base + 'aerea.json', { cache: 'no-cache' });
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`aerea.json: ${r.status}`);
    const d = await r.json();
    return d.fotos?.length ? d : null;
  } catch (e) {
    console.error('No se pudo leer la foto aérea:', e.message);
    return null;
  }
}

export class Aerea {
  // estado() -> {x, y, rumbo, lugar}; rotulos: [{n, p: [x, y]}]; cerrar(): lo que hace el juego al quitarla
  constructor({ datos, base = 'aerea/', rotulos = [], estado, cerrar }) {
    Object.assign(this, { datos, base, rotulos, estado, alCerrar: cerrar, abierto: false, nombres: true, vista: null, teselas: new Map(), foto: datos.fotos[0] });
    const estilo = document.createElement('style');
    estilo.textContent = CSS;
    document.head.append(estilo);
    const r = this.raiz = document.createElement('div');
    r.className = 'aerea';
    r.hidden = true;
    r.tabIndex = -1;
    r.setAttribute('role', 'dialog');
    r.setAttribute('aria-label', 'Foto aérea');
    this.lienzo = document.createElement('canvas');
    const barra = document.createElement('div');
    barra.className = 'barra';
    const boton = (texto, f, titulo = '') => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = texto;
      b.title = titulo;
      b.onclick = () => { f(b); r.focus(); };
      barra.append(b);
      return b;
    };
    boton('+', () => this.ampliar(1.5), 'Acercar (+)');
    boton('−', () => this.ampliar(1 / 1.5), 'Alejar (−)');
    boton('Toda la foto', () => { this.encajar(); this.pedir(); }, '0');
    boton('Dónde estoy', () => this.aqui());
    boton('Nombres', b => { this.nombres = !this.nombres; b.setAttribute('aria-pressed', this.nombres); this.pedir(); }).setAttribute('aria-pressed', true);
    this.elegir = datos.fotos.length > 1 ? datos.fotos.map(f => boton(f.nombre, () => this.poner(f), f.credito)) : [];
    boton('Cerrar (V)', () => this.alCerrar());
    this.pie = document.createElement('div');
    this.pie.className = 'pie';
    r.append(this.lienzo, barra, this.pie);
    document.body.append(r);

    r.addEventListener('wheel', e => { e.preventDefault(); this.ampliar(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0016)), e.clientX, e.clientY); }, { passive: false });
    let coge = null;
    r.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('button,.pie')) return;
      coge = [e.clientX, e.clientY];
      r.setPointerCapture(e.pointerId);
      r.classList.add('arrastrando');
    });
    r.addEventListener('pointermove', e => {
      if (!coge) return;
      this.vista.x -= (e.clientX - coge[0]) / this.vista.s;
      this.vista.y += (e.clientY - coge[1]) / this.vista.s;
      coge = [e.clientX, e.clientY];
      this.pedir();
    });
    for (const n of ['pointerup', 'pointercancel']) r.addEventListener(n, () => { coge = null; r.classList.remove('arrastrando'); });
    addEventListener('resize', () => this.abierto && this.pedir());
    // con la foto abierta, el teclado es suyo: ni el juego ni sus otras teclas se enteran
    addEventListener('keydown', e => { if (this.abierto) this.tecla(e); }, true);
  }

  // vista: {x, y: metros del juego en el centro de la pantalla; s: puntos de pantalla por metro}
  limites() {
    const f = this.foto, w = f.ancho * f.m_px, h = f.alto * f.m_px;
    return [Math.min(innerWidth / w, innerHeight / h) * 0.9, 6 / f.m_px / (devicePixelRatio || 1)];
  }

  encajar() {
    const f = this.foto, w = f.ancho * f.m_px, h = f.alto * f.m_px;
    this.vista = { x: f.x0 + w / 2, y: f.y1 - h / 2, s: Math.min(innerWidth / w, innerHeight / h) * 0.98 };
  }

  aqui() {
    const { x, y } = this.estado(), [a, b] = this.limites();
    this.vista = { x, y, s: Math.max(a, Math.min(b, Math.max(this.vista?.s || 0, 3))) };
    this.pedir();
  }

  poner(f) {
    this.foto = f;
    this.elegir.forEach((b, i) => b.setAttribute('aria-pressed', this.datos.fotos[i] === f));
    if (this.abierto) this.pedir();
  }

  ampliar(k, px = innerWidth / 2, py = innerHeight / 2) {
    const v = this.vista, [a, b] = this.limites(), s = Math.max(a, Math.min(b, v.s * k));
    v.x += (px - innerWidth / 2) * (1 / v.s - 1 / s);
    v.y -= (py - innerHeight / 2) * (1 / v.s - 1 / s);
    v.s = s;
    this.pedir();
  }

  abrir() {
    this.abierto = true;
    this.raiz.hidden = false;
    this.poner(this.foto);
    this.aqui();
    this.raiz.focus();
  }

  cerrar() {
    this.abierto = false;
    this.raiz.hidden = true;
  }

  tecla(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    e.stopImmediatePropagation();
    const k = e.key, enBoton = e.target.closest?.('.aerea button');
    if (k === 'Tab' || (enBoton && (k === 'Enter' || k === ' '))) return;        // que los botones se puedan usar sin ratón
    e.preventDefault();
    const paso = 90 / this.vista.s;
    if (e.code === 'KeyV' || k === 'Escape') { if (!e.repeat) this.alCerrar(); }
    else if (k === '+') this.ampliar(1.4);
    else if (k === '-') this.ampliar(1 / 1.4);
    else if (k === '0') { this.encajar(); this.pedir(); }
    else if (k.startsWith('Arrow')) {
      this.vista.x += k === 'ArrowLeft' ? -paso : k === 'ArrowRight' ? paso : 0;
      this.vista.y += k === 'ArrowUp' ? paso : k === 'ArrowDown' ? -paso : 0;
      this.pedir();
    }
  }

  pedir() {
    if (this.cola) return;
    this.cola = requestAnimationFrame(() => { this.cola = 0; if (this.abierto) this.pintar(); });
  }

  tesela(f, n, i, j) {
    const ruta = `${this.base}${f.id}/${n}/${i}_${j}.webp`;
    let t = this.teselas.get(ruta);
    if (t) { this.teselas.delete(ruta); this.teselas.set(ruta, t); return t; }      // la última usada, al final
    t = new Image();
    t.decoding = 'async';
    t.onload = () => { t.lista = true; if (this.abierto) this.pedir(); };
    t.onerror = () => console.error('Falta una tesela de la foto aérea:', ruta);
    t.src = ruta + (f.v ? '?v=' + f.v : '');
    this.teselas.set(ruta, t);
    if (this.teselas.size > GUARDA) this.teselas.delete(this.teselas.keys().next().value);
    return t;
  }

  pintar() {
    const c = this.lienzo, dpr = devicePixelRatio || 1, w = innerWidth, h = innerHeight, f = this.foto, v = this.vista;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const g = c.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = '#0d0f12';
    g.fillRect(0, 0, w, h);
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = 'high';
    const X = x => (x - v.x) * v.s + w / 2, Y = y => (v.y - y) * v.s + h / 2;
    // el nivel cuya resolución no baja de la de la pantalla; debajo, el más basto, para que nunca haya hueco
    const quiere = Math.max(0, Math.min(f.niveles - 1, Math.floor(Math.log2(1 / (v.s * dpr * f.m_px)) + 0.25)));
    for (const n of new Set([f.niveles - 1, Math.min(f.niveles - 1, quiere + 2), quiere])) {
      const m = f.m_px * 2 ** n, an = Math.ceil(f.ancho / 2 ** n), al = Math.ceil(f.alto / 2 ** n), paso = LADO * m;
      const i0 = Math.max(0, Math.floor((v.x - w / 2 / v.s - f.x0) / paso)), i1 = Math.min(Math.ceil(an / LADO) - 1, Math.floor((v.x + w / 2 / v.s - f.x0) / paso));
      const j0 = Math.max(0, Math.floor((f.y1 - v.y - h / 2 / v.s) / paso)), j1 = Math.min(Math.ceil(al / LADO) - 1, Math.floor((f.y1 - v.y + h / 2 / v.s) / paso));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const t = this.tesela(f, n, i, j);
        if (!t.lista) continue;
        const x = X(f.x0 + i * paso), y = Y(f.y1 - j * paso);
        g.drawImage(t, x, y, t.naturalWidth * m * v.s + 0.6, t.naturalHeight * m * v.s + 0.6);       // medio punto de más: sin rayas entre teselas
      }
    }
    if (this.nombres) this.rotular(g, X, Y, w, h);
    this.jugador(g, X, Y, w, h);
    this.norte(g, w);
    this.escala(g, w, h);
    const { x, y, lugar } = this.estado();
    const fuera = x < f.x0 || y > f.y1 || x > f.x0 + f.ancho * f.m_px || y < f.y1 - f.alto * f.m_px;
    this.pie.innerHTML = '<b></b><span></span><small></small>';
    this.pie.children[0].textContent = fuera ? 'Estás fuera de esta foto' : 'Estás aquí';
    this.pie.children[1].textContent = lugar ? ': ' + lugar : '';
    this.pie.children[2].textContent = `Foto aérea: ${f.nombre}. ${f.credito}`;
  }

  rotular(g, X, Y, w, h) {
    const puestos = [];
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.lineJoin = 'round';
    g.font = '600 13px Roboto,"Segoe UI",Arial,sans-serif';
    for (const r of this.rotulos) {
      if ((r.min && this.vista.s < r.min) || (r.max && this.vista.s > r.max)) continue;
      const x = X(r.p[0]), y = Y(r.p[1]), a = g.measureText(r.n).width / 2 + 4;
      if (x < a || y < 60 || x > w - a || y > h - 20 || puestos.some(q => Math.abs(q[0] - x) < q[2] + a && Math.abs(q[1] - y) < 17)) continue;
      puestos.push([x, y, a]);
      g.lineWidth = 3.5;
      g.strokeStyle = 'rgba(0,0,0,.85)';
      g.strokeText(r.n, x, y);
      g.fillStyle = '#fff';
      g.fillText(r.n, x, y);
    }
  }

  jugador(g, X, Y, w, h) {
    const { x, y, rumbo } = this.estado(), px = X(x), py = Y(y);
    this.raiz.dataset.jugador = `${x.toFixed(1)} ${y.toFixed(1)}`;
    const M = 26, dentro = px > M && py > M && px < w - M && py < h - M;
    g.save();
    if (dentro) {
      g.translate(px, py);
      g.rotate(rumbo);
      g.fillStyle = 'rgba(255,210,87,.28)';
      g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 74, -Math.PI / 2 - 0.55, -Math.PI / 2 + 0.55); g.fill();
      g.beginPath(); g.moveTo(0, -20); g.lineTo(13, 13); g.lineTo(0, 6); g.lineTo(-13, 13); g.closePath();
    } else {                                        // fuera de la vista: una punta en el borde, hacia donde queda
      const a = Math.atan2(py - h / 2, px - w / 2), k = Math.min((w / 2 - M) / Math.abs(Math.cos(a) || 1e-6), (h / 2 - M) / Math.abs(Math.sin(a) || 1e-6));
      g.translate(w / 2 + Math.cos(a) * k, h / 2 + Math.sin(a) * k);
      g.rotate(a + Math.PI / 2);
      g.beginPath(); g.moveTo(0, -16); g.lineTo(12, 10); g.lineTo(-12, 10); g.closePath();
    }
    g.lineWidth = 5; g.strokeStyle = '#fff'; g.stroke();
    g.fillStyle = '#e0190f'; g.fill();
    g.restore();
  }

  norte(g, w) {
    g.save();
    g.translate(w - 44, 48);
    g.fillStyle = 'rgba(10,12,20,.78)';
    g.beginPath(); g.arc(0, 0, 30, 0, 7); g.fill();
    g.fillStyle = '#ff6a57';
    g.beginPath(); g.moveTo(0, -10); g.lineTo(7, 14); g.lineTo(0, 9); g.lineTo(-7, 14); g.closePath(); g.fill();
    g.font = 'bold 14px Roboto,Arial,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('N', 0, -19);
    g.restore();
  }

  escala(g, w, h) {
    const s = this.vista.s, m = [1000, 500, 200, 100, 50, 20, 10, 5, 2].find(q => q * s <= 180) || 1, largo = m * s, x = w - 24 - largo, y = h - 24;
    g.fillStyle = 'rgba(10,12,20,.78)';
    g.fillRect(x - 12, y - 26, largo + 24, 38);
    g.fillStyle = '#ebe6d6';
    g.fillRect(x, y, largo, 3); g.fillRect(x, y - 5, 2, 8); g.fillRect(x + largo - 2, y - 5, 2, 8);
    g.font = '12px Roboto,Arial,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.fillText(`${m} m`, x + largo / 2, y - 8);
  }
}
