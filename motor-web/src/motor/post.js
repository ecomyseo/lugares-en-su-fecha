// Escena HDR a una muestra por píxel, oclusión de contacto a media resolución, acumulación temporal (alisa bordes y sube a la resolución de salida),
// brillo suave, AgX con contraste de película y salida sRGB tramada.
import * as THREE from 'three';
import {EASU, RCAS} from './fsr1.js';
import {comunes} from './luz.glsl.js';

const VERTICE = 'out vec2 vUv;\nvoid main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0., 1.); }';

const material = (uniforms, fragmentShader) => new THREE.ShaderMaterial({uniforms, vertexShader: VERTICE, fragmentShader:
	'in vec2 vUv;\nout vec4 salida;\n' + fragmentShader, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false});

const PROFUNDIDAD = `uniform sampler2D uProf;
uniform vec2 uLente;   // cerca, lejos
uniform vec2 uTan;     // tangentes del medio ángulo
float dist(vec2 uv) { return uLente.x * uLente.y / (uLente.y - textureLod(uProf, uv, 0.).x * (uLente.y - uLente.x)); }
vec3 punto(vec2 uv) { float d = dist(uv); return vec3((uv * 2. - 1.) * uTan * d, -d); }`;

const AO = PROFUNDIDAD + `
uniform vec2 uPaso;
uniform float uTrama;
void main() {
	vec3 p = punto(vUv);
	if (-p.z > 110.) { salida = vec4(1.); return; }
	// normal por diferencias, tomando en cada eje el vecino del mismo plano
	vec3 a = punto(vUv + vec2(uPaso.x, 0.)) - p, b = p - punto(vUv - vec2(uPaso.x, 0.));
	vec3 c = punto(vUv + vec2(0., uPaso.y)) - p, d = p - punto(vUv - vec2(0., uPaso.y));
	vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(d.z) ? c : d));
	float giro = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + max(uTrama, 0.) * 0.61803399) * 6.2831853;
	float radio = 0.9, r = min(radio / (-p.z * 2. * uTan.y), 0.12), o = 0.;
	for (int i = 0; i < 8; i++) {
		float k = (float(i) + 0.5) / 8., ang = giro + float(i) * 2.39996323;
		vec3 v = punto(vUv + vec2(cos(ang) * uTan.y / uTan.x, sin(ang)) * r * k) - p;
		float l = length(v);
		o += max(dot(n, v) / max(l, 1e-4) - 0.12, 0.) * clamp(1. - l * l / (radio * radio), 0., 1.);
	}
	salida = vec4(clamp(1. - o / 8. * 2.2, 0., 1.));
}`;

const MEDIA = PROFUNDIDAD + `
uniform sampler2D uAo;
uniform vec2 uPaso;
void main() {
	float d = dist(vUv), s = 0., w = 0.;
	for (int x = -2; x < 2; x++) for (int y = -2; y < 2; y++) {
		vec2 uv = vUv + (vec2(x, y) + 0.5) * uPaso;
		float k = 1. / (1. + abs(dist(uv) - d) * 40. / d);
		s += textureLod(uAo, uv, 0.).x * k;
		w += k;
	}
	salida = vec4(s / w);
}`;

