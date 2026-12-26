// Lo que se ve encima del juego, igual que VHud.cpp: brújula, lugar, avisos, plano, ayuda, pausa, medidas y REC.
const PUNTOS = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'];
const LETRA = 'Roboto, "Segoe UI", Arial, sans-serif';

const CSS = `
.hud{position:fixed;inset:0;pointer-events:none;font-family:${LETRA};color:#ebe6d6;z-index:10;text-shadow:1.5px 1.5px 1px rgba(0,0,0,.8);user-select:none}
.hud [hidden]{display:none!important}
.hud .bru{position:absolute;left:50%;top:0;transform:translateX(-50%);z-index:3}
.hud .lugar{position:absolute;left:28px;bottom:26px;font-size:18px;opacity:.9}
.hud .aviso{position:absolute;left:28px;top:24px;font-size:16px;max-width:calc(50vw - 200px);line-height:1.5;transition:opacity .8s}
.hud .rec{position:absolute;right:28px;top:24px;font-size:15px;font-weight:700}
.hud .rec i{display:inline-block;width:11px;height:11px;border-radius:50%;background:#e8301c;margin-right:7px}
.hud .medidas{position:absolute;right:28px;top:56px;font:13px Consolas,monospace;background:rgba(0,0,0,.62);padding:8px 12px;white-space:pre}
.hud .mapa{position:absolute;left:50%;bottom:24px;transform:translateX(-50%);box-shadow:0 0 0 6px rgba(0,0,0,.75);z-index:1}
.hud .panel{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:rgba(10,10,8,.82);padding:22px 34px;font-size:15px;z-index:2;white-space:nowrap}
.hud .panel h2{margin:0 0 12px;font-size:19px;font-weight:500}
.hud .panel table{border-collapse:collapse}
.hud .panel td{padding:3px 0}
.hud .panel td:first-child{color:#ffc01a;padding-right:22px;font-weight:700}
.hud .panel p{margin:12px 0 0;opacity:.75;font-size:13px}
@media (max-height:760px){.hud .panel{top:calc(50% + 32px);padding:10px 28px;font-size:13px}.hud .panel h2{margin:0 0 6px;font-size:16px}.hud .panel td{padding:1px 0}}
.hud .panel{box-sizing:border-box;max-width:calc(100vw - 20px);max-height:calc(100vh - 82px);overflow:auto;pointer-events:auto}
@media (max-width:640px){.hud .panel{padding:12px;width:calc(100vw - 20px);white-space:normal;font-size:13px}.hud .panel td:first-child{padding-right:10px;width:32%}.hud .aviso{left:10px;top:76px;font-size:13px;max-width:calc(100vw - 195px)}.hud:has(.panel:not([hidden])) .aviso{display:none}}
`;

export const MANDOS = [
  ['Clic', 'mirar con el ratón'], ['W A S D o flechas', 'andar y subir o bajar escaleras'], ['Mayús', 'mantener para acelerar al correr'],
  ['G', 'alternar físicas y paseo sencillo'], ['Espacio', 'saltar con físicas o subir en vuelo'],
  ['Q', 'cielo, calendario y hora local'],
  ['F', 'volar o volver a andar'], ['C', 'bajar volando (rueda: velocidad)'], ['1 a 9', 'saltar a las vistas'], ['M', 'plano'],
  ['J · K · L · Ñ', 'ahorro · normal · fluido · máxima nativa'], ['U', 'FSR 1 en calidad ultra'], ['X', 'callar o poner el sonido'], ['F9', 'grabar vídeo'], ['F3', 'medidas del motor'],
  ['E', 'subir al tren o bajar, donde lo haya'], ['V', 'foto aérea del sitio y dónde estás'], ['Tab', 'soltar el ratón'], ['P o Esc', 'pausa'], ['H', 'esta ayuda'],
];

export class Hud {
  constructor(padre = document.body) {
    const e = (clase, tipo = 'div', oculto = false) => {
      const n = document.createElement(tipo);
      n.className = clase;
      n.hidden = oculto;
      this.raiz.appendChild(n);
      return n;
    };
    const estilo = document.createElement('style');
    estilo.textContent = CSS;
    document.head.appendChild(estilo);
    this.raiz = document.createElement('div');
    this.raiz.className = 'hud';
    padre.appendChild(this.raiz);
    this.bru = e('bru', 'canvas');
    this.lugar = e('lugar');
    this.aviso = e('aviso');
    this.rec = e('rec', 'div', true);
    this.rec.innerHTML = '<i></i>REC <span></span>';
    this.medidas = e('medidas', 'div', true);
    this.mapa = e('mapa', 'canvas', true);
    this.ayuda = e('panel', 'div', true);
    this.ayuda.innerHTML = '<h2>Mandos</h2><table>' + MANDOS.map(([t, q]) => `<tr><td>${t}</td><td>${q}</td></tr>`).join('') + '</table>';
    this.pausa = e('panel', 'div', true);
    this.pausa.innerHTML = '<h2>En pausa</h2>Haz clic para seguir<p>H enseña los mandos</p>';
    this.rumbo = null;
    addEventListener('resize', () => { const r = this.rumbo; this.rumbo = null; if (r !== null) this.brujula(r); });
  }

