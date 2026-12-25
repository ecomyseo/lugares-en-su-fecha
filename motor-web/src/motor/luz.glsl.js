// sombraSol() solo en el fragmento: en el vértice Direct3D no compila (X4532) y se pierde el contexto.
// Luz común (contrato). Los materiales ponen LUZ_GLSL al principio de su fragmento (GLSL 3) y meten `comunes` en sus uniformes
// (`uniforms: {...comunes, propios}`, sin clonar). Reglas:
//  - p y n van en mundo de three (Y arriba), y el origen del mundo ya es mundo.centro: p = (modelMatrix * [instanceMatrix *] position).xyz
//  - n normalizada. La salida es radiancia lineal HDR: la exposición, AgX y el sRGB los pone el postproceso.
//  - difuso = albedo * (irradiancia(p,n) + luzSol() * max(dot(n, dirSol()), 0.) * sombraSol(p,n)) / PI; y al final color = niebla(color, p)
//  - el fundido entre niveles de detalle lo inyecta el motor en `void main() {`: los materiales no hacen nada.
//  - el material `sombra` solo necesita su vértice (con instanceMatrix si es instanciado) y el discard del alfa.
import * as THREE from 'three';

export const MAX_REJILLAS = 3;

const blanco = new THREE.DataTexture(new Uint8Array(4), 1, 1);
blanco.needsUpdate = true;

export const comunes = {
	uDirSol: {value: new THREE.Vector3(-0.6124, 0.4431, 0.6546).normalize()},
	uLuzSol: {value: new THREE.Vector3(5, 4.2, 3.2)},
	uNiebla: {value: new THREE.Vector4(0.55, 0.62, 0.72, 0.0002)},     // color y densidad por metro a la altura del centro
	uNieblaAltura: {value: 200},
	uTiempo: {value: 0},
	uTrama: {value: -1},                                                 // número de fotograma (0-15): mueve la trama de bordes y fundidos, que la acumulación alisa; -1, sin trama
	centro: {value: new THREE.Vector3()},                              // mundo.centro, ejes del juego
	uCielo: {value: null},                                               // cubo prefiltrado (PMREM de 256, mips 0-5 por rugosidad)
	uSondas: {value: null},                                              // Data3DTexture (RGB9E5): irradiancia media de cada sonda; rejillas apiladas en z
	uSondasDir: {value: null},                                           // (RGBA8) de dónde llega: (bx, by, bz)/a de la luminancia y, en alfa, el matiz de abajo a arriba
	uRejN: {value: 0},
	uSombraTono: {value: new THREE.Vector2(0.38, 2.4)},                  // luz de sombra: cuánto color del cielo se queda (la película lo apaga) y su ganancia
	uRejOrigen: {value: [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]},
	uRejPaso: {value: [new THREE.Vector3(1, 1, 1), new THREE.Vector3(1, 1, 1), new THREE.Vector3(1, 1, 1)]},
	uRejDim: {value: [new THREE.Vector3(2, 2, 2), new THREE.Vector3(2, 2, 2), new THREE.Vector3(2, 2, 2)]},
	uRejZ: {value: new THREE.Vector3()},                                 // primera capa de cada rejilla dentro de uSondas
	uRejTam: {value: new THREE.Vector3(2, 2, 2)},
	uMarco: {value: new THREE.Vector4(0, 0, 0, 0)},                      // rejillas en ejes de calle: origen (x, y) y (coseno, seno); a cero, ejes del juego
	uPerfil: {value: blanco}, uPerfilM: {value: new THREE.Vector4(0, 0, 1, 1)},   // cota del suelo por (s, t): origen y 1/lados
	uSombraCerca: {value: null}, uSombraZona: {value: null},             // profundidad con comparación
	uMatCerca: {value: new THREE.Matrix4()}, uMatZona: {value: new THREE.Matrix4()},
	uSombraM: {value: new THREE.Vector4(120, 1200, 1100, 2400)},         // lado y fondo en metros de cada mapa (cerca, zona)
	uSombraRes: {value: 4096},
	// sombra propia de lo que se mueve (moviles.js): un mapa pequeño que se repinta en cada fotograma
	uSombraMov: {value: null}, uMatMov: {value: new THREE.Matrix4()}, uMovM: {value: new THREE.Vector2(32, 100)}, uHayMov: {value: 0},
	uReflejo: {value: blanco},                                           // reflejo plano del lago
	uMatReflejo: {value: new THREE.Matrix4()},
	uHayReflejo: {value: 0},
	uCalle: {value: new THREE.Vector4(0, 1, 1, 0)},                      // reflejos de calle: desde, paso, media anchura y cuántos
	uCalleCapas: {value: null},
};