// Acumulación temporal. La escena se pinta temblando menos de un píxel; aquí cada píxel de salida toma lo que le toca de este fotograma y lo suma a
// lo que había en ese punto del mundo en el anterior, recortado a lo que ahora hay alrededor para que nada deje estela.
const TEMPORAL = PROFUNDIDAD + `
uniform sampler2D uT, uAo, uHist;
uniform mat4 uAntes;                       // de los ejes de la cámara de ahora a la pantalla de antes
uniform vec2 uTam, uSal, uTiembla;         // píxeles de la escena, de la salida y temblor (en píxeles de la escena)
uniform float uNuevo, uHayAo, uHayVel;
uniform float uCuenta;                     // fotogramas sumados desde que la cámara saltó; negativo: imagen suelta, media exacta de todos
uniform sampler2D uVel;                    // movimiento en pantalla de lo que anda solo (moviles.js): (dx, dy, distancia, 1)
vec3 aY(vec3 c) { c /= 1. + max(c.r, max(c.g, c.b)); return vec3(dot(c, vec3(0.25, 0.5, 0.25)), 0.5 * (c.r - c.b), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 deY(vec3 y) { vec3 c = max(vec3(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z), 0.); return c / max(1. - max(c.r, max(c.g, c.b)), 0.004); }
vec3 anterior(vec2 uv) {                   // Catmull-Rom con cinco lecturas: no emborrona al andar
	vec2 p = uv * uSal, c = floor(p - 0.5) + 0.5, f = p - c;
	vec2 w0 = f * (-0.5 + f * (1. - 0.5 * f)), w1 = 1. + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2. - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
	vec2 w = w1 + w2, t0 = (c - 1.) / uSal, t1 = (c + w2 / w) / uSal, t3 = (c + 2.) / uSal;
	float a = w.x * w0.y, b = w0.x * w.y, d = w.x * w.y, e = w3.x * w.y, g = w.x * w3.y;
	vec3 r = textureLod(uHist, vec2(t1.x, t0.y), 0.).rgb * a + textureLod(uHist, vec2(t0.x, t1.y), 0.).rgb * b + textureLod(uHist, t1, 0.).rgb * d
		+ textureLod(uHist, vec2(t3.x, t1.y), 0.).rgb * e + textureLod(uHist, vec2(t1.x, t3.y), 0.).rgb * g;
	return max(r / (a + b + d + e + g), 0.);
}
void main() {
	vec2 p = vUv * uTam + uTiembla, k = uSal / uTam, uvCerca = vUv;
	ivec2 i0 = ivec2(floor(p)), tope = ivec2(uTam) - 1;
	float ao = uHayAo > 0.5 ? mix(textureLod(uAo, vUv, 0.).x, 1., smoothstep(60., 110., dist(vUv))) : 1.;
	ivec2 icerca = clamp(i0, ivec2(0), tope);
	vec3 m = vec3(0.), m2 = vec3(0.), suma = vec3(0.);
	float peso = 0., mejor = 0., cerca = 2., vecino = 0.;
	for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
		ivec2 i = clamp(i0 + ivec2(x, y), ivec2(0), tope);
		vec3 c = aY(texelFetch(uT, i, 0).rgb * ao);
		vec2 d = (vec2(i) + 0.5 - p) * k;
		float w = exp(-2.3 * dot(d, d)) + 1e-5, z = texelFetch(uProf, i, 0).x;
		suma += c * w; peso += w; mejor = max(mejor, w);
		m += c; m2 += c * c;
		if (uHayVel > 0.5) vecino = max(vecino, texelFetch(uVel, i, 0).a);
		if (z < cerca) { cerca = z; icerca = i; uvCerca = (vec2(i) + 0.5 - uTiembla) / uTam; }
	}
	vec3 c = suma / peso;
	m /= 9.;
	vec3 e = sqrt(max(m2 / 9. - m * m, 0.)) * 1.25 + 0.0015;
	// lo que se ha movido este punto en la pantalla: manda el vecino más cercano, para que los bordes viajen con lo de delante
	float l = uLente.x * uLente.y / (uLente.y - cerca * (uLente.y - uLente.x));
	vec4 q = uAntes * vec4((uvCerca * 2. - 1.) * uTan * l, -l, 1.);
	vec2 mueve = q.xy / q.w * 0.5 + 0.5 - uvCerca;
	// lo que se mueve solo trae su propio movimiento, si es de verdad lo que se ve en ese píxel
	float movil = 0.;
	if (uHayVel > 0.5) {
		vec4 v = texelFetch(uVel, icerca, 0);
		if (v.a > 0.5 && abs(v.z - l) < 0.02 * l + 0.08) { mueve = v.xy; movil = 1.; }
	}
	vec2 uv = vUv + mueve;
	// en el alfa de la suma se guarda qué píxeles eran de algo móvil (0 en lo demás)
	if (uCuenta < 0. && uNuevo < 0.5) {     // imagen suelta: nada se mueve entre fotogramas, así que se promedian sin recortar
		salida = vec4(deY(mix(aY(textureLod(uHist, vUv, 0.).rgb), c, 1. / -uCuenta)), movil);
		return;
	}
	if (uNuevo > 0.5 || q.w <= 0. || uv != clamp(uv, 0., 1.)) { salida = vec4(deY(c), movil); return; }
	float anda = length(mueve * uSal);
	e *= 1. + 2.5 * (1. - clamp(anda * 2., 0., 1.));                     // parada, la cámara no deja estelas: se deja sumar del todo
	vec3 h = aY(anterior(uv)), r = h - m, u = abs(r / e);
	float fuera = max(u.x, max(u.y, u.z));
	if (fuera > 1.) h = m + r / fuera;
	float a = mix(0.07, 0.17, clamp(anda / 14., 0., 1.)) * clamp(mejor * 1.3, 0.3, 1.);
	// lo que acaba de destapar algo móvil no tiene pasado que valga: sin esto quedaba su estela
	if (movil < 0.5 && vecino < 0.5 && textureLod(uHist, uv, 0.).a > 0.25) a = 0.75;
	if (movil > 0.5) a = max(a, 0.1);
	a = max(a, 1. / max(uCuenta, 1.));
	salida = vec4(deY(mix(h, c, a)), movil);
}`;

