// Dónde está cada astro en el cielo de un sitio y un momento. Sin three ni DOM: se prueba con node (pruebas/astros.mjs).
// Fórmulas de Jean Meeus, «Astronomical Algorithms» (2.ª ed.); planetas, elementos medios del JPL (Standish, 1800-2050).
// Precisión en 1980: estrellas, un segundo de arco; Sol, 0,01°; Luna, 0,02°; planetas, 0,1°. La refracción manda más que todo eso cerca del horizonte.
// Ángulos en grados; acimut desde el norte verdadero hacia el este.
const R = Math.PI / 180, {sin, cos, tan, atan2, asin, sqrt, floor} = Math;
const vuelta = a => ((a % 360) + 360) % 360;
const EPS0 = 23.4392911;                                              // oblicuidad en J2000

export const diaJuliano = ms => ms / 86400000 + 2440587.5;            // de milisegundos UTC
const DELTA_T = 52.2 / 86400;                                         // tiempo dinámico menos universal, a comienzos de 1982
const siglos = jd => (jd - 2451545) / 36525;

const aVector = (ar, dec) => [cos(dec * R) * cos(ar * R), cos(dec * R) * sin(ar * R), sin(dec * R)];
const deVector = ([x, y, z]) => ({ar: vuelta(atan2(y, x) / R), dec: atan2(z, Math.hypot(x, y)) / R});
const girarX = ([x, y, z], a) => { const s = sin(a * R), c = cos(a * R); return [x, c * y - s * z, s * y + c * z]; };       // eclípticas a ecuatoriales
const girarZ = ([x, y, z], a) => { const s = sin(a * R), c = cos(a * R); return [c * x - s * y, s * x + c * y, z]; };
const girarY = ([x, y, z], a) => { const s = sin(a * R), c = cos(a * R); return [c * x - s * z, y, s * x + c * z]; };

function nutacion(T) {
	const om = 125.04452 - 1934.136261 * T, L = 280.4665 + 36000.7698 * T, l = 218.3165 + 481267.8813 * T;
	return {
		dpsi: (-17.20 * sin(om * R) - 1.32 * sin(2 * L * R) - 0.23 * sin(2 * l * R) + 0.21 * sin(2 * om * R)) / 3600,
		deps: (9.20 * cos(om * R) + 0.57 * cos(2 * L * R) + 0.10 * cos(2 * l * R) - 0.09 * cos(2 * om * R)) / 3600,
		eps: EPS0 - (46.8150 * T + 0.00059 * T * T - 0.001813 * T * T * T) / 3600,
	};
}

/** Hora sidérea aparente en Greenwich, en grados (jd en tiempo universal). */
export function sideral(jd) {
	const T = siglos(jd), {dpsi, eps, deps} = nutacion(T);
	return vuelta(280.46061837 + 360.98564736629 * (jd - 2451545) + 0.000387933 * T * T - T * T * T / 38710000 + dpsi * cos((eps + deps) * R));
}

// de ejes medios J2000 a ejes medios de la fecha
function precesar(v, T) {
	const zeta = (2306.2181 * T + 0.30188 * T * T + 0.017998 * T ** 3) / 3600, z = (2306.2181 * T + 1.09468 * T * T + 0.018203 * T ** 3) / 3600;
	const theta = (2004.3109 * T - 0.42665 * T * T - 0.041833 * T ** 3) / 3600;
	return girarZ(girarY(girarZ(v, zeta), theta), z);
}
// de ejes medios de la fecha a verdaderos
function nutar(v, {dpsi, deps, eps}) { return girarX(girarZ(girarX(v, -eps), dpsi), eps + deps); }

function solar(T) {
	const L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T, M = 357.52911 + 35999.05029 * T - 0.0001537 * T * T, e = 0.016708634 - 0.000042037 * T;
	const C = (1.914602 - 0.004817 * T) * sin(M * R) + (0.019993 - 0.000101 * T) * sin(2 * M * R) + 0.000289 * sin(3 * M * R);
	return {lon: L0 + C, M, e, r: 1.000001018 * (1 - e * e) / (1 + e * cos((M + C) * R)), peri: 102.93735 + 1.71946 * T + 0.00046 * T * T};
}

/** Posición aparente de una estrella: {ar, dec} en J2000, {par, pdec} movimiento propio en mas/año (el de ar, ya por el coseno). */
export function estrella({ar, dec, par = 0, pdec = 0}, jd) {
	const T = siglos(jd + DELTA_T), a = T * 100, n = nutacion(T);
	let v = precesar(aVector(ar + par * a / 3.6e6 / cos(dec * R), dec + pdec * a / 3.6e6), T);
	// aberración anual: la velocidad de la Tierra (20,5") se suma a la dirección de la estrella
	const s = solar(T), k = 20.49552 / 3600 * R;
	const u = girarX([k * (sin(s.lon * R) - s.e * sin(s.peri * R)), -k * (cos(s.lon * R) - s.e * cos(s.peri * R)), 0], n.eps);
	v = v.map((q, i) => q + u[i]);
	return deVector(nutar(v, n));
}

