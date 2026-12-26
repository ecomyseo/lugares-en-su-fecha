// Lo que alimenta a luz.glsl.js: sondas, cielo y su prefiltrado, mapas de sombra guardados y reflejo plano del agua.
import * as THREE from 'three';
import {comunes, MAX_REJILLAS} from './luz.glsl.js';
import {Conjunto} from './escena.js';

// Sin luz.json (aún no horneado) se usa este cielo de andar por casa para que se pueda trabajar.
const PROVISIONAL = {sol: {dir: [-0.6124, -0.6546, 0.4431], color: [5.2, 4.3, 3.2]}, exposicion: 1, niebla: {color: [0.5, 0.6, 0.75], densidad: 0.0002, altura: 200}};

export function ponerSondas(datos) {
	const l = datos.luz || PROVISIONAL;
	const [x, y, z] = l.sol.dir;
	comunes.uDirSol.value.set(x, z, -y).normalize();
	comunes.uLuzSol.value.fromArray(l.sol.color);
	comunes.uNiebla.value.set(...l.niebla.color, l.niebla.densidad);
	comunes.uNieblaAltura.value = l.niebla.altura || 1e5;

	let rejillas = datos.rejillas.slice(0, MAX_REJILLAS);
	if (!rejillas.length) {
		const h = THREE.DataUtils.toHalfFloat, ab = new Uint16Array(3 * 8 * 4);
		const arriba = [1.1, 1.35, 1.85], abajo = [0.5, 0.42, 0.28];
		for (let i = 0; i < ab.length; i += 4) {
			const k = i / 32 | 0;
			ab.set([h((arriba[k] + abajo[k]) / 2), 0, 0, h((arriba[k] - abajo[k]) / 2)], i);
		}
		rejillas = [{origen: [-1, -1, -1], paso: [2, 2, 2], n: [2, 2, 2], datos: ab}];
	}
	const ancho = Math.max(...rejillas.map(r => r.n[0])), alto = Math.max(...rejillas.map(r => r.n[1]));
	const fondo = rejillas.reduce((s, r) => s + r.n[2], 0);
	const media = new Uint32Array(ancho * alto * fondo), dir = new Uint8Array(ancho * alto * fondo * 4).fill(128);
	const F = THREE.DataUtils.fromHalfFloat, Y = [0.2126, 0.7152, 0.0722], u8 = v => Math.max(0, Math.min(255, Math.round(v * 127.5 + 127.5)));
	let capa = 0;
	rejillas.forEach((r, i) => {
		const [nx, ny, nz] = r.n, salto = nx * ny * nz * 4;
		if (r.datos.length !== salto * 3) throw new Error(`Sondas ${r.f}: ${r.datos.length} valores, se esperaban ${salto * 3}`);
		for (let k = 0, o = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let x = 0; x < nx; x++, o += 4) {
			const e = ((capa + k) * alto + j) * ancho + x, a = [0, 0, 0], b = [0, 0, 0], z = [0, 0, 0];
			let l = 0;
			for (let q = 0; q < 3; q++) {
				a[q] = Math.max(F(r.datos[o + q * salto]), 1e-6);
				l += Y[q] * a[q];
				for (let v = 0; v < 3; v++) b[v] += Y[q] * F(r.datos[o + q * salto + 1 + v]);
				z[q] = F(r.datos[o + q * salto + 3]) / a[q];
			}
			media[e] = rgb9e5(a);
			dir.set([u8(b[0] / l), u8(b[1] / l), u8(b[2] / l), u8((z[0] - z[2]) / 2)], e * 4);
		}
		comunes.uRejOrigen.value[i].fromArray(r.origen);
		comunes.uRejPaso.value[i].fromArray(r.paso);
		comunes.uRejDim.value[i].fromArray(r.n);
		comunes.uRejZ.value.setComponent(i, capa);
		capa += nz;
	});
	const volumen = (d, formato, tipo) => {
		const t = new THREE.Data3DTexture(d, ancho, alto, fondo);
		t.format = formato;
		t.type = tipo;
		t.minFilter = t.magFilter = THREE.LinearFilter;
		t.unpackAlignment = 4;
		t.needsUpdate = true;
		return t;
	};
	comunes.uSondas.value = volumen(media, THREE.RGBFormat, THREE.UnsignedInt5999Type);
	comunes.uSondasDir.value = volumen(dir, THREE.RGBAFormat, THREE.UnsignedByteType);
	ponerMarco(l.marco);
	comunes.uRejN.value = rejillas.length;
	comunes.uRejTam.value.set(ancho, alto, fondo);
	return (l.exposicion ?? 1) * 1.45;                          // ajustada con las fotos de la época, con la curva de post.js
}