const BAJAR = `uniform sampler2D uT;
uniform vec2 uPaso;
void main() {
	vec3 c = texture(uT, vUv + uPaso * vec2(-1, -1)).rgb + texture(uT, vUv + uPaso * vec2(1, -1)).rgb
		+ texture(uT, vUv + uPaso * vec2(-1, 1)).rgb + texture(uT, vUv + uPaso * vec2(1, 1)).rgb;
	salida = vec4(min(c * 0.25, vec3(60.)), 1.);
}`;

const SUBIR = `uniform sampler2D uT, uBajo;
uniform vec2 uPaso;
void main() {
	vec3 c = texture(uBajo, vUv + uPaso * vec2(-1, 0)).rgb + texture(uBajo, vUv + uPaso * vec2(1, 0)).rgb
		+ texture(uBajo, vUv + uPaso * vec2(0, -1)).rgb + texture(uBajo, vUv + uPaso * vec2(0, 1)).rgb;
	salida = vec4(mix(texture(uT, vUv).rgb, c * 0.25, 0.6), 1.);
}`;

const FINAL = `
uniform sampler2D uT, uBrillo;
uniform bool uFsr;
uniform float uExpo;
uniform vec2 uLook;       // contraste y saturación de la copia
uniform vec2 uPaso;

// AgX (Troy Sobotka), en la forma de three.js, con un «look» suave de copia de cine de la época
const mat3 A2020 = mat3(0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956);
const mat3 DE2020 = mat3(1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187);
const mat3 ENTRA = mat3(0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903,
	0.0482516061458583, 0.101439036467562, 0.811302368396859);
const mat3 SALE = mat3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272,
	-0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405);
vec3 agx(vec3 c) {
	c = ENTRA * (A2020 * c);
	c = clamp((log2(max(c, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0., 1.);
	vec3 x2 = c * c, x4 = x2 * x2;
	c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232;
	c = pow(max(c, 0.), vec3(uLook.x));                                 // contraste
	float y = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = y + (c - y) * uLook.y;                                            // saturación
	c *= vec3(1.015, 1.0, 0.975);                                      // copia algo cálida
	c = pow(max(SALE * c, 0.), vec3(2.2));
	return clamp(DE2020 * c, 0., 1.);
}

void main() {
	vec3 c = textureLod(uT, vUv, 0.).rgb;
	if (!uFsr) {
	// nitidez: devuelve el detalle fino que la acumulación ablanda, en proporción a la luz para que no deje cercos
	const vec3 Y = vec3(0.2126, 0.7152, 0.0722);
	float v = 0.25 * (dot(textureLod(uT, vUv + vec2(uPaso.x, 0.), 0.).rgb, Y) + dot(textureLod(uT, vUv - vec2(uPaso.x, 0.), 0.).rgb, Y)
		+ dot(textureLod(uT, vUv + vec2(0., uPaso.y), 0.).rgb, Y) + dot(textureLod(uT, vUv - vec2(0., uPaso.y), 0.).rgb, Y)), y = dot(c, Y);
	c *= clamp(1. + 0.9 * (y - v) / max(y + v, 1e-4), 0.8, 1.25);
	}
	c = mix(c, texture(uBrillo, vUv).rgb, 0.035);
	c = agx(c * uExpo);
	c = mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - 0.055, step(0.0031308, c));
	if (uFsr) { salida = vec4(clamp(c, 0., 1.), 1.); return; }
	vec2 r = gl_FragCoord.xy;
	float t = fract(52.9829189 * fract(dot(r, vec2(0.06711056, 0.00583715)))) - fract(sin(dot(r, vec2(12.9898, 78.233))) * 43758.5453);
	salida = vec4(c + t / 255., 1.);
}`;