export function sol(jd) {
	const T = siglos(jd + DELTA_T), s = solar(T), n = nutacion(T);
	return {...deVector(girarX(aVector(s.lon + n.dpsi - 0.00569, 0), n.eps + n.deps)), lon: vuelta(s.lon + n.dpsi - 0.00569), r: s.r};
}

// D, M, M', F, seno de la longitud (1e-6 grados), coseno de la distancia (1e-3 km)
const LUNA = [[0, 0, 1, 0, 6288774, -20905355], [2, 0, -1, 0, 1274027, -3699111], [2, 0, 0, 0, 658314, -2955968], [0, 0, 2, 0, 213618, -569925],
	[0, 1, 0, 0, -185116, 48888], [0, 0, 0, 2, -114332, -3149], [2, 0, -2, 0, 58793, 246158], [2, -1, -1, 0, 57066, -152138], [2, 0, 1, 0, 53322, -170733],
	[2, -1, 0, 0, 45758, -204586], [0, 1, -1, 0, -40923, -129620], [1, 0, 0, 0, -34720, 108743], [0, 1, 1, 0, -30383, 104755], [2, 0, 0, -2, 15327, 10321],
	[0, 0, 1, 2, -12528, 0], [0, 0, 1, -2, 10980, 79661], [4, 0, -1, 0, 10675, -34782], [0, 0, 3, 0, 10034, -23210], [4, 0, -2, 0, 8548, -21636],
	[2, 1, -1, 0, -7888, 24208], [2, 1, 0, 0, -6766, 30824], [1, 0, -1, 0, -5163, -8379], [1, 1, 0, 0, 4987, -16675], [2, -1, 1, 0, 4036, -12831],
	[2, 0, 2, 0, 3994, -10445], [4, 0, 0, 0, 3861, -11650], [2, 0, -3, 0, 3665, 14403]];
const LUNA_B = [[0, 0, 0, 1, 5128122], [0, 0, 1, 1, 280602], [0, 0, 1, -1, 277693], [2, 0, 0, -1, 173237], [2, 0, -1, 1, 55413], [2, 0, -1, -1, 46271],
	[2, 0, 0, 1, 32573], [0, 0, 2, 1, 17198], [2, 0, 1, -1, 9266], [0, 0, 2, -1, 8822], [2, -1, 0, -1, 8216], [2, 0, -2, -1, 4324], [2, 0, 1, 1, 4200]];

/** La Luna vista desde el centro de la Tierra: {ar, dec, lon, lat, km}. */
export function luna(jd) {
	const T = siglos(jd + DELTA_T), n = nutacion(T);
	const L = 218.3164477 + 481267.88123421 * T - 0.0015786 * T * T, D = 297.8501921 + 445267.1114034 * T - 0.0018819 * T * T;
	const M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T * T, Mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T * T;
	const F = 93.2720950 + 483202.0175233 * T - 0.0036539 * T * T, E = 1 - 0.002516 * T - 0.0000074 * T * T;
	const A1 = 119.75 + 131.849 * T, A2 = 53.09 + 479264.29 * T, A3 = 313.45 + 481266.484 * T;
	let l = 3958 * sin(A1 * R) + 1962 * sin((L - F) * R) + 318 * sin(A2 * R), r = 0;
	let b = -2235 * sin(L * R) + 382 * sin(A3 * R) + 175 * sin((A1 - F) * R) + 175 * sin((A1 + F) * R) + 127 * sin((L - Mp) * R) - 115 * sin((L + Mp) * R);
	for (const [d, m, p, f, sl, cr] of LUNA) { const a = (d * D + m * M + p * Mp + f * F) * R, k = m ? E : 1; l += sl * k * sin(a); r += cr * k * cos(a); }
	for (const [d, m, p, f, sb] of LUNA_B) b += sb * (m ? E : 1) * sin((d * D + m * M + p * Mp + f * F) * R);
	const lon = vuelta(L + l / 1e6), lat = b / 1e6;
	return {...deVector(girarX(aVector(lon + n.dpsi, lat), n.eps + n.deps)), lon, lat, km: 385000.56 + r / 1000};
}

