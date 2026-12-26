// Lo que anda por su cuenta: tranvías y coches sobre su recorrido (semáforos, paradas, distancia con el de delante), sus pasajeros, su sombra
// propia y sus vectores de movimiento para el suavizado temporal. Interfaz para otros que se muevan (peatones): pintor(), materialVelocidad().
// Datos: mundo.moviles (los pone fabrica.mjs con datos/trafico*.json). Sin ellos no hace ni cuesta nada.
import * as THREE from 'three';
import {comunes} from './luz.glsl.js';
import {chapa} from '../materiales/chapa.js';

const PASO = 1 / 60;                   // la marcha se calcula a paso fijo y se interpola: igual a 30 que a 60 fotogramas
const RES_SOMBRA = 1024, ALCANCE_SOMBRA = 60;
// m: hasta dónde el nivel 0 y el 1. El tranvía reducido pierde tabiques y bancos: el entero llega hasta donde ya no se nota
const LOD = {tranvia: [45, 110], coche: [22, 70], tren: [40, 110]};
const CICLO = 60;                      // semáforos: verde de la calle 0-28, ámbar -32, rojo -34, verde de la transversal -52, ámbar -56, rojo -60
const Y = new THREE.Vector3(0, 1, 0);
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _p = new THREE.Vector3();
const _m = new THREE.Matrix4(), _n = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3();
const _esfera = new THREE.Sphere(), _frustum = new THREE.Frustum(), _cero = new THREE.Matrix4();
const limitar = (v, a, b) => Math.max(a, Math.min(b, v));

/** Poligonal en ejes de three: punto y velocidad admisible en cada metro recorrido. */
class Recorrido {
	constructor(p, centro, cerrado = false) {
		if (cerrado) p = [...p, p[0]];
		this.cerrado = cerrado;
		const n = p.length, v = this.v = new Float32Array(n * 3), l = this.l = new Float32Array(n);
		for (let i = 0; i < n; i++) v.set([p[i][0] - centro[0], p[i][2] - centro[2], -(p[i][1] - centro[1])], i * 3);
		for (let i = 1; i < n; i++) l[i] = l[i - 1] + Math.hypot(v[i * 3] - v[i * 3 - 3], v[i * 3 + 1] - v[i * 3 - 2], v[i * 3 + 2] - v[i * 3 - 1]);
		this.largo = l[n - 1];
		// lo que se puede correr en cada metro según la curva (1,4 m/s² de lado)
		const m = Math.ceil(this.largo) + 1, c = this.curva = new Float32Array(m).fill(99);
		for (let i = 0; i < m; i++) {
			this.punto(i - 3, _a); this.punto(i, _b); this.punto(i + 3, _c);
			const ux = _b.x - _a.x, uz = _b.z - _a.z, vx = _c.x - _b.x, vz = _c.z - _b.z, lu = Math.hypot(ux, uz), lv = Math.hypot(vx, vz);
			if (lu < 0.5 || lv < 0.5) continue;
			const giro = Math.acos(limitar((ux * vx + uz * vz) / (lu * lv), -1, 1));
			if (giro > 0.08) c[i] = Math.max(2.6, Math.sqrt(1.4 * 3 / giro));
		}
	}

	punto(s, r) {
		const {l, v} = this;
		let a = 0, b = l.length - 1;
		if (this.cerrado) s = ((s % this.largo) + this.largo) % this.largo;
		s = limitar(s, 0, this.largo);
		while (b - a > 1) { const m = a + b >> 1; if (l[m] <= s) a = m; else b = m; }
		const k = (s - l[a]) / (l[b] - l[a] || 1), i = a * 3, j = b * 3;
		return r.set(v[i] + (v[j] - v[i]) * k, v[i + 1] + (v[j + 1] - v[i + 1]) * k, v[i + 2] + (v[j + 2] - v[i + 2]) * k);
	}
}