// tres canales con exponente común (RGB9E5): la mitad que en media precisión y se lee a velocidad completa
function rgb9e5([r, g, b]) {
	const m = Math.min(Math.max(r, g, b), 65408);
	let e = Math.max(-16, Math.floor(Math.log2(m))) + 16, d = 2 ** (e - 24);
	if (Math.round(m / d) > 511) d = 2 ** (++e - 24);
	const f = v => Math.max(0, Math.min(511, Math.round(v / d)));
	return (e << 27 | f(b) << 18 | f(g) << 9 | f(r)) >>> 0;
}

// Rejillas en ejes de calle: {origen: [x, y] relativo al centro, cos, sen, perfil: {origen: [s, t], paso, n: [ns, nt], datos: Float32 relativo al centro}}
let marco = null;
function ponerMarco(m) {
	marco = m?.perfil?.datos ? m : null;
	if (!marco) { comunes.uMarco.value.set(0, 0, 0, 0); return; }
	const {origen: [s0, t0], paso, n: [ns, nt], datos} = m.perfil;
	const t = new THREE.DataTexture(Uint16Array.from(datos, THREE.DataUtils.toHalfFloat), ns, nt, THREE.RedFormat, THREE.HalfFloatType);
	t.minFilter = t.magFilter = THREE.LinearFilter;
	t.needsUpdate = true;
	comunes.uMarco.value.set(m.origen[0], m.origen[1], m.cos, m.sen);
	comunes.uPerfil.value = t;
	comunes.uPerfilM.value.set(s0 - paso / 2, t0 - paso / 2, 1 / (ns * paso), 1 / (nt * paso));
}
/** Los ejes de la calle y la cota del suelo en su eje (relativa al centro); null si la zona no los lleva. */
export function calle() {
	if (!marco?.calle) return null;
	const {origen: [s0, t0], paso, n: [ns, nt], datos} = marco.perfil, j = Math.max(0, Math.min(nt - 1, Math.round(-t0 / paso)));
	return {marco, cota: s => datos[j * ns + Math.max(0, Math.min(ns - 1, Math.round((s - s0) / paso)))]};
}
function aRejilla([x, y, z]) {
	if (!marco) return [x, y, z];
	const {origen: [s0, t0], paso, n: [ns, nt], datos} = marco.perfil, dx = x - marco.origen[0], dy = y - marco.origen[1];
	const s = dx * marco.cos + dy * marco.sen, t = dy * marco.cos - dx * marco.sen, entre = (v, n) => Math.max(0, Math.min(n - 1, Math.round(v)));
	return [s, t, z - datos[entre((t - t0) / paso, nt) * ns + entre((s - s0) / paso, ns)]];
}

/** La luz indirecta media en el punto p (three, relativo a centro), leída de las sondas en la CPU; null fuera de las rejillas. */
export function ambiente(rejillas, p) {
	const q = aRejilla([p.x, -p.z, p.y]), h = THREE.DataUtils.fromHalfFloat;
	for (const r of rejillas) {
		const [nx, ny, nz] = r.n, i = q.map((v, k) => Math.round((v - r.origen[k]) / r.paso[k]));
		if (i.some((v, k) => v < 0 || v >= r.n[k])) continue;
		const o = ((i[2] * ny + i[1]) * nx + i[0]) * 4, t = nx * ny * nz * 4;
		return 0.2126 * h(r.datos[o]) + 0.7152 * h(r.datos[o + t]) + 0.0722 * h(r.datos[o + 2 * t]);
	}
	return null;
}

function degradado() {
	const d = new Float32Array(64 * 32 * 4);
	for (let j = 0; j < 32; j++) for (let i = 0; i < 64; i++) {
		const h = (j + 0.5) / 32 * 2 - 1, t = Math.sqrt(Math.max(h, 0));
		d.set(h < 0 ? [0.18, 0.15, 0.1, 1] : [0.75 - 0.55 * t, 0.85 - 0.45 * t, 1.0 - 0.15 * t, 1], (j * 64 + i) * 4);
	}
	const t = new THREE.DataTexture(d, 64, 32, THREE.RGBAFormat, THREE.FloatType);
	t.minFilter = t.magFilter = THREE.LinearFilter;
	t.needsUpdate = true;
	return t;
}

