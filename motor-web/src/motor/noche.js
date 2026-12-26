// Cielo de noche exacto para un sitio y un momento: estrellas, planetas y Luna donde los pone astros.js, y el mundo alumbrado solo por ese cielo.
// No toca nada hasta que se enciende y al apagarla deja el día como estaba.
//   const noche = new Noche(motor, {lat, lon, desvio, estrellas: [{n, ar, dec, v, bv, par, pdec}], resplandor: {az, k}, sinHoja, sinGente});
//   noche.poner(ms);  noche.quitar();  noche.sirio -> {az, alt, vista}
import * as THREE from 'three';
import {comunes} from './luz.glsl.js';
import {diaJuliano, estrella, planeta, sol, horizonte, refraccion, masaAire, lunaVista} from './astros.js';

const R = Math.PI / 180, PLANETAS = ['Mercurio', 'Venus', 'Marte', 'Júpiter', 'Saturno'], COLOR_PLANETA = {Mercurio: 0.9, Venus: 0.8, Marte: 1.4, Júpiter: 0.8, Saturno: 1.0};
const EXTINCION = 0.24;                                               // magnitudes por masa de aire en una noche clara de invierno junto al mar

const VERTICE_CIELO = `varying vec3 vDir;
void main() {
	vDir = position;
	gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.);
	gl_Position.z = gl_Position.w * 0.999999;
}`;
const CIELO = `uniform vec3 uCenit, uHorizonte, uCrepusculo, uSol, uLuna, uLunaLuz, uCiudad;
uniform float uLunaRadio, uDisco;
uniform sampler2D uBoveda;
uniform vec2 uRotacion;
uniform vec3 uColorSol;
uniform float uDia, uTarde, uFuerza;
varying vec3 vDir;
void main() {
	vec3 d = normalize(vDir);
	float h = max(d.y, 0.);
	// resplandor de la ciudad: pegado al horizonte y más fuerte hacia el centro de Houston
	float lado = d.x * uCiudad.x - d.z * uCiudad.y;
	vec3 c = mix(uCenit, uHorizonte * (1. + uCiudad.z * max(lado, 0.)), exp(-h * 5.));
	c += uCrepusculo * exp(-h * 3.5) * (0.35 + 0.65 * pow(max(dot(normalize(d.xz + 1e-5), normalize(uSol.xz + 1e-5)), 0.), 2.));
	if (uDia > 0.) {
		// El mapa HDR sin disco gira para que el resplandor siga al Sol.
		vec2 eje = vec2(d.x, -d.z);
		vec2 giro = mat2(uRotacion.x, -uRotacion.y, uRotacion.y, uRotacion.x) * eje;
		vec2 uv = vec2(fract(atan(giro.x, giro.y) / 6.283185307 + .5), asin(clamp(d.y, -1., 1.)) / 3.141592654 + .5);
		vec3 cielo = textureLod(uBoveda, uv, 0.).rgb;
		float frente = max(dot(d, uSol), 0.);
		float ras = exp(-h * 4.);
		vec3 tarde = mix(vec3(.045,.085,.23), vec3(.46,.22,.11), ras);
		tarde += vec3(1.7,.58,.13) * pow(frente, 6.) * ras;
		tarde *= .84 + .16 * min(2., cielo.g);
		vec3 tono = mix(cielo, tarde, uTarde);
		tono += uColorSol * (.26 * pow(frente, 60.) + .88 * pow(frente, 820.)) * uFuerza;
		c = mix(c, tono, uDia);
		c += uDisco * uColorSol * 60. * uFuerza * smoothstep(.999986, .999991, frente);
	}
	float m = dot(d, uLuna), ang = acos(clamp(m, -1., 1.));
	c += uLunaLuz * (0.004 / (1. + ang * ang * 900.) + 0.0006 * exp(-ang * 3.));
	vec3 q = (d - uLuna * m) / uLunaRadio;
	float r2 = dot(q, q), borde = fwidth(r2);
	if (uDisco > 0.5 && uLuna.y > -.015 && m > 0. && r2 < 1. + borde) {
		vec3 n = normalize(q - uLuna * sqrt(max(1. - r2, 0.)));
		float luz = smoothstep(-0.02, 0.25, dot(n, uSol));
		c = mix(c, c * 0.6 + vec3(5., 4.8, 4.4) * luz, 1. - smoothstep(1. - borde, 1. + borde, r2));
	}
	gl_FragColor = vec4(c, 1.);
}`;