const NIVELES = 5;
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export class Post {
	constructor(renderer, camara) {
		this.renderer = renderer;
		this.camara = camara;
		const hdr = {type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat, depthBuffer: false};
		this.escena = new THREE.WebGLRenderTarget(4, 4, {...hdr, depthBuffer: true, samples: 0, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType)});
		const mucho = {type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false};      // en 11 bits la suma de fotogramas dejaría bandas
		this.historia = [new THREE.WebGLRenderTarget(4, 4, mucho), new THREE.WebGLRenderTarget(4, 4, mucho)];
		this.nuevo = true;
		this.n = 0;
		this.antes = new THREE.Matrix4();
		const gris = {format: THREE.RedFormat, depthBuffer: false};
		this.ao = [new THREE.WebGLRenderTarget(4, 4, gris), new THREE.WebGLRenderTarget(4, 4, gris)];
		this.abajo = Array.from({length: NIVELES}, () => new THREE.WebGLRenderTarget(4, 4, hdr));
		this.arriba = Array.from({length: NIVELES - 1}, () => new THREE.WebGLRenderTarget(4, 4, hdr));
		const u = () => ({value: null});
		this.lente = {uProf: {value: this.escena.depthTexture}, uLente: {value: new THREE.Vector2()}, uTan: {value: new THREE.Vector2()}};
		this.mAo = material({...this.lente, uPaso: {value: new THREE.Vector2()}, uTrama: comunes.uTrama}, AO);
		this.mTemporal = material({...this.lente, uT: {value: this.escena.texture}, uAo: {value: this.ao[1].texture}, uHist: u(), uAntes: {value: new THREE.Matrix4()},
			uTam: {value: new THREE.Vector2()}, uSal: {value: new THREE.Vector2()}, uTiembla: {value: new THREE.Vector2()}, uNuevo: {value: 1}, uHayAo: {value: 1}, uVel: {value: null}, uHayVel: {value: 0}, uCuenta: {value: 1}}, TEMPORAL);
		this.mMedia = material({...this.lente, uAo: {value: this.ao[0].texture}, uPaso: {value: new THREE.Vector2()}}, MEDIA);
		this.mBajar = material({uT: u(), uPaso: {value: new THREE.Vector2()}}, BAJAR);
		this.mSubir = material({uT: u(), uBajo: u(), uPaso: {value: new THREE.Vector2()}}, SUBIR);
		this.mFinal = material({uFsr: {value: false}, uT: u(), uBrillo: {value: this.arriba[0].texture}, uExpo: {value: 1}, uLook: {value: new THREE.Vector2(1.1, 1.14)}, uPaso: {value: new THREE.Vector2()}}, FINAL);
		const geo = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
		this.cuadro = new THREE.Mesh(geo, this.mFinal);
		this.cuadro.frustumCulled = false;
		this.ortho = new THREE.OrthographicCamera();
		this.hayAo = true;
	}

	/** w x h: lo que se pinta de la escena; W x H: lo que sale a pantalla. */
	tamano(w, h, W = w, H = h, fsr = false) {
		// El historial y el brillo trabajan a resolución interna antes de EASU.
		const aplicar = fsr && w <= W && h <= H && (w < W || h < H);
		this.mFinal.uniforms.uFsr.value = aplicar;
		if (aplicar) {
			if (!this.fsr) {
				const opciones = {type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter};
				const color = new THREE.WebGLRenderTarget(w, h, opciones);
				const bordes = new THREE.WebGLRenderTarget(W, H, opciones);
				const easu = material({uT: {value: color.texture}}, EASU);
				const rcas = material({uT: {value: bordes.texture}}, RCAS);
				easu.name = 'FSR1_EASU';
				rcas.name = 'FSR1_RCAS';
				this.fsr = {color, bordes, easu, rcas};
			}
			this.fsr.color.setSize(w, h);
			this.fsr.bordes.setSize(W, H);
			W = w;
			H = h;
		} else if (this.fsr) {
			for (const parte of Object.values(this.fsr)) parte.dispose();
			this.fsr = null;
		}
		this.escena.setSize(w, h);
		for (const t of this.ao) t.setSize(Math.max(1, w >> 1), Math.max(1, h >> 1));
		if (this.historia[0].width !== W || this.historia[0].height !== H) {
			for (const t of this.historia) t.setSize(W, H);
			this.nuevo = true;
		}
		this.abajo.forEach((t, i) => t.setSize(Math.max(1, W >> i + 1), Math.max(1, H >> i + 1)));
		this.arriba.forEach((t, i) => t.setSize(Math.max(1, W >> i + 1), Math.max(1, H >> i + 1)));
		this.mTemporal.uniforms.uTam.value.set(w, h);
		this.mTemporal.uniforms.uSal.value.set(W, H);
		this.mFinal.uniforms.uPaso.value.set(1 / W, 1 / H);
		this.mAo.uniforms.uPaso.value.set(2 / w, 2 / h);
		this.mMedia.uniforms.uPaso.value.set(2 / w, 2 / h);
	}

	/** Mueve la cámara menos de un píxel, distinto en cada fotograma; devuelve cómo dejarla como estaba. */
	temblar() {
		const P = this.camara.projectionMatrix, x = P.elements[8], y = P.elements[9], {width: w, height: h} = this.escena, j = this.mTemporal.uniforms.uTiembla.value;
		this.ahora = P.clone().multiply(this.camara.matrixWorldInverse);
		if (comunes.uTrama.value < 0) { j.set(0, 0); return () => {}; }
		this.n = (this.n + 1) % 16;
		comunes.uTrama.value = this.n;
		j.set(halton(this.n + 1, 2) - 0.5, halton(this.n + 1, 3) - 0.5);
		P.elements[8] = x - 2 * j.x / w;
		P.elements[9] = y - 2 * j.y / h;
		return () => { P.elements[8] = x; P.elements[9] = y; };
	}

	pase(m, destino) {
		this.cuadro.material = m;
		this.renderer.setRenderTarget(destino);
		this.renderer.render(this.cuadro, this.ortho);
	}

	/** La textura de movimiento de lo que anda solo en este fotograma, o null. */
	velocidad(t) {
		this.mTemporal.uniforms.uVel.value = t;
		this.mTemporal.uniforms.uHayVel.value = t ? 1 : 0;
	}

	/** Después de haber pintado la escena en this.escena. */
	pintar() {
		const c = this.camara, t = Math.tan(c.fov * Math.PI / 360) / c.zoom;
		this.lente.uLente.value.set(c.near, c.far);
		this.lente.uTan.value.set(t * c.aspect, t);
		const ut = this.mTemporal.uniforms;
		ut.uHayAo.value = this.hayAo ? 1 : 0;
		if (this.hayAo) {
			this.pase(this.mAo, this.ao[0]);
			this.pase(this.mMedia, this.ao[1]);
		}
		ut.uAntes.value.multiplyMatrices(this.antes, c.matrixWorld);
		this.cuenta = this.nuevo ? 1 : this.cuenta + 1;
		ut.uCuenta.value = this.suelta ? -this.cuenta : this.cuenta;
		ut.uNuevo.value = this.nuevo ? 1 : 0;
		ut.uHist.value = this.historia[0].texture;
		this.pase(this.mTemporal, this.historia[1]);
		this.historia.reverse();
		this.antes.copy(this.ahora);
		this.nuevo = false;
		let de = this.historia[0];
		this.mFinal.uniforms.uT.value = de.texture;
		for (const a of this.abajo) {
			this.mBajar.uniforms.uT.value = de.texture;
			this.mBajar.uniforms.uPaso.value.set(0.5 / de.width, 0.5 / de.height);
			this.pase(this.mBajar, a);
			de = a;
		}
		for (let i = NIVELES - 2; i >= 0; i--) {
			const u = this.mSubir.uniforms;
			u.uT.value = this.abajo[i].texture;
			u.uBajo.value = de.texture;
			u.uPaso.value.set(1 / de.width, 1 / de.height);
			this.pase(this.mSubir, this.arriba[i]);
			de = this.arriba[i];
		}
		if (this.fsr) {
			const {color, bordes, easu, rcas} = this.fsr;
			this.pase(this.mFinal, color);
			this.pase(easu, bordes);
			this.pase(rcas, null);
		} else this.pase(this.mFinal, null);
	}
}