  brujula(grados) {
    grados = ((grados % 360) + 360) % 360;
    if (this.rumbo !== null && Math.abs(grados - this.rumbo) < 0.1) return;
    this.rumbo = grados;
    const k = Math.max(0.65, innerHeight / 900), dpr = devicePixelRatio || 1;
    const ancho = 660 * k, alto = 50 * k, y = 10 * k, medio = ancho / 2, total = 92 * k;
    const c = this.bru;
    if (c.width !== Math.round(ancho * dpr) || c.height !== Math.round(total * dpr)) {
      c.width = Math.round(ancho * dpr); c.height = Math.round(total * dpr);
      c.style.width = ancho + 'px'; c.style.height = total + 'px';
    }
    const g = c.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, ancho, total);
    g.fillStyle = 'rgba(0,0,0,.62)';
    g.fillRect(0, y, ancho, alto);
    g.textAlign = 'center';
    g.textBaseline = 'top';
    g.shadowColor = 'rgba(0,0,0,.8)';
    g.shadowOffsetX = g.shadowOffsetY = 1.5;
    const vista = 75;
    for (let a = Math.ceil((grados - vista) / 5) * 5; a <= grados + vista; a += 5) {
      const d = (a - grados) / vista, x = medio + d * medio, alfa = Math.max(0, Math.min(1, (1 - Math.abs(d)) * 5)), n = ((a % 360) + 360) % 360;
      if (n % 45 === 0) {
        const cardinal = n % 90 === 0;
        g.fillStyle = n === 0 ? `rgba(255,120,95,${alfa})` : `rgba(255,255,255,${alfa * (cardinal ? 1 : 0.85)})`;
        g.font = `${cardinal ? 700 : 400} ${(cardinal ? 26 : 16) * k}px ${LETRA}`;
        g.fillText(PUNTOS[n / 45], x, y + (cardinal ? 8 : 16) * k);
      } else {
        const largo = n % 15 === 0;
        g.fillStyle = `rgba(255,255,255,${(largo ? 0.75 : 0.4) * alfa})`;
        g.fillRect(x, y + alto - (largo ? 15 : 10) * k, (largo ? 1.5 : 1) * k, (largo ? 11 : 6) * k);
      }
    }
    const r = 8 * k;
    g.fillStyle = '#ffc01a';
    g.beginPath();
    g.moveTo(medio - r, y - r * 0.6); g.lineTo(medio + r, y - r * 0.6); g.lineTo(medio, y + r * 0.8);
    g.fill();
    g.fillStyle = '#fff';
    g.font = `${17 * k}px ${LETRA}`;
    g.fillText(`${Math.round(grados) % 360}° ${PUNTOS[Math.round(grados / 45) % 8]}`, medio, y + alto + 4 * k);
  }

  decir(texto, segundos = 4) {
    this.aviso.textContent = texto;
    this.aviso.style.opacity = 1;
    clearTimeout(this.reloj);
    this.reloj = setTimeout(() => { this.aviso.style.opacity = 0; }, segundos * 1000);
  }

  nombrar(texto) { if (this.lugar.textContent !== texto) this.lugar.textContent = texto; }

  grabando(segundos) {
    this.rec.hidden = segundos === null;
    if (segundos !== null) this.rec.lastElementChild.textContent = `${Math.floor(segundos / 60)}:${String(Math.floor(segundos % 60)).padStart(2, '0')}`;
  }

  verMedidas(m) {
    const n = (v, d = 0) => Number.isFinite(v) ? v.toFixed(d).replace('.', ',') : '—';
    this.medidas.textContent = [
      `${n(m.fps)} fotogramas/s`, `CPU ${n(m.ms_cpu, 1)} ms`, `GPU ${n(m.ms_gpu, 1)} ms`, `${n(m.llamadas)} llamadas`,
      `${n(m.triangulos / 1e6, 2)} M triángulos`, `texturas ${n(m.mb_texturas)} MB`, `mallas ${n(m.mb_mallas)} MB`, `resolución ${n(m.escala * 100)} %`,
    ].join('\n');
  }

  // plano: {img, x0, y0, x1, y1} en coordenadas del juego; x, y la posición; rumbo en radianes
  // Plano apaisado, con la calle en horizontal: marco = {origen (esquina de arriba a la izquierda), cos y sen de su eje largo, ancho_m, alto_m}
  verMapaDeCalle(plano, x, y, rumbo, lugar, k, dpr) {
    const m = plano.marco, w = Math.min(innerWidth - 60, (innerHeight - 150 * k) * m.ancho_m / m.alto_m), h = w * m.alto_m / m.ancho_m, c = this.mapa, e = w / m.ancho_m;
    c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
    c.style.width = w + 'px'; c.style.height = h + 'px';
    const g = c.getContext('2d'), giro = Math.atan2(m.sen, m.cos);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.drawImage(plano.img, 0, 0, w, h);
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    const rotulo = (s, px, py, tam, color = '#1e1812') => {
      g.font = `700 ${tam * k}px ${LETRA}`;
      g.lineWidth = 4; g.strokeStyle = '#f5f0e2'; g.strokeText(s, px, py);
      g.fillStyle = color; g.fillText(s, px, py);
    };
    const donde = (u, v) => { const dx = u - m.origen[0], dy = v - m.origen[1]; return [(dx * m.cos + dy * m.sen) * e, (dx * m.sen - dy * m.cos) * e]; };
    for (const r of plano.rotulos || []) rotulo(r.n, ...donde(...r.p), 14);
    const flecha = (px, py, a, r, color) => {
      g.save(); g.translate(px, py); g.rotate(a); g.fillStyle = color; g.beginPath();
      g.moveTo(0, -r * 1.45 * k); g.lineTo(r * k, r * 0.95 * k); g.lineTo(-r * k, r * 0.95 * k); g.fill(); g.restore();
    };
    // en el papel, el rumbo se mide desde la perpendicular a la calle
    const nx = w - 26 * k, ny = 34 * k;
    flecha(nx, ny, giro, 9, '#d5271a');
    rotulo('N', nx - Math.sin(-giro) * 24 * k, ny - Math.cos(giro) * 24 * k, 16, '#d5271a');
    const [px, py] = donde(x, y).map((v, i) => Math.max(0, Math.min(i ? h : w, v)));
    flecha(px, py, rumbo + giro, 15, '#fff');
    flecha(px, py, rumbo + giro, 10, '#cc0502');
    g.textAlign = 'left';
    rotulo(lugar ? 'Estás aquí: ' + lugar : 'Estás aquí', 12, h - 20 * k, 15);
  }

  verMapa(plano, x, y, rumbo, lugar) {
    const k = Math.max(0.65, innerHeight / 900), dpr = devicePixelRatio || 1;
    if (plano?.marco) return this.verMapaDeCalle(plano, x, y, rumbo, lugar, k, dpr);
    const t = Math.min(innerHeight - 140 * k, innerWidth - 60), c = this.mapa;
    c.width = c.height = Math.round(t * dpr);
    c.style.width = c.style.height = t + 'px';
    const g = c.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = '#d6ceba';
    g.fillRect(0, 0, t, t);
    if (plano) g.drawImage(plano.img, 0, 0, t, t);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.lineJoin = 'round';
    const rotulo = (s, px, py, tam, color = '#1e1812', borde = '#f5f0e2') => {
      g.font = `700 ${tam * k}px ${LETRA}`;
      g.lineWidth = 4; g.strokeStyle = borde; g.strokeText(s, px, py);
      g.fillStyle = color; g.fillText(s, px, py);
    };
    const a = plano ? [(x - plano.x0) / (plano.x1 - plano.x0) * t, (plano.y1 - y) / (plano.y1 - plano.y0) * t] : [t / 2, t / 2];
    if (plano) for (const r of plano.rotulos || [])
      rotulo(r.n, (r.p[0] - plano.x0) / (plano.x1 - plano.x0) * t, (plano.y1 - r.p[1]) / (plano.y1 - plano.y0) * t, 14);
    rotulo('N', t / 2, 18 * k, 22, '#d5271a');
    rotulo('S', t / 2, t - 18 * k, 22);
    rotulo('O', 18 * k, t / 2, 22);
    rotulo('E', t - 18 * k, t / 2, 22);
    g.save();
    g.translate(Math.max(0, Math.min(t, a[0])), Math.max(0, Math.min(t, a[1])));
    g.rotate(rumbo);
    for (const [r, color] of [[15, '#fff'], [10, '#cc0502']]) {
      g.fillStyle = color;
      g.beginPath();
      g.moveTo(0, -r * 1.45 * k); g.lineTo(r * k, r * 0.95 * k); g.lineTo(-r * k, r * 0.95 * k);
      g.fill();
    }
    g.restore();
    g.textAlign = 'left';
    rotulo(lugar ? 'Estás aquí: ' + lugar : 'Estás aquí', 12, t - 20 * k, 15);
  }
}