/** La cúpula del cielo (y su versión sin disco solar, prefiltrada en comunes.uCielo). */
export function crearCielo(renderer, hdr) {
	const material = new THREE.ShaderMaterial({
		uniforms: {uMapa: {value: hdr || degradado()}, uDirSol: comunes.uDirSol, uDisco: {value: 0}},
		vertexShader: `varying vec3 vDir;
void main() {
	vDir = position;
	gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.);
	gl_Position.z = gl_Position.w * 0.999999;
}`,
		fragmentShader: `uniform sampler2D uMapa;
uniform vec3 uDirSol;
uniform float uDisco;
varying vec3 vDir;
void main() {
	vec3 d = normalize(vDir);
	// centro de la imagen al norte (-Z), este a la derecha
	vec3 c = textureLod(uMapa, vec2(atan(d.x, -d.z) / 6.283185307 + 0.5, asin(clamp(d.y, -1., 1.)) / 3.141592654 + 0.5), 0.).rgb;
	c += uDisco * vec3(60., 52., 40.) * smoothstep(0.999986, 0.999991, dot(d, uDirSol));
	gl_FragColor = vec4(min(c, vec3(200.)), 1.);
}`,
		depthWrite: false, side: THREE.DoubleSide,
	});
	const cupula = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), material);
	cupula.frustumCulled = false;
	cupula.renderOrder = 1000;

	const escena = new THREE.Scene(), pmrem = new THREE.PMREMGenerator(renderer);
	escena.add(cupula);
	comunes.uCielo.value = pmrem.fromScene(escena, 0, 0.1, 100).texture;
	pmrem.dispose();
	escena.remove(cupula);
	material.uniforms.uDisco.value = 1;
	return cupula;
}

const TROZOS_X = 4, TROZOS_Y = 2;

function mapaSombra() {
	const RES = comunes.uSombraRes.value;
	const profundidad = new THREE.DepthTexture(RES, RES, THREE.UnsignedShortType);
	profundidad.compareFunction = THREE.LessEqualCompare;
	profundidad.minFilter = profundidad.magFilter = THREE.LinearFilter;
	// el color no se usa: un canal de 8 bits es lo mínimo que admite three
	return new THREE.WebGLRenderTarget(RES, RES, {format: THREE.RedFormat, depthTexture: profundidad});
}

export class Sombras {
	constructor(renderer, mundo) {
		this.renderer = renderer;
		this.mundo = mundo;
		const [lc, fc, lz, fz] = [120, 1200, 1100, 2400];
		comunes.uSombraM.value.set(lc, fc, lz, fz);
		this.cerca = {lado: lc, fondo: fc, conj: new Conjunto(mundo, 'sombra'), centro: new THREE.Vector3(Infinity, 0, 0), camara: new THREE.OrthographicCamera()};
		this.mapas = [mapaSombra(), mapaSombra()];
		this.zona = mapaSombra();
		this.frente = 0;
		this.trozo = -1;            // -1: no hay repintado en marcha
		this.nuevo = new THREE.Vector3();
		this.matriz = new THREE.Matrix4();
		this.frustum = new THREE.Frustum();
	}

	// coloca la cámara del sol sobre `centro`, ajustado a la rejilla de téxeles para que los bordes no bailen
	encuadrar(cam, centro, lado, fondo, matriz) {
		const sol = comunes.uDirSol.value;
		cam.position.copy(sol).multiplyScalar(fondo / 2);
		cam.lookAt(0, 0, 0);
		cam.updateMatrixWorld();
		const t = lado / comunes.uSombraRes.value, p = centro.clone().applyQuaternion(cam.quaternion.clone().invert());
		p.x = Math.round(p.x / t) * t;
		p.y = Math.round(p.y / t) * t;
		p.applyQuaternion(cam.quaternion);
		cam.position.copy(sol).multiplyScalar(fondo / 2).add(p);
		cam.left = cam.bottom = -lado / 2;
		cam.right = cam.top = lado / 2;
		cam.near = 0;
		cam.far = fondo;
		cam.updateProjectionMatrix();
		cam.updateMatrixWorld();
		matriz.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
	}

	pintarTrozo(destino, cam, conj, opciones, x, y, nx, ny) {
		const lado = opciones.lado, w = destino.width / nx, h = destino.height / ny;
		cam.left = -lado / 2 + x * lado / nx;
		cam.right = cam.left + lado / nx;
		cam.bottom = -lado / 2 + y * lado / ny;
		cam.top = cam.bottom + lado / ny;
		cam.updateProjectionMatrix();
		this.frustum.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
		conj.llenar({frustum: this.frustum, ojo: opciones.ojo, minimo: opciones.minimo});
		destino.viewport.set(x * w, y * h, w, h);
		destino.scissor.copy(destino.viewport);
		destino.scissorTest = true;
		this.renderer.setRenderTarget(destino);
		this.renderer.clear();
		this.renderer.render(conj.escena, cam);
	}

