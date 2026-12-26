// Salto entre dos fechas del mismo sitio (tecla O): cada fecha es un escenario entero, con las mismas coordenadas, y se llega al mismo punto mirando a lo mismo.
// Opcional: solo lo usa el juego que traiga zona.fechas = {aqui, otra, ruta}.
//
//   ponerFechas(motor, mandos, {aqui: '1981', otra: 'hoy', ruta: 'hoy/'});        ruta, relativa a la página
//
// La otra fecha se carga entera al pulsar; el sitio viaja en sessionStorage.
import { MANDOS } from './hud.js';
import { OJOS } from './paseo.js';

const CLAVE = 'salto_de_fecha';
const CSS = `.cambio-fecha{position:fixed;right:420px;top:96px;z-index:12;font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;color:#ebe6d6;user-select:none}
.cambio-fecha[hidden]{display:none!important}
.cambio-fecha button{font:inherit;color:inherit;background:rgba(10,12,20,.72);border:1px solid rgba(235,230,214,.28);border-radius:4px;padding:6px 11px;cursor:pointer}
.cambio-fecha.sola{right:24px}
.cambio{position:fixed;inset:0;z-index:99;display:grid;place-items:center;background:rgba(6,8,14,.86);color:#ebe6d6;font:26px/1.4 Roboto,"Segoe UI",Arial,sans-serif}
@media (max-height:760px){.cambio-fecha{top:78px;font-size:13px}}`;

export function ponerFechas(motor, mandos, { aqui, otra, ruta }) {
  const { paseo, colision } = mandos, c = motor.mundo.centro;
  const estilo = document.createElement('style'), caja = document.createElement('div'), boton = document.createElement('button');
  estilo.textContent = CSS;
  document.head.append(estilo);
  caja.className = document.querySelector('.anillos,.sirio') ? 'cambio-fecha' : 'cambio-fecha sola';
  boton.textContent = `Pasar a ${otra} (O)`;
  caja.append(boton);
  document.body.append(caja);

  let saltando = false;
  function saltar() {
    if (saltando) return;
    saltando = true;
    const [x, y, z] = paseo.ojos();
    sessionStorage.setItem(CLAVE, JSON.stringify({ x: x + c[0], y: y + c[1], z: z + c[2], rumbo: paseo.rumbo, cabeceo: paseo.cabeceo, volando: paseo.volando, fov: motor.camara.fov }));
    const aviso = document.createElement('div');
    aviso.className = 'cambio';
    aviso.textContent = `Pasando de ${aqui} a ${otra}…`;
    document.body.append(aviso);
    // un respiro para que el aviso llegue a pintarse antes de soltar la página
    setTimeout(() => { location.href = new URL(ruta, location.href.split(/[?#]/)[0]) + location.search; }, 60);
  }

  // al llegar de la otra fecha: el mismo sitio. A pie, sobre el suelo de aquí; si ahora es agua o un edificio, al piso más cercano
  function llegar() {
    const dato = sessionStorage.getItem(CLAVE);
    sessionStorage.removeItem(CLAVE);
    if (!dato) return false;
    const d = JSON.parse(dato);
    let { x, y, z } = d;
    if (!d.volando) {
      const s = colision.sitio(x - c[0], y - c[1], z - c[2] - OJOS + 1) || colision.cercano(x - c[0], y - c[1], z - c[2]);
      if (s) [x, y, z] = [s[0] + c[0], s[1] + c[1], s[2] + c[2] + OJOS];
    }
    const k = Math.cos(d.cabeceo);
    mandos.ir(x, y, z, x + Math.sin(d.rumbo) * k * 50, y + Math.cos(d.rumbo) * k * 50, z + Math.sin(d.cabeceo) * 50, d.fov);
    paseo.volando = d.volando;
    mandos.hud.decir(aqui === 'hoy' ? 'Así está hoy. O para volver' : `Estás en ${aqui}. O para ver cómo está hoy`, 6);
    return true;
  }

  boton.onclick = saltar;
  for (const t of ['click', 'mousedown', 'wheel']) caja.addEventListener(t, q => q.stopPropagation());
  addEventListener('keydown', q => {
    if (q.code !== 'KeyO' || q.repeat || mandos.atlas?.abierto || q.ctrlKey || q.metaKey || q.altKey) return;
    saltar();
    q.preventDefault();
  });
  // si el navegador devuelve la página guardada (botón Atrás), que se pueda volver a saltar
  addEventListener('pageshow', q => { if (q.persisted) { saltando = false; document.querySelector('.cambio')?.remove(); } });
  const fila = ['O', `pasar de ${aqui} a ${otra} sin moverte del sitio`], f = mandos.hud.ayuda.querySelector('table').insertRow();
  MANDOS.push(fila);
  for (const t of fila) f.insertCell().textContent = t;
  motor.alCada(() => { caja.hidden = !!mandos.atlas?.abierto || mandos.hud.raiz.hidden; });
  return { saltar, llego: llegar() };
}
