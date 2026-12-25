// node pruebas/astros.mjs   Comprueba astros.js con los ejemplos resueltos de Meeus y con sucesos publicados del invierno de 1981-82.
import {diaJuliano, sideral, estrella, sol, luna, planeta, horizonte, refraccion, lunaVista, pasos} from '../src/motor/astros.js';

let mal = 0;
const R = Math.PI / 180;
const dif = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
function igual(que, sale, espera, tolera) {
	const d = dif(sale, espera), bien = d <= tolera;
	if (!bien) mal++;
	console.log(`${bien ? 'bien' : 'MAL '}  ${que}: ${sale.toFixed(5)} (publicado ${espera.toFixed(5)}, difiere ${d.toFixed(5)})`);
}
const separacion = (a, b) => Math.acos(Math.sin(a.dec * R) * Math.sin(b.dec * R) + Math.cos(a.dec * R) * Math.cos(b.dec * R) * Math.cos((a.ar - b.ar) * R)) / R;
const T = 52.2 / 86400;                                              // los ejemplos en tiempo dinámico: se les quita lo que astros.js suma

igual('hora sidérea aparente, 10-4-1987 0 h (ej. 12.a)', sideral(2446895.5), (13 + 10 / 60 + 46.1351 / 3600) * 15, 0.0001);
const tp = estrella({ar: (2 + 44 / 60 + 11.986 / 3600) * 15, dec: 49 + 13 / 60 + 42.48 / 3600, par: 0.03425 * 15000 * Math.cos(49.2285 * R), pdec: -89.5}, 2462088.69 - T);
igual('theta de Perseo, ascensión recta (ej. 23.a)', tp.ar, (2 + 46 / 60 + 14.390 / 3600) * 15, 0.0005);
igual('theta de Perseo, declinación (ej. 23.a)', tp.dec, 49 + 21 / 60 + 7.45 / 3600, 0.0005);
const s = sol(2448908.5 - T);
igual('Sol, ascensión recta (ej. 25.a)', s.ar, 198.38083, 0.003);
igual('Sol, declinación (ej. 25.a)', s.dec, -7.78507, 0.003);
const l = luna(2448724.5 - T);
igual('Luna, longitud (ej. 47.a)', l.lon, 133.162655, 0.02);
igual('Luna, latitud (ej. 47.a)', l.lat, -3.229126, 0.02);
igual('Luna, distancia en miles de km (ej. 47.a)', l.km / 1000, 368.4097, 0.1);
const v = planeta('Venus', 2448976.5 - T);
igual('Venus, ascensión recta (ej. 33.a)', v.ar, 316.17291, 0.05);
igual('Venus, declinación (ej. 33.a)', v.dec, -18.88801, 0.05);
const h = horizonte({ar: 347.3193375, dec: -6.71989}, 2446896.30625, {lat: 38.9213889, lon: -77.0655556});
igual('acimut de Venus en Washington (ej. 13.b)', h.az, 68.0337 + 180, 0.001);
igual('altura de Venus en Washington (ej. 13.b)', h.alt, 15.1249, 0.001);
igual('refracción en el horizonte, en grados', refraccion(-0.5667), 0.5667, 0.03);

// sucesos publicados
const llena = diaJuliano(Date.UTC(1982, 0, 9, 19, 56)), nueva = diaJuliano(Date.UTC(1982, 0, 25, 4, 56));
igual('eclipse total de Luna, 9-1-1982 19:56 UT: longitud frente al Sol', luna(llena).lon - sol(llena).lon, 180, 0.15);
igual('luna nueva, 25-1-1982 4:56 UT: longitud frente al Sol', luna(nueva).lon - sol(nueva).lon, 0, 0.15);
const c = diaJuliano(Date.UTC(1981, 6, 24, 4));
igual('conjunción de Júpiter y Saturno, 24-7-1981: separación', separacion(planeta('Júpiter', c), planeta('Saturno', c)), 1.1, 0.15);
const inf = diaJuliano(Date.UTC(1982, 0, 21, 10));
igual('Venus en conjunción inferior, 21-1-1982: ascensión recta frente al Sol', planeta('Venus', inf).ar - sol(inf).ar, 0, 1.5);

// Sirio en Houston, contra la altura que da la geometría: 90 - latitud + declinación
const SIRIO = {ar: 101.287155, dec: -16.716116, par: -546.01, pdec: -1223.07}, HOUSTON = {lat: 29.7215907, lon: -95.3909695};
const alt = ms => { const jd = diaJuliano(ms); return horizonte(estrella(SIRIO, jd), jd, HOUSTON).alt; };
const noche = pasos(alt, Date.UTC(1982, 0, 15, 18), Date.UTC(1982, 0, 16, 18)), jd = diaJuliano(noche.culmina);
igual('Sirio al pasar por el sur: acimut', horizonte(estrella(SIRIO, jd), jd, HOUSTON).az, 180, 0.02);
igual('Sirio al pasar por el sur: altura', noche.max, 90 - HOUSTON.lat + estrella(SIRIO, jd).dec, 0.001);
const hora = ms => new Date(ms - 6 * 3600000).toISOString().slice(0, 16).replace('T', ' ');
for (const [a, m, d] of [[1981, 11, 1], [1981, 11, 21], [1982, 0, 1], [1982, 0, 15], [1982, 1, 1], [1982, 1, 14], [1982, 2, 1], [1982, 2, 20]]) {
	const p = pasos(alt, Date.UTC(a, m, d, 18), Date.UTC(a, m, d + 1, 18), -0.5667), L = lunaVista(diaJuliano(p.culmina), HOUSTON);
	console.log(`noche del ${d}-${m + 1}-${a}: sale ${hora(p.sale)}, al sur ${hora(p.culmina)} a ${p.max.toFixed(2)}°, se pone ${hora(p.pone)}; Luna al ${Math.round(L.fase * 100)} %, altura ${L.alt.toFixed(0)}°`);
}
console.log(mal ? `${mal} MAL` : 'todo bien');
process.exit(mal ? 1 : 0);