export class Moviles {
	constructor(motor) {
		this.motor = motor;
		this.escena = new THREE.Scene();          // lo que se ve
		this.escenaSombra = new THREE.Scene();
		this.escenaVelocidad = new THREE.Scene();
		this.pintores = [];
		this.vehiculos = [];
		this.cosas = [];                          // vehículos y pasajeros: lo que se pinta
		this.grupos = [];
		this.cruces = [];
		this.oyentes = [];
		this.t = 0;
		this.resto = 0;
		this.m = {ms: 0, llamadas: 0, triangulos: 0, vehiculos: 0, visibles: 0};
		this.uAhoraVP = {value: new THREE.Matrix4()};
		this.uAntesVP = {value: new THREE.Matrix4()};
		this.sombra = null;
		this.velocidad = null;
		this.caja = new THREE.Box3();
		this.obstaculos = [];
	}

	// ------------------------------------------------------------------ interfaz para otros
	al(f) { this.oyentes.push(f); }
	avisar(nombre, v) { for (const f of this.oyentes) f(nombre, v); }

	pintor(p) {
		this.pintores.push(p);
		if (p.vista) this.escena.add(p.vista);
		if (p.sombra) this.escenaSombra.add(p.sombra);
		if (p.velocidad) this.escenaVelocidad.add(p.velocidad);
		return p;
	}