// Lecturas de sombra repartidas en un disco, escritas una a una: ANGLE no desenrolla los bucles y Direct3D avisa (X3595) si se lee sombra dentro de uno
const disco = (n) => Array.from({length: n}, (_, i) => {
	const r = Math.sqrt((i + 0.5) / n), a = i * 2.39996323;
	return `textureLod(mapa, vec3(c.xy + radio * vec2(${(r * Math.cos(a)).toFixed(6)}, ${(r * Math.sin(a)).toFixed(6)}), c.z), 0.)`;
}).join('\n\t\t+ ');

export const LUZ_GLSL = /* glsl */`
precision highp sampler3D;
precision highp sampler2DShadow;
precision highp sampler2DArray;
uniform sampler2DArray uCalleCapas;
uniform vec4 uCalle;
#ifndef PI
#define PI 3.141592653589793
#endif
uniform vec3 uDirSol, uLuzSol;
uniform vec4 uNiebla;
uniform float uNieblaAltura, uTiempo, uTrama;
uniform samplerCube uCielo;
uniform sampler2D uReflejo;
uniform mat4 uMatReflejo, uMatCerca, uMatZona;
uniform float uHayReflejo;
uniform sampler3D uSondas, uSondasDir;
uniform vec4 uMarco, uPerfilM;
uniform sampler2D uPerfil;
uniform int uRejN;
uniform vec2 uSombraTono;
uniform vec3 uRejOrigen[${MAX_REJILLAS}], uRejPaso[${MAX_REJILLAS}], uRejDim[${MAX_REJILLAS}], uRejZ, uRejTam;
uniform sampler2DShadow uSombraCerca, uSombraZona;
uniform vec4 uSombraM;
uniform float uSombraRes;
uniform sampler2DShadow uSombraMov;
uniform mat4 uMatMov;
uniform vec2 uMovM;       // lado y fondo del mapa, en metros
uniform float uHayMov;

vec3 luzSol() { return uLuzSol; }
vec3 dirSol() { return uDirSol; }

// de los ejes del juego a los de las rejillas: los mismos, o los de una calle en cuesta (a lo largo, a lo ancho, altura sobre el suelo)
vec3 aRejilla(vec3 p) {
	if (uMarco.z == 0. && uMarco.w == 0.) return p;
	vec2 d = p.xy - uMarco.xy, st = vec2(dot(d, uMarco.zw), dot(d, vec2(-uMarco.w, uMarco.z)));
	return vec3(st, p.z - textureLod(uPerfil, (st - uPerfilM.xy) * uPerfilM.zw, 0.).r);
}

vec3 irradiancia(vec3 p, vec3 n) {
	vec3 nj = vec3(n.x, -n.z, n.y), e = vec3(0.);
	// separado un cuarto de paso por la normal para no leer la sonda de detrás de la pared
	vec3 pj = aRejilla(vec3(p.x, -p.z, p.y)), sep = uMarco.z == 0. && uMarco.w == 0. ? nj : vec3(dot(nj.xy, uMarco.zw), dot(nj.xy, vec2(-uMarco.w, uMarco.z)), nj.z);
	float resto = 1.;
	for (int i = 0; i < ${MAX_REJILLAS}; i++) {
		if (i >= uRejN || resto <= 0.) break;
		vec3 dim = uRejDim[i];
		vec3 q = (pj + sep * 0.25 * min(uRejPaso[i].x, uRejPaso[i].z) - uRejOrigen[i]) / uRejPaso[i];
		float w = resto;
		if (i < uRejN - 1) {
			vec2 m = min(q.xy, dim.xy - 1. - q.xy);
			w *= clamp(min(min(m.x, m.y), dim.z - 1. - q.z) * 0.5, 0., 1.);
		}
		if (w <= 0.) continue;
		q = (clamp(q, vec3(0.), dim - 1.) + 0.5 + vec3(0., 0., uRejZ[i])) / uRejTam;
		vec4 d = textureLod(uSondasDir, q, 0.) * 2. - 1.;
		e += w * textureLod(uSondas, q, 0.).rgb * max(1. + dot(d.xyz, nj) + d.w * nj.z * vec3(1., 0., -1.), 0.);
		resto -= w;
	}
	float l = dot(e, vec3(0.2126, 0.7152, 0.0722));
	return mix(vec3(l), e, uSombraTono.x) * uSombraTono.y / (1. + 0.9 * max(l, 0.));   // al raso ya hay cielo de sobra: ahí la ganancia cede
}

float pcf12(sampler2DShadow mapa, vec3 c, float radio) {
	return (${disco(12)}) / 12.;
}

float pcf4(sampler2DShadow mapa, vec3 c, float radio) {
	return (${disco(4)}) / 4.;
}

float sombraMovil(vec3 p, vec3 n) {
	float lado = 1. - clamp(dot(n, uDirSol), 0., 1.);
	vec3 c = (uMatMov * vec4(p + n * (uMovM.x / 1024. * (0.8 + 2. * lado)), 1.)).xyz;
	if (c.x <= 0. || c.x >= 1. || c.y <= 0. || c.y >= 1. || c.z >= 1.) return 1.;
	c.z -= 0.03 / uMovM.y;
	vec2 r = vec2(0.03, 0.012) / uMovM.x;
	return 0.25 * (textureLod(uSombraMov, vec3(c.xy + r, c.z), 0.) + textureLod(uSombraMov, vec3(c.xy - r, c.z), 0.)
		+ textureLod(uSombraMov, vec3(c.xy + vec2(-r.y, r.x), c.z), 0.) + textureLod(uSombraMov, vec3(c.xy + vec2(r.y, -r.x), c.z), 0.));
}

float sombraSol(vec3 p, vec3 n) {
	float movil = uHayMov > 0.5 ? sombraMovil(p, n) : 1.;
	float lado = 1. - clamp(dot(n, uDirSol), 0., 1.);
	// cerca: penumbra de unos 4 cm de radio; el desplazamiento por la normal quita el acné sin despegar la sombra
	float t = uSombraM.x / uSombraRes;
	vec3 c = (uMatCerca * vec4(p + n * (t * (0.8 + 2.5 * lado)), 1.)).xyz;
	c.z -= 0.025 / uSombraM.y;
	vec2 b = abs(c.xy - 0.5);
	float cerca = c.z < 1. ? clamp((0.5 - max(b.x, b.y)) * 12., 0., 1.) : 0.;
	float s = 1.;
	if (cerca > 0.) {
		// cuatro lecturas en el borde del círculo: si coinciden, está entero al sol o entero en sombra
		vec2 r = vec2(0.042, 0.016) / uSombraM.x;
		s = 0.25 * (textureLod(uSombraCerca, vec3(c.xy + r, c.z), 0.) + textureLod(uSombraCerca, vec3(c.xy - r, c.z), 0.)
			+ textureLod(uSombraCerca, vec3(c.xy + vec2(-r.y, r.x), c.z), 0.) + textureLod(uSombraCerca, vec3(c.xy + vec2(r.y, -r.x), c.z), 0.));
		if (s > 0.02 && s < 0.98) s = pcf12(uSombraCerca, c, 0.045 / uSombraM.x);
	}
	if (cerca >= 1.) return min(s, movil);
	t = uSombraM.z / uSombraRes;
	c = (uMatZona * vec4(p + n * (t * (0.8 + 2. * lado)), 1.)).xyz;
	c.z -= 0.12 / uSombraM.w;
	b = abs(c.xy - 0.5);
	float z = max(b.x, b.y) < 0.5 && c.z < 1. ? pcf4(uSombraZona, c, 1.2 / uSombraRes) : 1.;
	return min(mix(z, s, cerca), movil);
}

vec3 cielo(vec3 r, float rugosidad) { return textureLod(uCielo, r, 5. * rugosidad * (2. - rugosidad)).rgb; }

// Panorama i de la calle hacia d (three), en octaedro
vec3 capaCalle(vec3 d, float i, float nivel) {
	d /= abs(d.x) + abs(d.y) + abs(d.z);
	vec2 q = d.y >= 0. ? d.xz : (1. - abs(d.zx)) * vec2(d.x < 0. ? -1. : 1., d.z < 0. ? -1. : 1.);
	return textureLod(uCalleCapas, vec3(clamp(q * 0.5 + 0.5, 0.002, 0.998), i), nivel).rgb;
}

// Lo que se ve desde p hacia r dentro del cajón de la calle (fachadas a los lados y suelo); en a, cuánto vale (0 fuera de la calle)
vec4 reflejoCalle(vec3 p, vec3 r, float rugosidad) {
	if (uCalle.w < 1.) return vec4(0.);
	vec3 q = aRejilla(vec3(p.x, -p.z, p.y));
	float largo = uCalle.y * (uCalle.w - 1.), a = clamp((uCalle.z + 2.5 - abs(q.y)) * 0.8, 0., 1.)
		* clamp((q.x - uCalle.x) * 0.1 + 1., 0., 1.) * clamp((uCalle.x + largo - q.x) * 0.1 + 1., 0., 1.);
	if (a <= 0.) return vec4(0.);
	float rt = dot(vec2(r.x, -r.z), vec2(-uMarco.w, uMarco.z)), d = 160.;
	if (abs(rt) > 1e-3) d = min(d, max((sign(rt) * uCalle.z - q.y) / rt, 0.6));
	if (r.y < -1e-3) d = min(d, max(q.z, 0.05) / -r.y);
	vec3 h = p + r * d;
	float f = clamp((q.x - uCalle.x) / uCalle.y, 0., uCalle.w - 1.), i = min(floor(f), uCalle.w - 2.), nivel = rugosidad * 9.;
	vec3 c = vec3(0.);
	for (int k = 0; k < 2; k++) {
		float j = i + float(k), s = uCalle.x + j * uCalle.y, w = 1. - abs(f - j);
		if (w <= 0.) continue;
		float z = textureLod(uPerfil, (vec2(s, 0.) - uPerfilM.xy) * uPerfilM.zw, 0.).r + 5.;
		vec2 xy = uMarco.xy + s * uMarco.zw;
		c += w * capaCalle(h - vec3(xy.x, z, -xy.y), j, nivel);
	}
	return vec4(c, a);
}

vec3 reflejo(vec3 p, vec3 r, float rugosidad) {
	vec4 calle = reflejoCalle(p, r, rugosidad);
	if (calle.a >= 1.) return calle.rgb;
	vec3 c = cielo(r, rugosidad);
	const vec3 Y = vec3(0.2126, 0.7152, 0.0722);
	// cuánto cielo se ve hacia r: la luz de la sonda frente a la que habría al descubierto
	float tapa = dot(irradiancia(p, r), Y) / max(uSombraTono.y * PI * dot(cielo(r, 1.), Y), 1e-4);
	return mix(c * clamp(tapa, 0.08, 1.), calle.rgb, calle.a);
}

// Agua: el reflejo plano del lago deformado por la normal; donde no lo hay, el cielo.
vec3 reflejoAgua(vec3 p, vec3 n, float rugosidad) {
	vec3 v = normalize(p - cameraPosition), r = reflect(v, n);
	r.y = abs(r.y);
	vec3 c = vec3(0.);
	if (uHayReflejo < 0.5) c = reflejo(p, r, rugosidad);
	else {
		vec4 q = uMatReflejo * vec4(p, 1.);
		vec2 uv = q.xy / q.w + n.xz * 0.06;
		c = textureLod(uReflejo, clamp(uv, 0.001, 0.999), rugosidad * 5.).rgb;
	}
	return c;
}

vec3 niebla(vec3 c, vec3 p) {
	vec3 d = p - cameraPosition;
	float l = length(d), k = d.y / max(uNieblaAltura, 1.);
	float media = exp(-cameraPosition.y / max(uNieblaAltura, 1.)) * (abs(k) < 1e-3 ? 1. : (1. - exp(-k)) / k);
	return mix(c, uNiebla.rgb, 1. - exp(-uNiebla.a * l * media));
}
`;