const VERTICE_ASTRO = `attribute vec4 aLuz;      // color ya atenuado y cuánto titila
uniform float uAlto, uTiempo, uGanancia;
varying vec3 vLuz;
varying float vLado, vNucleo;
float ola(float x) { return sin(x) * 0.5 + sin(x * 1.7 + 1.3) * 0.3 + sin(x * 2.9 + 4.1) * 0.2; }
void main() {
	float s = dot(position, vec3(311., 173., 97.)), t = uTiempo * 11.;
	// el aire mueve la luz: cerca del horizonte más, y cada color a su aire
	vec3 baila = vec3(ola(t + s), ola(t * 1.05 + s + 0.8), ola(t * 1.11 + s + 1.7));
	vLuz = aLuz.rgb * uGanancia * max(1. + aLuz.a * baila, 0.15);
	float f = max(vLuz.r, max(vLuz.g, vLuz.b)), k = uAlto / 900.;
	vNucleo = k * (0.85 + 0.75 * clamp(log2(1. + f) / 5., 0., 1.));   // radio del punto en píxeles: la deslumbrante se ve algo mayor
	vLado = clamp(k * 5. * sqrt(sqrt(f) * 4. + 1.), 6., 220.);
	gl_PointSize = vLado;
	gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.);
	gl_Position.z = gl_Position.w * 0.999999;
}`;
const ASTRO = `varying vec3 vLuz;
varying float vLado, vNucleo;
void main() {
	float r = length(gl_PointCoord - 0.5) * vLado, x = r / vNucleo;
	// punto nítido más el halo que hace el propio ojo
	float p = exp(-0.5 * x * x) + 0.035 * exp(-x * 0.55) + 0.003 / (1. + x * x * 0.05);
	p *= 1. - smoothstep(vLado * 0.38, vLado * 0.5, r);
	gl_FragColor = vec4(vLuz * p, 1.);
}`;

/** Color de una estrella por su índice B-V (temperatura de Ballesteros y cuerpo negro), con luminancia 1. */
function colorEstrella(bv) {
	const t = 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62)) / 100, c = new THREE.Color();
	const r = t <= 66 ? 255 : 329.7 * (t - 60) ** -0.1332, g = t <= 66 ? 99.47 * Math.log(t) - 161.12 : 288.12 * (t - 60) ** -0.0755, b = t >= 66 ? 255 : 138.52 * Math.log(t - 10) - 305.04;
	const v = q => Math.min(1, Math.max(0, q / 255));
	c.setRGB(v(r), v(g), v(b), THREE.SRGBColorSpace);
	return c.multiplyScalar(1 / (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b));
}