	/** El mapa de lejos (1.100 m), a trozos para no llenar de golpe las listas. Si la zona cabe en él se pinta una vez y no se toca más. */
	pintarZona(limite) {
		const [, , lado, fondo] = comunes.uSombraM.value.toArray(), c = comunes.centro.value;
		const lejos = Math.max(0, ...(limite || []).map(([x, y]) => Math.hypot(x - c.x, y - c.y)));
		const z = this.lejana = {lado, fondo, conj: new Conjunto(this.mundo, 'sombra'), centro: new THREE.Vector3(), camara: new THREE.OrthographicCamera(),
			matriz: new THREE.Matrix4(), trozo: 0, sigue: lejos > lado * 0.42, mapas: [this.zona]};
		if (z.sigue) z.mapas.push(mapaSombra());
		this.encuadrar(z.camara, z.centro, lado, fondo, z.matriz);
		while (this.trozoZona());
		if (!z.sigue) { z.conj.soltar(); z.conj = null; }
	}

	// Al cambiar la fecha, reutilizar los destinos y las listas de la zona.
	reorientar(ojo, progresivo = false) {
		const z = this.lejana;
		z.conj ||= new Conjunto(this.mundo, 'sombra');
		if (progresivo && z.mapas.length === 1) z.mapas.unshift(mapaSombra());
		if (z.sigue) z.centro.set(ojo.x, 0, ojo.z);
		this.encuadrar(z.camara, z.centro, z.lado, z.fondo, z.matriz);
		z.trozo = 0;
		this.cerca.centro.x = Infinity;
		this.trozo = -1;
		if (!progresivo) {
			while (this.trozoZona());
			this.actualizar(ojo, true);
		}
	}

	trozoZona() {
		const z = this.lejana, N = 4;
		this.pintarTrozo(z.mapas[0], z.camara, z.conj, {lado: z.lado, ojo: z.centro, minimo: 150}, z.trozo % N, z.trozo / N | 0, N, N);
		if (++z.trozo < N * N) return true;
		z.trozo = -1;
		comunes.uSombraZona.value = z.mapas[0].depthTexture;
		comunes.uMatZona.value.copy(z.matriz);
		z.mapas.reverse();
		return false;
	}

	/** En las zonas grandes, la sombra de lejos se vuelve a centrar en el jugador cuando se aparta 240 m. Devuelve si ha pintado. */
	seguirZona(ojo, entero) {
		const z = this.lejana;
		if (!z || (!z.sigue && z.trozo < 0)) return false;
		if (z.trozo < 0) {
			if (Math.hypot(ojo.x - z.centro.x, ojo.z - z.centro.z) <= 240) return false;
			z.centro.set(ojo.x, 0, ojo.z);
			this.encuadrar(z.camara, z.centro, z.lado, z.fondo, z.matriz);
			z.trozo = 0;
		}
		do if (!this.trozoZona()) break; while (entero);
		return true;
	}

	/** En cada fotograma: si el jugador se ha alejado 10 m, repinta el mapa de atrás a razón de un trozo por fotograma. */
	actualizar(ojo, entero) {
		const c = this.cerca;
		if (this.trozo < 0) {
			if (Math.hypot(ojo.x - c.centro.x, ojo.z - c.centro.z) <= 10) return this.seguirZona(ojo, entero);
			c.centro.copy(ojo);
			this.encuadrar(c.camara, c.centro, c.lado, c.fondo, this.matriz);
			this.trozo = 0;
			if (!comunes.uSombraCerca.value) entero = true;
			if (entero) this.seguirZona(ojo, true);
		}
		const destino = this.mapas[1 - this.frente];
		do {
			this.pintarTrozo(destino, c.camara, c.conj, {lado: c.lado, ojo: c.centro, minimo: 0},
				this.trozo % TROZOS_X, this.trozo / TROZOS_X | 0, TROZOS_X, TROZOS_Y);
			this.trozo++;
		} while (entero && this.trozo < TROZOS_X * TROZOS_Y);
		if (this.trozo === TROZOS_X * TROZOS_Y) {
			this.trozo = -1;
			this.frente = 1 - this.frente;
			comunes.uSombraCerca.value = destino.depthTexture;
			comunes.uMatCerca.value.copy(this.matriz);
		}
		return true;
	}
}

const _m = new THREE.Matrix4();