// a, e, i, L, longitud del perihelio y nodo, con su cambio por siglo (J2000)
const PLANETAS = {
	Mercurio: [[0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593], [0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081]],
	Venus: [[0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255], [0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418]],
	Tierra: [[1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0], [0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0]],
	Marte: [[1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891], [0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343]],
	Júpiter: [[5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909], [-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106]],
	Saturno: [[9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448], [-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794]],
};
function helio(nombre, T) {
	const [a, e, i, L, w, O] = PLANETAS[nombre][0].map((v, k) => v + PLANETAS[nombre][1][k] * T), M = vuelta(L - w) * R;
	let E = M;
	for (let k = 0; k < 12; k++) E -= (E - e * sin(E) - M) / (1 - e * cos(E));
	let v = [a * (cos(E) - e), a * sqrt(1 - e * e) * sin(E), 0];
	v = girarZ(girarX(girarZ(v, w - O), i), O);
	return v;                                                          // eclípticas J2000, unidades astronómicas
}
// magnitud a 1 ua del Sol y de la Tierra, y cuánto pierde con la fase
const MAG = {Mercurio: f => -0.42 + 0.0380 * f - 0.000273 * f * f + 0.000002 * f ** 3, Venus: f => -4.40 + 0.0009 * f + 0.000239 * f * f - 0.00000065 * f ** 3,
	Marte: f => -1.52 + 0.016 * f, Júpiter: f => -9.40 + 0.005 * f, Saturno: () => -8.88 + 0.45};

export function planeta(nombre, jd) {
	const T = siglos(jd + DELTA_T), tierra = helio('Tierra', T);
	let p = helio(nombre, T), g = p.map((v, k) => v - tierra[k]), d = Math.hypot(...g);
	p = helio(nombre, T - d * 0.0057755183 / 36525);                    // la luz tarda en llegar
	g = p.map((v, k) => v - tierra[k]);
	d = Math.hypot(...g);
	const r = Math.hypot(...p), s = Math.hypot(...tierra), fase = Math.acos(Math.max(-1, Math.min(1, (r * r + d * d - s * s) / (2 * r * d)))) / R;
	return {...deVector(nutar(precesar(girarX(g, EPS0), T), nutacion(T))), d, fase, v: MAG[nombre](fase) + 5 * Math.log10(r * d)};
}

/** De (ar, dec) aparentes a {az, alt} verdaderos, sin refracción. sitio: {lat, lon} con el este positivo. */
export function horizonte({ar, dec}, jd, {lat, lon}) {
	const H = (sideral(jd) + lon - ar) * R, d = dec * R, f = lat * R;
	return {az: vuelta(atan2(-sin(H) * cos(d), sin(d) * cos(f) - cos(d) * cos(H) * sin(f)) / R), alt: asin(sin(f) * sin(d) + cos(f) * cos(d) * cos(H)) / R};
}

/** Lo que la atmósfera sube a un astro que está de verdad a `alt` grados (Saemundsson). */
export const refraccion = alt => alt < -1.5 ? 0 : 1.02 / 60 / tan((alt + 10.3 / (alt + 5.11)) * R);

/** Masas de aire que atraviesa la luz (Kasten y Young): 1 en el cenit, unas 38 en el horizonte. */
export const masaAire = alt => alt < -1 ? 40 : 1 / (sin(Math.max(alt, 0) * R) + 0.50572 * (Math.max(alt, 0) + 6.07995) ** -1.6364);

/** La Luna como se ve desde el sitio: baja hasta 1° por no estar en el centro de la Tierra. Con fase (0 nueva, 1 llena) y radio aparente. */
export function lunaVista(jd, sitio) {
	const l = luna(jd), h = horizonte(l, jd, sitio), pi = asin(6378.14 / l.km) / R, s = sol(jd);
	const alt = h.alt - atan2(sin(pi * R) * cos(h.alt * R), 1 - sin(pi * R) * sin(h.alt * R)) / R;
	const psi = Math.acos(Math.max(-1, Math.min(1, cos(l.lat * R) * cos((l.lon - s.lon) * R))));      // separación con el Sol
	const i = atan2(s.r * 149597870.7 * sin(psi), l.km - s.r * 149597870.7 * cos(psi));
	return {az: h.az, alt, km: l.km, radio: asin(1737.4 / l.km) / R, fase: (1 + cos(i)) / 2, angulo: i / R, crece: vuelta(l.lon - s.lon) < 180};
}

/** Los momentos (ms UTC) en que alt(ms) cruza `nivel` subiendo y bajando y en que es máxima, entre desde y hasta. */
export function pasos(alt, desde, hasta, nivel = 0) {
	const r = {sale: null, pone: null, culmina: null, max: -90}, P = 300000;
	const corte = (a, b, f) => { for (let k = 0; k < 24; k++) { const m = (a + b) / 2; if (f(m)) b = m; else a = m; } return (a + b) / 2; };
	let antes = alt(desde);
	for (let t = desde + P; t <= hasta; t += P) {
		const v = alt(t);
		if (antes < nivel && v >= nivel && r.sale === null) r.sale = corte(t - P, t, m => alt(m) >= nivel);
		if (antes >= nivel && v < nivel && r.pone === null) r.pone = corte(t - P, t, m => alt(m) < nivel);
		if (v > r.max) { r.max = v; r.culmina = t; }
		antes = v;
	}
	if (r.culmina !== null) { r.culmina = corte(r.culmina - P, r.culmina + P, m => alt(m + 1000) < alt(m - 1000)); r.max = alt(r.culmina); }
	return r;
}