	materialVelocidad({uniforms = {}, cuerpo, side = THREE.DoubleSide}) {
		return new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, side,
			uniforms: {...uniforms, uAhoraVP: this.uAhoraVP, uAntesVP: this.uAntesVP},
			vertexShader: `uniform mat4 uAhoraVP, uAntesVP;
out vec4 vAhora, vAntes;
out float vZ;
${cuerpo}
void main() {
	vec4 a, b;
	posiciones(a, b);
	vAhora = uAhoraVP * a;
	vAntes = uAntesVP * b;
	vec4 v = viewMatrix * a;
	vZ = -v.z;
	gl_Position = projectionMatrix * v;
}`,
			fragmentShader: `in vec4 vAhora, vAntes;
in float vZ;
out vec4 salida;
void main() { salida = vec4((vAntes.xy / vAntes.w - vAhora.xy / vAhora.w) * 0.5, vZ, 1.); }`});
	}

	semaforo(i) {
		const f = (this.t + i * 17) % CICLO;
		return f < 28 ? 'calle' : f < 32 ? 'ambar' : f < 34 ? 'rojo' : f < 52 ? 'transversal' : f < 56 ? 'ambar' : 'rojo';
	}

	libre(x, z, radio = 1) {
		return this.vehiculos.every(v => v.fuera > 0 || Math.hypot(v.pos.x - x, v.pos.z - z) > v.hl + radio);
	}

	// ------------------------------------------------------------------ montaje
	cargar(listas) {
		const datos = this.motor.mundo.moviles;
		if (!datos) return;
		const c = this.motor.mundo.centro, mallas = this.motor.mundo.mallas, pasajeros = datos.pasajeros || {};
		const {origen, u} = datos.marco || {origen: [0, 0], u: [1, 0]};
		const aCalle = p => { const x = p.x + c[0] - origen[0], y = -p.z + c[1] - origen[1]; return [x * u[0] + y * u[1], y * u[0] - x * u[1]]; };
		this.cruces = (datos.cruces || []).map(q => ({s: q.s, x: q.x - c[0], y: q.z - c[2], z: -(q.y - c[1])}));

		const poner = (def, tipo) => {
			const malla = mallas[def.malla];
			if (!malla) { console.warn('Móvil sin malla:', def.malla); return; }
			const r = new Recorrido(def.p, c), [x0, y0, z0, x1, y1] = malla.caja;
			const v = {tipo, def, malla: def.malla, r, hl: (x1 - x0) / 2, hw: (y1 - y0) / 2, radio: Math.hypot(x1 - x0, y1 - y0) / 2 + 1.5,
				s: 0, sAntes: 0, v: 0, a: 0, vmax: def.vel_max, espera: 0, parada: 0, campana: 0, cruces: [], reserva: -1, parado: 0, libre: 1e9,
				fundido: 0, fuera: 0, pos: new THREE.Vector3(), f: new THREE.Vector3(1, 0, 0), derecha: new THREE.Vector3(0, 0, 1),
				matriz: new THREE.Matrix4(), antes: new THREE.Matrix4(), nuevo: true, id: this.vehiculos.length};
			// por dónde atraviesa cada cruce: s del centro cuando el morro llega a la línea y cuando la cola sale
			this.cruces.forEach((q, i) => {
				let ent = null, eje, sale = null, ejeSale;
				for (let s = 0; s <= r.largo; s += 0.5) {
					r.punto(s, _p);
					const [cs, ct] = aCalle(_p), dentro = Math.abs(cs - q.s) < 8.5 && Math.abs(ct) < 10.5;
					if (!dentro && ent === null) continue;
					if (!dentro) break;
					r.punto(s + 1, _a).sub(_p);
					const enCalle = Math.abs(_a.x * u[0] - _a.z * u[1]) > Math.abs(_a.x * u[1] + _a.z * u[0]);
					if (ent === null) { ent = s; eje = enCalle; }
					sale = s; ejeSale = enCalle;
				}
				if (ent !== null) v.cruces.push({i, ent: ent - v.hl - 1, sal: sale + v.hl + 0.5, calle: eje, gira: eje !== ejeSale});
			});
			v.cruces.sort((a, b) => a.ent - b.ent);
			let s = limitar(def.s_inicio ?? v.hl, v.hl, r.largo - v.hl);
			for (let i = 0; i < 60; i++) {
				this.colocar(v, s);
				if (!this.vehiculos.some(o => o.pos.distanceTo(v.pos) < o.hl + v.hl + 3) && !v.cruces.some(q => s > q.ent && s < q.sal)) break;
				s = s + 12 > r.largo - v.hl ? v.hl : s + 12;
			}
			v.s = v.sAntes = s;
			// una parada que caiga metida en un cruce se hace antes de la línea
			v.paradas = (def.paradas || []).map(p => ({s: v.cruces.find(q => p.s > q.ent - 0.5 && p.s < q.sal)?.ent - 0.1 || p.s, t: p.t}));
			while (v.parada < v.paradas.length && v.paradas[v.parada].s <= s + 1) v.parada++;
			while (v.campana < (def.campana || []).length && def.campana[v.campana] <= s) v.campana++;
			v.v = tipo === 'coche' ? def.vel_max * 0.6 : 0;
			this.vehiculos.push(v);
		};
		this.trenes = (datos.trenes || []).map(d => this.tren(d, mallas, c)).filter(Boolean);
		for (const d of datos.tranvias || []) poner(d, 'tranvia');
		for (const d of datos.coches || []) poner(d, 'coche');

		for (const v of this.vehiculos) {
			this.cosas.push({malla: v.malla, v, local: null, matriz: v.matriz, antes: v.antes, radio: v.radio});
			for (const [malla, x, y, z, giro = 0, e = 1] of pasajeros[v.malla] || []) {
				const def = mallas[malla];
				if (!def) { console.warn('Pasajero sin malla:', malla); continue; }
				const local = new THREE.Matrix4().compose(_p.set(x, z, -y), _q.setFromAxisAngle(Y, giro * Math.PI / 180), _s.setScalar(e));
				this.cosas.push({malla, v, local, matriz: new THREE.Matrix4(), antes: new THREE.Matrix4(), radio: (def.radio || 1) * e});
			}
		}
		for (const nombre of new Set(this.cosas.map(o => o.malla))) this.grupo(nombre, mallas[nombre], this.cosas.filter(o => o.malla === nombre), listas);
		this.m.vehiculos = this.vehiculos.length;
		this.motor.escena.userData.moviles = this;
	}

	/** Un tren en su circuito cerrado: {puntos, coches: [{malla, atras, asientos}], velocidad, paradas: [{s, t}]}; `atras`, metros por detrás de la cabeza. */
	tren(d, mallas, c) {
		const r = new Recorrido(d.puntos, c, true), t = {def: d, r, s: d.s_inicio ?? 0, sAntes: 0, v: 0, espera: d.espera_inicial ?? 20, coches: [], hecha: -1};
		t.sAntes = t.s;
		for (const q of d.coches) {
			const malla = mallas[q.malla];
			if (!malla) { console.warn('Tren sin malla:', q.malla); continue; }
			const [x0, y0, , x1, y1] = malla.caja;
			const v = {tipo: 'tren', def: q, malla: q.malla, r, hl: (x1 - x0) / 2, hw: (y1 - y0) / 2, radio: Math.hypot(x1 - x0, y1 - y0) / 2 + 1.5, tren: t, s: 0, sAntes: 0, v: 0, cruces: [], paradas: [],
				fundido: 0, fuera: 0, pos: new THREE.Vector3(), f: new THREE.Vector3(1, 0, 0), derecha: new THREE.Vector3(0, 0, 1), matriz: new THREE.Matrix4(), antes: new THREE.Matrix4(), nuevo: true, id: this.vehiculos.length};
			v.s = v.sAntes = t.s - (q.atras || 0);
			this.colocar(v, v.s);
			this.vehiculos.push(v);
			t.coches.push(v);
		}
		return t.coches.length ? t : null;
	}

	pasoTren(t, h) {
		const L = t.r.largo, freno = 0.45, cab = t.coches[0], dist = s => ((s - t.s) % L + L) % L;
		t.sAntes = t.s;
		let tope = t.def.velocidad;
		for (let k = 0; k < 12; k += 3) tope = Math.min(tope, Math.sqrt(Math.min(99, t.r.curva[Math.floor((t.s + k) % L)] ?? 99) ** 2 + 2 * freno * k));
		let d = 1e9;
		if (t.espera > 0) {
			d = 0;
			if ((t.espera -= h) <= 0) this.avisar('silbato', cab);
		} else for (const [i, p] of (t.def.paradas || []).entries()) {
			const falta = dist(p.s);
			if (t.hecha === i) { if (falta > 30 && falta < L - 30) t.hecha = -1; continue; }
			if (falta < 0.25 || falta > L - 0.6) { t.hecha = i; t.espera = p.t; d = 0; } else d = Math.min(d, falta);
		}
		// nadie delante: quien anda por la vía hace parar al tren
		for (const q of this.obstaculos) for (let k = 1; k < 9; k += 1.2) {
			t.r.punto(t.s + cab.hl + k, _p);
			if (Math.abs(q[1] - _p.y) < 2 && Math.hypot(q[0] - _p.x, q[2] - _p.z) < q[3] + cab.hw) { d = Math.min(d, Math.max(0, k - 1.2)); break; }
		}
		const quiere = Math.min(tope, Math.sqrt(2 * freno * 0.8 * d));
		t.v = Math.max(0, t.v + limitar(quiere - t.v, -1.6 * h, 0.35 * h));
		if (d < 0.05) t.v = 0;
		t.s += Math.min(t.v * h, d);
		if (t.s >= L) { t.s -= L; t.sAntes -= L; }
		for (const v of t.coches) { v.sAntes = t.sAntes - (v.def.atras || 0); v.s = t.s - (v.def.atras || 0); v.v = t.v; }
	}

	/** Ha subido alguien: si está parado en la estación, sale en unos segundos. */
	salir(t) { if (t.espera > 3) t.espera = 3; }

	/** Coche de tren más próximo a un punto del mundo de three: {v, d} o null. */
	cocheCerca(p, hasta = 4) {
		let mejor = null;
		for (const t of this.trenes || []) for (const v of t.coches) {
			const d = v.pos.distanceTo(p);
			if (v.def.asientos?.length && d < hasta && (!mejor || d < mejor.d)) mejor = {v, d};
		}
		return mejor;
	}

	grupo(nombre, def, cosas, listas) {
		const n = cosas.length;
		cosas.forEach((o, i) => { o.chapa = chapa(new Float32Array(3), 0, nombre, i); });
		const lods = def.lods.map((l, k) => listas.primitivas(l.f, true, k > 1).map(p => {
			const malla = (material, escena, extra) => {
				const geo = new THREE.BufferGeometry();
				geo.setIndex(p.geo.index);
				for (const a in p.geo.attributes) geo.setAttribute(a, p.geo.attributes[a]);
				for (const [a, x] of Object.entries(extra || {})) geo.setAttribute(a, x);
				geo.boundingSphere = p.geo.boundingSphere;
				const o = new THREE.InstancedMesh(geo, material, n);
				o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
				o.boundingSphere = new THREE.Sphere();
				o.frustumCulled = false;
				o.matrixAutoUpdate = false;
				o.visible = false;
				escena.add(o);
				return o;
			};
			const fundido = new THREE.InstancedBufferAttribute(new Float32Array(n), 1).setUsage(THREE.DynamicDrawUsage);
			const pintura = p.ficha?.pintura ? new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage) : null;
			const prim = {local: p.local, vista: malla(p.material, this.escena, {aFundido: fundido, ...(pintura && {aPintura: pintura})}), fundido, pintura, sombra: null, velocidad: null, antes: null};
			if (p.sombra !== null) {                // lo translúcido ni da sombra ni escribe profundidad: no necesita movimiento
				prim.sombra = malla(p.sombra, this.escenaSombra);
				prim.antes = new THREE.InstancedBufferAttribute(new Float32Array(n * 16), 16).setUsage(THREE.DynamicDrawUsage);
				this.mVelocidad ||= this.materialVelocidad({cuerpo: `in mat4 aAntes;
void posiciones(out vec4 a, out vec4 b) {
	a = modelMatrix * instanceMatrix * vec4(position, 1.);
	b = modelMatrix * aAntes * vec4(position, 1.);
}`});
				prim.velocidad = malla(this.mVelocidad, this.escenaVelocidad, {aAntes: prim.antes});
			}
			return prim;
		}));
		this.grupos.push({cosas, lods, tri: def.lods.map(l => l.tri)});
	}

	// ------------------------------------------------------------------ marcha
	colocar(v, s) {
		const d = v.hl * 0.65;
		v.r.punto(s - d, _a);
		v.r.punto(s + d, _b);
		v.f.subVectors(_b, _a).normalize();
		v.derecha.crossVectors(v.f, Y).normalize();
		v.pos.addVectors(_a, _b).multiplyScalar(0.5);
		v.matriz.makeBasis(v.f, _c.crossVectors(v.derecha, v.f), v.derecha).setPosition(v.pos);
	}

	/** Metros libres por delante del morro, mirando dónde está cada cual. */
	mirar(v, hasta) {
		const cerca = this.vehiculos.filter(o => o !== v && !o.fuera && o.pos.distanceTo(v.pos) < hasta + v.hl + o.hl + 3);
		if (!cerca.length && !this.obstaculos.length) return 1e9;
		for (let d = 0.3; d <= hasta; d += 0.9) {
			v.r.punto(v.s + v.hl + d, _p);
			if (v.s + v.hl + d > v.r.largo) break;
			for (const o of cerca) {
				_c.subVectors(_p, o.pos);
				if (Math.abs(_c.y) < 4 && Math.abs(_c.dot(o.f)) < o.hl + 0.2 && Math.abs(_c.dot(o.derecha)) < o.hw + v.hw * 0.85) return d;
			}
			for (const q of this.obstaculos) if (Math.abs(q[1] - _p.y) < 2.5 && Math.hypot(q[0] - _p.x, q[2] - _p.z) < q[3] + v.hw) { v.porEl = q; return d; }
		}
		return 1e9;
	}

	paso(v, h) {
		if (v.tren) return;                      // lo lleva su tren
		v.sAntes = v.s;
		if (v.fuera > 0) return this.relevo(v, h);
		const tranvia = v.tipo === 'tranvia', acel = tranvia ? 0.9 : 1.7, freno = tranvia ? 1.1 : 1.8;
		let tope = v.vmax, d = 1e9;           // d: metros hasta donde hay que estar parado
		for (let k = 0; k < 30; k += 3) tope = Math.min(tope, Math.sqrt(v.r.curva[Math.min(v.r.curva.length - 1, v.s + k | 0)] ** 2 + 2 * freno * k));

		const p = v.paradas[v.parada];
		if (p) {
			const falta = p.s - v.s;
			if (v.espera > 0) {
				if ((v.espera -= h) <= 0) { v.parada++; if (tranvia) this.avisar('arranque', v); } else d = 0;
			} else if (falta < 0.35 && v.v < 0.3) { v.espera = p.t; d = 0; }
			else if (falta > -2) d = Math.min(d, Math.max(falta, 0));
		}
		for (const q of v.cruces) {
			if (v.s > q.sal) continue;
			if (v.s > q.ent + 0.4) continue;                       // ya dentro: se sale
			if (p && p.s <= q.ent + 0.5 && p.s > v.s - 2) break;      // antes hay una parada: el paso se pide al arrancar de ella
			const falta = q.ent - v.s, frena = v.v * v.v / (2 * freno) + 3;
			if (falta > frena + 6) break;
			const luz = this.semaforo(q.i), verde = luz === (q.calle ? 'calle' : 'transversal');
			const puede = falta < v.v * v.v / (2 * freno * 1.8);    // ya no puede parar sin clavar
			let pasa = verde || (puede && v.reserva === q.i);
			// nadie de la otra dirección dentro (quien gira entra solo), y sitio al otro lado
			if (pasa) pasa = this.vehiculos.every(o => o === v || o.fuera > 0 || !o.cruces.some(w => w.i === q.i && (o.s > w.ent + 0.4 && o.s < w.sal || o.reserva === q.i)
				&& (w.calle !== q.calle || w.gira || q.gira)));
			if (pasa && v.libre < q.sal - v.s + 2) pasa = false;
			if (pasa) v.reserva = q.i;
			else { if (v.reserva === q.i) v.reserva = -1; d = Math.min(d, Math.max(falta, 0)); }
			break;
		}
		if (v.reserva >= 0 && !v.cruces.some(w => w.i === v.reserva && v.s < w.sal)) v.reserva = -1;

		v.porEl = null;
		if ((this.tic + v.id) % 3 === 0 || v.libre < 12) v.libre = this.mirar(v, v.v * v.v / (2 * freno) + 14);
		else v.libre -= v.v * h;
		d = Math.min(d, Math.max(v.libre - (tranvia ? 2.5 : 1.8), 0));

		const quiere = Math.min(tope, Math.sqrt(2 * freno * 0.8 * d));
		const a = limitar((quiere - v.v) * 2.5, -4, acel);
		v.a += (a - v.a) * Math.min(1, h * (a < v.a ? 8 : 3));       // sin tirones
		v.v = Math.max(0, Math.min(v.v + v.a * h, d / h));
		if (d < 0.05) v.v = 0;
		v.s += Math.min(v.v * h, d);

		if (tranvia) {
			const c = v.def.campana;
			if (c && v.campana < c.length && v.s >= c[v.campana]) { v.campana++; this.avisar('campana', v); }
			if (!v.frenando && v.a < -0.5 && v.v > 1) { v.frenando = true; this.avisar('freno', v); }
			else if (v.a > 0 || v.v === 0) v.frenando = false;
		}
		v.parado = v.v < 0.05 ? v.parado + h : 0;
		if (v.porEl && v.parado > 2.5 && !tranvia && !v.pito) { v.pito = true; this.avisar('claxon', v); }
		if (v.v > 1) v.pito = false;
		if (v.parado > 90 && !v.enVista) v.fundido = 1;             // atascado donde nadie mira: se le releva

		if (v.fundido < 0) v.fundido = Math.min(0, v.fundido + h / 1.2);
		if (v.fundido > 0 || v.s > v.r.largo - v.hl - v.v * 1.3 - 0.5) {
			v.fundido += h / (v.enVista ? 1.2 : 0.05);
			if (v.fundido >= 1) { v.fuera = 3 + (v.id * 7) % 9; v.fundido = 1; v.reserva = -1; }
		}
	}

	relevo(v, h) {
		if ((v.fuera -= h) > 0) return;
		v.r.punto(v.hl, _p);
		if (this.vehiculos.some(o => o !== v && !o.fuera && o.pos.distanceTo(_p) < o.hl + v.hl + 8)) { v.fuera = 1; return; }
		v.fuera = 0;
		v.s = v.sAntes = v.hl;
		v.v = v.vmax * (v.tipo === 'coche' ? 0.7 : 0.4);
		v.a = 0; v.fundido = -1; v.parada = 0; v.campana = 0; v.espera = 0; v.parado = 0; v.libre = 1e9; v.nuevo = true;
		while (v.parada < v.paradas.length && v.paradas[v.parada].s <= v.s + 1) v.parada++;
	}

	// ------------------------------------------------------------------ cada fotograma
	actualizar(dt) {
		if (!this.vehiculos.length && !this.pintores.length) return;
		const t0 = performance.now(), camara = this.motor.camara;
		this.obstaculos.length = 0;
		this.obstaculos.push([camara.position.x, camara.position.y - 1.65, camara.position.z, 0.6]);
		for (const p of this.pintores) if (p.obstaculos) this.obstaculos.push(...p.obstaculos());
		this.resto += dt;
		for (this.tic ||= 0; this.resto >= PASO; this.resto -= PASO) {
			this.tic++;
			this.t += PASO;
			for (const v of this.vehiculos) this.paso(v, PASO);
		}
		// El motor recorta el paso a 0,1 s cuando el equipo va cargado; el tren, que se calcula en nada, sigue el reloj de verdad para no eternizarse.
		// Coches y tranvías no: se miran unos a otros y ponerse al día costaría más que el propio fotograma.
		this.restoTren = (this.restoTren || 0) + (this.trenes?.length && dt > 0 ? Math.max(dt, Math.min(1, this.motor.dtReal || 0)) : 0);
		for (; this.restoTren >= PASO; this.restoTren -= PASO) for (const t of this.trenes) this.pasoTren(t, PASO);
		const alfa = this.resto / PASO, alfaTren = this.restoTren / PASO;
		_frustum.setFromProjectionMatrix(_m.multiplyMatrices(camara.projectionMatrix, camara.matrixWorldInverse));
		for (const v of this.vehiculos) {
			// la matriz del fotograma anterior, para el movimiento en pantalla
			if (dt > 0) v.antes.copy(v.matriz);
			if (v.fuera > 0) continue;
			this.colocar(v, v.sAntes + (v.s - v.sAntes) * (v.tren ? alfaTren : alfa));
			// recién puesto, o imagen suelta con todo quieto: sin movimiento
			if (v.nuevo || dt === 0) { v.antes.copy(v.matriz); v.nuevo = false; }
			_esfera.center.copy(v.pos);
			_esfera.radius = v.radio;
			v.enVista = _frustum.intersectsSphere(_esfera);
		}
		for (const o of this.cosas) if (o.local && !o.v.fuera) {
			if (dt > 0) o.antes.copy(o.matriz);
			o.matriz.multiplyMatrices(o.v.matriz, o.local);
			if (dt === 0 || o.v.antes.equals(o.v.matriz)) o.antes.copy(o.matriz);
		}
		this.listar(camara.position);
		for (const p of this.pintores) p.actualizar?.(dt, camara, _frustum, this.caja);
		this.m.ms += (performance.now() - t0 - this.m.ms) * (this.m.ms ? 0.1 : 1);
	}

	listar(ojo) {
		let llamadas = 0, triangulos = 0, visibles = 0;
		this.caja.makeEmpty();
		for (const g of this.grupos) {
			const ultimo = g.lods.length - 1;
			for (const l of g.lods) for (const p of l) { p.nv = 0; p.ns = 0; p.nm = 0; }
			for (const o of g.cosas) {
				const v = o.v;
				if (v.fuera > 0) continue;
				_p.setFromMatrixPosition(o.matriz);
				const d = _p.distanceTo(ojo);
				_esfera.center.copy(_p);
				_esfera.radius = o.radio + 1;
				if (_frustum.intersectsSphere(_esfera)) {
					const [d0, d1] = LOD[v.tipo], k = Math.min(ultimo, d < d0 ? 0 : d < d1 ? 1 : 2);
					triangulos += g.tri[k];
					visibles++;
					for (const p of g.lods[k]) {
						_n.multiplyMatrices(o.matriz, p.local).toArray(p.vista.instanceMatrix.array, p.nv * 16);
						p.pintura?.array.set(o.chapa, p.nv * 3);
						p.fundido.array[p.nv++] = v.fundido;
						if (p.velocidad) {
							_n.toArray(p.velocidad.instanceMatrix.array, p.nm * 16);
							_n.multiplyMatrices(o.antes, p.local).toArray(p.antes.array, p.nm++ * 16);
						}
					}
				}
				if (d < ALCANCE_SOMBRA && Math.abs(v.fundido) < 0.5) {
					this.caja.expandByPoint(_a.copy(_p).subScalar(o.radio)).expandByPoint(_a.copy(_p).addScalar(o.radio));
					for (const p of g.lods[Math.min(v.tipo === 'tranvia' && d < 30 ? 0 : 1, ultimo)]) if (p.sombra) _n.multiplyMatrices(o.matriz, p.local).toArray(p.sombra.instanceMatrix.array, p.ns++ * 16);
				}
			}
			for (const l of g.lods) for (const p of l) {
				for (const [m, n] of [[p.vista, p.nv], [p.sombra, p.ns], [p.velocidad, p.nm]]) {
					if (!m) continue;
					m.count = n;
					m.visible = n > 0;
					if (!n) continue;
					llamadas++;
					m.instanceMatrix.needsUpdate = true;
				}
				if (p.nv) { p.fundido.needsUpdate = true; if (p.pintura) p.pintura.needsUpdate = true; }
				if (p.nm) p.antes.needsUpdate = true;
			}
		}
		this.m.llamadas = llamadas;
		this.m.triangulos = triangulos;
		this.m.visibles = visibles;
	}

	/** El mapa de sombra del sol de lo que se mueve cerca: pequeño y repintado en cada fotograma. */
	pintarSombra(renderer) {
		for (const p of this.pintores) if (p.sombra && p.caja) this.caja.union(p.caja);
		if (this.caja.isEmpty()) { comunes.uHayMov.value = 0; return; }
		if (!this.sombra) {
			const prof = new THREE.DepthTexture(RES_SOMBRA, RES_SOMBRA, THREE.UnsignedIntType);
			prof.compareFunction = THREE.LessEqualCompare;
			prof.minFilter = prof.magFilter = THREE.LinearFilter;
			this.sombra = new THREE.WebGLRenderTarget(RES_SOMBRA, RES_SOMBRA, {format: THREE.RedFormat, depthTexture: prof});
			this.luz = new THREE.OrthographicCamera();
		}
		const cam = this.luz, sol = comunes.uDirSol.value;
		cam.position.set(0, 0, 0);
		cam.lookAt(-sol.x, -sol.y, -sol.z);
		cam.updateMatrixWorld();
		// la caja de los que proyectan, vista desde el sol
		const {min, max} = this.caja, q = _q.copy(cam.quaternion).invert();
		let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
		for (let i = 0; i < 8; i++) {
			_a.set(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z).applyQuaternion(q);
			x0 = Math.min(x0, _a.x); x1 = Math.max(x1, _a.x); y0 = Math.min(y0, _a.y); y1 = Math.max(y1, _a.y); z0 = Math.min(z0, _a.z); z1 = Math.max(z1, _a.z);
		}
		const lado = limitar(Math.ceil(Math.max(x1 - x0, y1 - y0) / 8 + 0.5) * 8, 16, 72), t = lado / RES_SOMBRA;
		_a.set(Math.round((x0 + x1) / 2 / t) * t, Math.round((y0 + y1) / 2 / t) * t, z1 + 5).applyQuaternion(cam.quaternion);
		cam.position.copy(_a);
		cam.left = cam.bottom = -lado / 2;
		cam.right = cam.top = lado / 2;
		cam.near = 0;
		cam.far = z1 - z0 + 40;                    // la sombra llega al suelo que hay más allá de quien la da
		cam.updateProjectionMatrix();
		cam.updateMatrixWorld();
		comunes.uMatMov.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
		comunes.uMovM.value.set(lado, cam.far);
		comunes.uHayMov.value = 0;                 // mientras se pinta, que nadie la lea
		renderer.setRenderTarget(this.sombra);
		renderer.clear();
		renderer.render(this.escenaSombra, cam);
		comunes.uSombraMov.value = this.sombra.depthTexture;
		comunes.uHayMov.value = 1;
	}

	/** Cuánto se ha movido en pantalla cada punto de lo móvil (y a qué distancia está, para saber si es lo que se ve). */
	pintarVelocidad(renderer, post) {
		const hay = this.escenaVelocidad.children.some(o => o.visible);
		post.velocidad(null);
		if (!hay || post.nuevo) return;
		const {width: w, height: h} = post.escena;
		if (!this.velocidad) this.velocidad = new THREE.WebGLRenderTarget(w, h, {type: THREE.HalfFloatType, format: THREE.RGBAFormat,
			minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter});
		if (this.velocidad.width !== w || this.velocidad.height !== h) this.velocidad.setSize(w, h);
		this.uAhoraVP.value.copy(post.ahora);
		this.uAntesVP.value.copy(post.antes);
		const alfa = renderer.getClearAlpha();
		renderer.setClearAlpha(0);
		renderer.setRenderTarget(this.velocidad);
		renderer.clear();
		renderer.render(this.escenaVelocidad, this.motor.camara);
		renderer.setClearAlpha(alfa);
		post.velocidad(this.velocidad.texture);
	}
}