export class Reflejo {
	constructor(renderer, mundo, cupula, nitido = false) {
		this.renderer = renderer;
		this.aguas = mundo.lotes.filter(l => l.lamina);
		if (!this.aguas.length) return;
		this.conj = new Conjunto(mundo, 'reflejo');
		this.cupula = cupula.clone();
		this.conj.escena.add(this.cupula);
		this.camara = new THREE.PerspectiveCamera();
		this.camara.matrixAutoUpdate = false;
		// dos destinos: se pinta el de atrás en tres fotogramas (un tercio de las llamadas en cada uno) y luego se cambian
		const destino = () => new THREE.WebGLRenderTarget(...(nitido ? [1536, 864] : [512, 288]), {samples: nitido ? 4 : 0, type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat,
			generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter});
		this.destinos = [destino(), destino()];
		this.matrices = new THREE.Matrix4();
		this.frustum = new THREE.Frustum();
		this.parte = 0;
		this.lista = [];
		comunes.uReflejo.value = this.destinos[0].texture;
	}

	calidad(nitido) {
		if (!this.destinos || this.destinos[0].samples === (nitido ? 4 : 0)) return;
		for (const t of this.destinos) {
			t.samples = nitido ? 4 : 0;
			t.setSize(nitido ? 1536 : 512, nitido ? 864 : 288);
		}
		this.parte = 0;
		comunes.uHayReflejo.value = 0;
	}

	actualizar(camara, frustum, forzar) {
		if (!this.aguas.length) return;
		let agua = null, d = Infinity;
		for (const a of this.aguas) {
			const e = a.lamina.distanceToPoint(camara.position);
			if (e < d && e < 500 && frustum.intersectsBox(a.lamina)) { agua = a.lamina; d = e; }
		}
		if (!agua || camara.position.y <= agua.max.y) { comunes.uHayReflejo.value = 0; return; }
		const entero = forzar || !comunes.uHayReflejo.value;
		if (entero) this.parte = 0;
		if (this.parte === 0) this.preparar(camara, agua);
		const r = this.renderer, hasta = entero ? 3 : this.parte + 1;
		r.setRenderTarget(this.destinos[1]);
		if (this.parte === 0) r.clear();
		for (let i = 0; i < this.lista.length; i++) this.lista[i].visible = entero || i % 3 === this.parte;
		try {
			r.render(this.conj.escena, this.camara);
		} finally {
			// Restituir también los objetos externos al conjunto, como los surtidores.
			for (const objeto of this.lista) objeto.visible = true;
		}
		this.parte = hasta % 3;
		if (this.parte === 0) {
			this.destinos.reverse();
			comunes.uReflejo.value = this.destinos[0].texture;
			comunes.uMatReflejo.value.copy(this.matrices);
			comunes.uHayReflejo.value = 1;
		}
	}

	preparar(camara, agua) {
		const h = agua.max.y, v = this.camara;
		// la cámara especular respecto al plano y = h
		v.matrixWorld.makeScale(1, -1, 1).premultiply(_m.makeTranslation(0, 2 * h, 0)).multiply(camara.matrixWorld).multiply(_m.makeScale(1, -1, 1));
		v.matrixWorldInverse.copy(v.matrixWorld).invert();
		v.position.setFromMatrixPosition(v.matrixWorld);
		v.projectionMatrix.copy(camara.projectionMatrix);
		// recorte oblicuo: lo que está bajo el agua no se refleja (Lengyel)
		const plano = _plano.set(_n.set(0, 1, 0), -h).applyMatrix4(v.matrixWorldInverse);
		const c = _c.set(plano.normal.x, plano.normal.y, plano.normal.z, plano.constant);
		const p = v.projectionMatrix.elements;
		const q = _q.set((Math.sign(c.x) + p[8]) / p[0], (Math.sign(c.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]);
		c.multiplyScalar(2 / c.dot(q));
		p[2] = c.x;
		p[6] = c.y;
		p[10] = c.z + 1;
		p[14] = c.w;
		// al reflejar, arriba y abajo se cambian: la textura se lee con la misma matriz con la que se pintó
		this.matrices.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(v.projectionMatrix).multiply(v.matrixWorldInverse);
		this.frustum.setFromProjectionMatrix(_m.multiplyMatrices(camara.projectionMatrix, v.matrixWorldInverse));
		this.conj.llenar({frustum: this.frustum, ojo: camara.position, factor: 4, minimo: 170, lejos: 600, radioMin: 3});
		// el cielo va en la primera parte
		this.lista = this.conj.escena.children.filter(o => o.visible && o !== this.cupula);
		this.lista.unshift(this.cupula);
	}
}

const _plano = new THREE.Plane(), _n = new THREE.Vector3(), _c = new THREE.Vector4(), _q = new THREE.Vector4();
