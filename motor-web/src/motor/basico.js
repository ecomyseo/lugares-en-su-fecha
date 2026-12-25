// Material de emergencia, para cuando src/materiales todavía no está: difuso con la luz común.
import * as THREE from 'three';
import {LUZ_GLSL} from './luz.glsl.js';

export function crearMaterial(ranura, ficha, {textura, instanciada, comunes}) {
	const color = ficha?.color, mapa = typeof color === 'string' ? textura(color) : null;
	const recorte = ficha?.tipo === 'hoja' || ficha?.tipo === 'recortado';
	const uniforms = {...comunes, uMapa: {value: mapa}, uColor: {value: new THREE.Color().fromArray(Array.isArray(color) ? color : [0.35, 0.33, 0.3])}};
	const defines = {...(mapa && {MAPA: 1}), ...(recorte && {RECORTE: 1})};
	const vertexShader = `out vec3 vP, vN;
out vec2 vUv;
void main() {
	mat4 m = modelMatrix;
#ifdef USE_INSTANCING
	m = m * instanceMatrix;
#endif
	vec4 p = m * vec4(position, 1.);
	vP = p.xyz;
	vN = mat3(m) * normal;
	vUv = uv;
	gl_Position = projectionMatrix * viewMatrix * p;
}`;
	const alfa = 'uniform sampler2D uMapa;\nin vec2 vUv;\nvoid recorte() {\n#if defined(RECORTE) && defined(MAPA)\n\tif (texture(uMapa, vUv).a < 0.5) discard;\n#endif\n}';
	const lados = recorte ? THREE.DoubleSide : THREE.FrontSide;
	const material = new THREE.ShaderMaterial({uniforms, defines, vertexShader, glslVersion: THREE.GLSL3, side: lados, fragmentShader: `${LUZ_GLSL}
${alfa}
uniform vec3 uColor;
in vec3 vP, vN;
out vec4 salida;
void main() {
	recorte();
	vec3 n = normalize(vN) * (gl_FrontFacing ? 1. : -1.), albedo = uColor;
#ifdef MAPA
	albedo = texture(uMapa, vUv).rgb;
#endif
	vec3 c = albedo * (irradiancia(vP, n) + luzSol() * max(dot(n, dirSol()), 0.) * sombraSol(vP, n)) / PI;
	salida = vec4(niebla(c, vP), 1.);
}`});
	const sombra = new THREE.ShaderMaterial({uniforms, defines, vertexShader, glslVersion: THREE.GLSL3, side: THREE.DoubleSide, colorWrite: false,
		fragmentShader: `${alfa}\nout vec4 salida;\nvoid main() { recorte(); salida = vec4(1.); }`});
	return {material, sombra, actualizar() {}};
}