export class Noche {
	constructor(motor, {lat, lon, desvio = 0, estrellas, resplandor = {az: 25, k: 0.8}, sinHoja = null, sinHojaDesde = [], lejosPelado = null, sinGente = null}) {
		Object.assign(this, {motor, sitio: {lat, lon}, desvio, estrellas, sinHoja, sinHojaDesde, lejosPelado, sinGente, puesta: false, ms: null, sirio: null});
		const n = estrellas.length + PLANETAS.length, g = this.geo = new THREE.BufferGeometry();
		g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage));
		g.setAttribute('aLuz', new THREE.BufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage));
		this.colores = [...estrellas.map(e => e.bv ?? 0.5), ...PLANETAS.map(p => COLOR_PLANETA[p])].map(colorEstrella);
		const u = v => ({value: v}), V = () => u(new THREE.Vector3());
		this.mCielo = new THREE.ShaderMaterial({name: 'noche', vertexShader: VERTICE_CIELO, fragmentShader: CIELO, depthWrite: false, side: THREE.DoubleSide,
			uniforms: {uCenit: V(), uHorizonte: V(), uCrepusculo: V(), uSol: V(), uLuna: V(), uLunaLuz: V(), uCiudad: V(), uLunaRadio: u(0.0045), uDisco: u(1),
				uBoveda: u(motor.cupula.material.uniforms.uMapa.value), uRotacion: u(new THREE.Vector2(1,0)), uColorSol: V(), uDia: u(0), uTarde: u(0), uFuerza: u(0)}});
		const a = (resplandor.az - desvio) * R;
		this.mCielo.uniforms.uCiudad.value.set(Math.sin(a), Math.cos(a), resplandor.k);
		this.mAstros = new THREE.ShaderMaterial({name: 'astros', vertexShader: VERTICE_ASTRO, fragmentShader: ASTRO, transparent: true, depthWrite: false,
			blending: THREE.AdditiveBlending, uniforms: {uAlto: u(900), uTiempo: comunes.uTiempo, uGanancia: u(1.7)}});
		const puntos = () => { const p = new THREE.Points(g, this.mAstros); p.frustumCulled = false; p.renderOrder = 1001; p.visible = false; return p; };
		this.puntos = puntos();
		motor.escena.add(this.puntos);
		// los mismos en el espejo del agua
		this.espejo = motor.reflejo?.conj ? puntos() : null;
		if (this.espejo) motor.reflejo.conj.escena.add(this.espejo);
		this.luz = {cenit: 0.009, horizonte: 0.028, luna: 0.55, ambiente: 30};      // ajustes del revelado, a la vista
	}

	direccion({az, alt}, v = new THREE.Vector3()) {
		const a = (az - this.desvio) * R;
		return v.set(Math.sin(a) * Math.cos(alt * R), Math.sin(alt * R), -Math.cos(a) * Math.cos(alt * R));
	}

	/** Dónde se ve un astro (con la refracción puesta). */
	ver(eq, jd) {
		const h = horizonte(eq, jd, this.sitio);
		return {az: h.az, alt: h.alt + refraccion(h.alt), real: h.alt};
	}

	altura(e, ms) { const jd = diaJuliano(ms); return horizonte(estrella(e, jd), jd, this.sitio).alt; }
	alturaSol(ms) { const jd = diaJuliano(ms); return horizonte(sol(jd), jd, this.sitio).alt; }

	poner(ms) {
		const m = this.motor;
		const tardias = this.sinHojaDesde.map(([, d]) => ms >= d).join();             // las que pierden la hoja más tarde
		this.ms = ms;
		if (!this.puesta) this.encender();
		else if (tardias !== this.tardias) this.vestir(true);
		this.tardias = tardias;
		const jd = diaJuliano(ms), pos = this.geo.attributes.position, luz = this.geo.attributes.aLuz, v = new THREE.Vector3();
		const s = horizonte(sol(jd), jd, this.sitio), L = lunaVista(jd, this.sitio), u = this.mCielo.uniforms;
		L.vista = L.alt + refraccion(L.alt);

		// la luz del cielo: ciudad, crepúsculo (se apaga hasta los 18° bajo el horizonte) y Luna
		const crep = s.alt > -18 ? Math.min(1.2, 0.5 * 10 ** ((s.alt + 6) * 0.28)) : 0;
		const lunaFlujo = L.alt > -0.6 ? 10 ** (-0.4 * (0.026 * L.angulo + 4e-9 * L.angulo ** 4)) * 10 ** (-0.4 * EXTINCION * (masaAire(L.alt) - 1)) : 0;
		const k = this.luz, claro = lunaFlujo * 0.012 * Math.sqrt(Math.max(Math.sin(L.alt * R), 0));
		u.uCenit.value.set(0.55 * k.cenit + 0.55 * claro + crep * 0.10, 0.72 * k.cenit + 0.8 * claro + crep * 0.16, 1.15 * k.cenit + 1.35 * claro + crep * 0.34);
		u.uHorizonte.value.set(1.25 * k.horizonte + 0.6 * claro + crep * 0.2, 0.98 * k.horizonte + 0.8 * claro + crep * 0.24, 0.80 * k.horizonte + 1.2 * claro + crep * 0.36);
		u.uCrepusculo.value.set(1.3, 0.62, 0.28).multiplyScalar(crep);
		this.direccion(s, u.uSol.value);
		this.direccion({az: L.az, alt: L.vista}, u.uLuna.value);
		u.uLunaRadio.value = Math.sin(L.radio * R);
		u.uLunaLuz.value.set(1, 0.97, 0.9).multiplyScalar(lunaFlujo * 6);
		u.uDisco.value = L.alt > -1 ? 1 : 0;

		// estrellas y planetas
		const astros = [...this.estrellas.map(e => [estrella(e, jd), e.v]), ...PLANETAS.map(p => { const q = planeta(p, jd); return [q, q.v]; })];
		const fondo = u.uCenit.value.y / (0.72 * k.cenit);             // con más claridad de fondo se pierden las débiles, como a simple vista
		astros.forEach(([eq, mag], i) => {
			const h = this.ver(eq, jd), aire = masaAire(h.alt);
			this.direccion(h, v).multiplyScalar(10).toArray(pos.array, i * 3);
			const f = h.alt < -0.1 ? 0 : 2.6 * 10 ** (-0.4 * (mag + EXTINCION * (aire - 1))), c = this.colores[i], rojo = Math.min(aire - 1, 12) * 0.03;
			const titila = (i < this.estrellas.length ? 1 : 0.15) * Math.min(0.6, 0.09 * aire ** 0.9);      // los planetas casi no titilan
			const ve = f / (1 + 0.25 * (fondo - 1) * 0.05 / Math.max(f, 1e-3));
			luz.array.set([c.r * ve * (1 + rojo * 0.4), c.g * ve * (1 - rojo * 0.3), c.b * ve * Math.max(0.2, 1 - rojo), titila], i * 4);
			if (this.estrellas[i]?.n === 'Sirio') this.sirio = {...h, dir: v.clone().normalize(), eq};
		});
		pos.needsUpdate = luz.needsUpdate = true;
		this.luna = L;
		this.solAlt = s.alt;

		// el mundo: la luz indirecta del día, bajada a la de este cielo; de frente, la Luna
		const media = u.uCenit.value.y * 0.6 + u.uHorizonte.value.y * 0.4 + crep * 0.2;
		comunes.uSombraTono.value.set(0.25, this.dia.tono.y * Math.min(0.6, media * k.ambiente * 0.35));
		comunes.uLuzSol.value.set(1, 0.98, 0.95).multiplyScalar(lunaFlujo * k.luna);
		comunes.uNiebla.value.set(u.uHorizonte.value.x * 0.8, u.uHorizonte.value.y * 0.8, u.uHorizonte.value.z * 0.8, this.dia.niebla.w);
		let quiere = L.alt > 4 ? u.uLuna.value : v.set(0.3, 0.9, 0.3).normalize();
		if (this.calendario) quiere = this.luzDelDia(s, quiere);
		const repintando = this.enMarcha && (m.sombras.trozo >= 0 || m.sombras.lejana?.trozo >= 0);
		if (!repintando && comunes.uDirSol.value.angleTo(quiere) > (this.enMarcha ? .8 * R : this.calendario ? 1e-6 : 1.5 * R)) {
			comunes.uDirSol.value.copy(quiere);
			this.sombras();
		}
		// El cielo visible sigue al reloj. Filtrar los reflejos con menos frecuencia.
		if (!this.enMarcha || Math.abs(ms - this.ultimoEntorno) >= 180000) {
			this.entorno();
			this.ultimoEntorno = ms;
		}
		this.mAstros.uniforms.uAlto.value = m.renderer.domElement.height * m.escala;
		if (!this.enMarcha) m.ojo.x = Infinity;
	}

	luzDelDia(s, noche) {
		const u = this.mCielo.uniforms, d = this.dia;
		const suave = (a,b) => THREE.MathUtils.smoothstep(s.alt, a, b);
		const dia = suave(-8, 3), tarde = 1 - suave(-1, 21), fuerza = suave(-0.83, 1);
		const a = Math.atan2(d.dir.x, -d.dir.z) - (s.az - this.desvio) * R;
		u.uRotacion.value.set(Math.cos(a), Math.sin(a));
		u.uDia.value = dia;
		u.uDisco.value = 1;
		u.uTarde.value = tarde;
		u.uFuerza.value = fuerza;
		u.uColorSol.value.set(1, .9 - .52 * tarde, .76 - .66 * tarde);
		this.direccion({az:s.az, alt:s.alt + refraccion(s.alt)}, u.uSol.value);
		this.mAstros.uniforms.uGanancia.value = 1.7 * (1 - suave(-12, -3));
		this.motor.post.mFinal.uniforms.uLook.value.y = THREE.MathUtils.lerp(.72, d.copia, dia);
		const ambiente = dia * (1 - .50 * tarde);
		comunes.uSombraTono.value.lerp(d.tono, ambiente);
		comunes.uNiebla.value.lerp(d.niebla, dia);
		comunes.uNiebla.value.x += .2 * tarde * dia;
		comunes.uNiebla.value.y *= 1 - .32 * tarde * dia;
		comunes.uNiebla.value.z *= 1 - .57 * tarde * dia;
		if (fuerza <= 0) return noche;
		const aire = Math.max(0, masaAire(s.alt) - masaAire(Math.asin(d.dir.y) / R));
		comunes.uLuzSol.value.set(d.sol.x * Math.exp(-.066 * aire), d.sol.y * Math.exp(-.137 * aire), d.sol.z * Math.exp(-.248 * aire)).multiplyScalar(fuerza);
		return u.uSol.value;
	}

	// lo que reflejan el agua y los cristales
	entorno() {
		const e = new THREE.Scene(), cupula = new THREE.Mesh(this.motor.cupula.geometry, this.mCielo), disco = this.mCielo.uniforms.uDisco;
		cupula.frustumCulled = false;
		e.add(cupula);
		const antes = disco.value, pm = this.pmrem ||= new THREE.PMREMGenerator(this.motor.renderer);
		disco.value = 0;
		const nuevo = pm.fromScene(e, 0, 0.1, 100);
		disco.value = antes;
		this.cubo?.dispose();
		this.cubo = nuevo;
		comunes.uCielo.value = nuevo.texture;
	}

	sombras() {
		const s = this.motor.sombras;
		s.cerca.centro.x = Infinity;
		s.trozo = -1;
		s.reorientar(this.motor.camara.position, this.enMarcha);
	}

	encender() {
		const m = this.motor, c = comunes;
		this.puesta = true;
		this.dia = {dir: c.uDirSol.value.clone(), sol: c.uLuzSol.value.clone(), niebla: c.uNiebla.value.clone(), cielo: c.uCielo.value, tono: c.uSombraTono.value.clone(), cupula: m.cupula.material, copia: m.post.mFinal.uniforms.uLook.value.y};
		m.post.mFinal.uniforms.uLook.value.y = 0.72;                // con tan poca luz el ojo apenas ve el color
		m.cupula.material = this.mCielo;
		if (m.reflejo?.cupula) m.reflejo.cupula.material = this.mCielo;
		this.puntos.visible = true;
		if (this.espejo) this.espejo.visible = true;
		// de noche la película no se abre bajo los árboles: si no, el cielo se quemaría
		m.adaptar = () => { m.post.mFinal.uniforms.uExpo.value = m.expo; };
		this.vestir(true);
	}

	// el mismo material sin hoja: de cerca no se pinta la fila de las hojas (PELADO) y de lejos cambia la estampa. Madera y hoja van en una sola malla.
	sinHojas(mat) {
		const hechos = this.pelados ||= new Map();
		if (hechos.has(mat)) return hechos.get(mat);
		const lejos = /lejos/.test(mat.name);
		if (!lejos && !/hoja/.test(mat.name) || lejos && !this.lejosPelado) return null;
		const u = mat.uniforms;
		mat.uniforms = {};                                   // clone() copiaría también las texturas
		const v = mat.clone();
		mat.uniforms = u;
		v.name = mat.name + '_pelado';
		v.uniforms = lejos ? {...u, mapa: {value: this.lejosPelado}} : u;
		if (!lejos) v.defines = {...mat.defines, PELADO: ''};
		hechos.set(mat, v);
		return v;
	}

	// invierno: los árboles de hoja caduca, sin hoja; y de noche no queda gente en el parque
	vestir(noche) {
		const m = this.motor;
		if (this.sinGente) for (const q of m.listas.materiales) if (this.sinGente.test(q.ranura ?? q.material.name ?? '')) q.material.visible = !noche;
		if (!this.sinHoja) return;
		for (const conj of [m.vista, m.sombras.cerca.conj, m.sombras.lejana?.conj, m.reflejo?.conj]) for (const {m: malla, lods} of conj?.mallas || []) {
			const tarde = this.sinHojaDesde.find(([re]) => re.test(malla.nombre));
			if (!tarde && !this.sinHoja.test(malla.nombre)) continue;
			const pelado = noche && (!tarde || this.ms >= tarde[1]);
			for (const prims of lods) for (const {o} of prims) {
				if (pelado === !!o.userData.hoja) continue;
				if (pelado) {
					const sin = this.sinHojas(o.material);
					if (sin) { o.userData.hoja = o.material; o.material = sin; }
				} else { o.material = o.userData.hoja; o.userData.hoja = null; }
			}
		}
	}

	quitar() {
		if (!this.puesta) return;
		const m = this.motor, c = comunes, d = this.dia;
		this.puesta = false;
		c.uDirSol.value.copy(d.dir);
		c.uLuzSol.value.copy(d.sol);
		c.uNiebla.value.copy(d.niebla);
		c.uSombraTono.value.copy(d.tono);
		c.uCielo.value = d.cielo;
		m.cupula.material = d.cupula;
		if (m.reflejo?.cupula) m.reflejo.cupula.material = d.cupula;
		this.puntos.visible = false;
		if (this.espejo) this.espejo.visible = false;
		delete m.adaptar;
		m.post.mFinal.uniforms.uLook.value.y = d.copia;
		this.vestir(false);
		this.sombras();
		m.ojo.x = Infinity;
	}
}
