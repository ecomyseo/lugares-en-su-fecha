// Reflejos de calle: panoramas de la propia calle, tomados una vez al arrancar cada pocos metros por su eje. Los vidrios, las carrocerías
// y lo mojado reflejan así la acera de enfrente y no solo el cielo. El sombreador corrige la perspectiva con el cajón de la calle (luz.glsl.js).
// Se enciende con luz.json: marco.calle = {desde, hasta, paso, mitad} (metros a lo largo del eje; mitad: del eje a la fachada).
import * as THREE from 'three';
import {comunes} from './luz.glsl.js';
import {Conjunto} from './escena.js';

const LADO = 512, CARA = 384, OJO = 5;
const ARRIBA = [[0, -1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0], [0, -1, 0]];
const MIRA = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];

/** cota(s): altura del suelo en el eje, relativa al centro. Devuelve cuántos panoramas ha hecho. */
export function tomarReflejos(renderer, mundo, cupula, marco, cota) {
	const c = marco?.calle;
	if (!c) return 0;
	const n = Math.min(48, Math.floor((c.hasta - c.desde) / c.paso) + 1);
	const conj = new Conjunto(mundo, 'reflejo'), cielo = new THREE.Scene(), cam = new THREE.PerspectiveCamera(90, 1, 0.3, 3000);
	const cubo = new THREE.WebGLCubeRenderTarget(CARA, {type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter});
	const capas = new THREE.WebGLArrayRenderTarget(LADO, LADO, n, {type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat, depthBuffer: false,
		generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter});
	const cup = cupula.clone(), disco = cupula.material.uniforms.uDisco.value;
	cielo.add(cup);
	cupula.material.uniforms.uDisco.value = 0;
	comunes.uCalle.value.w = 0;                                   // al tomarlos no se leen a sí mismos

	// de cubo a octaedro, con la Y arriba
	const plano = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
		glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: {uCubo: {value: cubo.texture}},
		vertexShader: 'out vec2 q;\nvoid main() { q = position.xy; gl_Position = vec4(position.xy, 0., 1.); }',
		fragmentShader: `uniform samplerCube uCubo;
in vec2 q;
out vec4 salida;
void main() {
	vec3 d = vec3(q.x, 1. - abs(q.x) - abs(q.y), q.y);
	if (d.y < 0.) d.xz = (1. - abs(d.zx)) * vec2(d.x < 0. ? -1. : 1., d.z < 0. ? -1. : 1.);
	salida = vec4(min(textureLod(uCubo, normalize(d), 0.).rgb, vec3(60.)), 1.);
}`}));
	plano.frustumCulled = false;
	const hoja = new THREE.Scene(), frustum = new THREE.Frustum(), m = new THREE.Matrix4(), mira = new THREE.Vector3();
	hoja.add(plano);

	for (let i = 0; i < n; i++) {
		const s = c.desde + i * c.paso;
		cam.position.set(marco.origen[0] + s * marco.cos, cota(s) + OJO, -(marco.origen[1] + s * marco.sen));
		for (let k = 0; k < 6; k++) {
			cam.up.fromArray(ARRIBA[k]);
			cam.lookAt(mira.fromArray(MIRA[k]).add(cam.position));
			cam.updateMatrixWorld();
			frustum.setFromProjectionMatrix(m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
			conj.llenar({frustum, ojo: cam.position, minimo: 46, radioMin: 0.4});
			renderer.setRenderTarget(cubo, k);
			renderer.clear();
			renderer.render(conj.escena, cam);
			renderer.render(cielo, cam);
		}
		renderer.setRenderTarget(capas, i);
		renderer.render(hoja, cam);
	}
	renderer.setRenderTarget(null);
	cupula.material.uniforms.uDisco.value = disco;
	conj.soltar();
	cubo.dispose();
	plano.material.dispose();
	comunes.uCalleCapas.value = capas.texture;
	comunes.uCalle.value.set(c.desde, c.paso, c.mitad, n);
	return n;
}
