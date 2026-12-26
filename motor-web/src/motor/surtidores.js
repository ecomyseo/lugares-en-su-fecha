// Chorros de agua. Cada gota sigue su parábola en la gráfica (sin nada que calcular aquí): sube, se frena, el viento la aparta y cae.
//   ponerSurtidores(motor, lista) con lista = [{p: [x, y, z], alto, deriva, viento, abre, radio, boca, gotas, grosor}] en ejes del juego.
// alto: metros sobre la boca. viento: grados de brújula hacia donde va. deriva: metros que se aparta al caer lo más menudo.
// abre: metros que se abre en redondo hasta caer (cúpula). radio y boca: corro de bocas del que sale. caida: metros entre la boca y el agua donde cae.
import * as THREE from 'three';
import {LUZ_GLSL as luz, comunes} from './luz.glsl.js';
import {surtidorLago} from '../materiales/index.js';

// Solo se piden a la luz común el ambiente y la niebla: Direct3D no admite leer las sombras del sol en el vértice (X4532) y tira el contexto. Va en agua abierta: al sol.
const VERTICE = /* glsl */`
in float aNum;
uniform vec4 uBoca;                                             // sitio (three) y altura del chorro
uniform vec4 uForma;                                            // deriva x, deriva z, abre, radio del corro
uniform vec4 uGota;                                             // número de bocas, caída, grosor, giro del corro (en bocas)
out vec2 vUv;
out vec3 vLuzG, vP;
out float vA, vSemilla, vRoto;
float azar(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
  const float G = 9.81;
  float id = aNum;
  float vida0 = (sqrt(2.0 * G * uBoca.w) + sqrt(2.0 * G * (uBoca.w + uGota.y))) / G;
  float reloj = uTiempo / vida0 + azar(vec2(id, 3.7));
  float ciclo = floor(reloj), s = fract(reloj);
  vec2 c = vec2(id, mod(ciclo, 977.0));
  float a1 = azar(c), a2 = azar(c + 17.3), a3 = azar(c + 41.9), a4 = azar(c + 71.1), a5 = azar(c + 97.7);
  // la bomba no empuja siempre igual: pulsos cortos y largos
  float nace = uTiempo - s * vida0;
  float pulso = 1.0 + 0.022 * sin(nace * 5.1) + 0.03 * sin(nace * 1.3 + 0.7);
  float menuda = a3 * a3;                                       // 0 gruesa, 1 pulverizada
  float H = uBoca.w * pulso * (1.0 - 0.14 * a4 * a4 - 0.22 * a2 * menuda);
  float v0 = sqrt(2.0 * G * H), t = s * vida0;
  float y = v0 * t - 0.5 * G * t * t, vy = v0 - G * t;
  float cae = max(0.0, t - v0 / G);                             // segundos que lleva cayendo
  // corro de bocas y apertura en redondo
  float giro = uGota.x > 1.5 ? 6.2831853 * (floor(a4 * uGota.x) + uGota.w) / uGota.x : 6.2831853 * a4;
  vec2 dir = vec2(cos(giro), sin(giro));
  float k = t / vida0;
  vec2 lado = dir * (uForma.w + uForma.z * k * (0.82 + 0.36 * a5));
  // al romperse la vena, las gotas se separan
  float rompe = smoothstep(0.12, 0.55, k);
  float g2 = 6.2831853 * a1;
  lado += vec2(cos(g2), sin(g2)) * sqrt(a5) * (0.03 + 0.07 * uBoca.w * rompe * k);
  // el viento se lleva sobre todo lo menudo, a rachas
  float racha = 1.0 + 0.35 * sin(uTiempo * 0.31) + 0.2 * sin(uTiempo * 0.83 + 1.9);
  float tuerce = 0.3 * sin(uTiempo * 0.17);
  vec2 aire = mat2(cos(tuerce), sin(tuerce), -sin(tuerce), cos(tuerce)) * uForma.xy * racha;
  float ligera = 0.72 * menuda * menuda + 0.28 * a2 * a2;       // casi toda el agua cae cerca; lejos llega solo lo pulverizado
  float lleva = pow(k, 1.7) * (0.03 + 0.97 * ligera);
  lado += aire * lleva;
  vec3 w = vec3(uBoca.x + lado.x, uBoca.y + y, uBoca.z + lado.y);
  vec3 vel = vec3((dir.x * uForma.z + aire.x * 1.7 * lleva / max(k, 0.05)) / vida0, vy, (dir.y * uForma.z + aire.y * 1.7 * lleva / max(k, 0.05)) / vida0);

  float d = distance(cameraPosition, w);
  float ancho = uGota.z * (0.45 + 2.6 * rompe * (0.35 + menuda) + 1.5 * min(cae, 1.0) * menuda);
  float largo = ancho + abs(vy) * 0.045 * (1.0 - 0.5 * menuda);
  ancho = max(ancho, d * 0.0009);
  vec3 frente = normalize(cameraPosition - w), eje = normalize(vel + vec3(0.0, 0.02, 0.0));
  vec3 cruz = normalize(cross(eje, frente) + vec3(1e-5));
  w += cruz * position.x * ancho + eje * position.y * largo;

  float bajo = uBoca.y - uGota.y;
  float dentro = step(bajo, w.y) * smoothstep(0.0, 0.015, s);
  vA = dentro * mix(0.50, mix(0.20, 0.085, menuda), rompe) * smoothstep(0.0, 0.5, w.y - bajo + 0.25)
    * mix(1.0, smoothstep(1.02, 0.5, k), menuda * step(0.5, uBoca.w - 6.0));   // en los chorros altos lo menudo se evapora antes de llegar al agua
  vRoto = rompe;
  vSemilla = a5 * 61.0 + a1 * 7.0;
  vUv = position.xy * 2.0;
  vP = w;
  vec3 v = -frente;
  float contra = pow(clamp(dot(v, dirSol()), 0.0, 1.0), 5.0);   // a contraluz el agua se enciende
  vLuzG = (irradiancia(w, vec3(0.0, 1.0, 0.0)) + luzSol() * (0.42 + 1.6 * contra)) / PI;
  gl_Position = vA > 0.0 ? projectionMatrix * viewMatrix * vec4(w, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}
`;

const FRAGMENTO = /* glsl */`
in vec2 vUv;
in vec3 vLuzG, vP;
in float vA, vSemilla, vRoto;
out vec4 colorSalida;
float azar(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ruido(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + 1.0), f.x), f.y);
}
void main() {
  float r = dot(vUv, vUv);
  if (r > 1.0) discard;
  float suave = (1.0 - r) * (1.0 - r);
  // la vena entera arriba se deshace en grumos y gotas
  float grano = ruido(vUv * vec2(3.2, 2.4) + vSemilla), gotas = ruido(vUv * vec2(9.0, 6.0) + vSemilla * 1.7);
  float a = vA * suave * mix(1.0, smoothstep(0.30, 0.72, grano * 0.6 + gotas * 0.5) * 1.7, vRoto);
  a = clamp(a, 0.0, 0.9);
  if (a < 0.003) discard;
  vec3 c = niebla(vec3(0.90, 0.94, 0.97) * vLuzG, vP);
  colorSalida = vec4(c * a, a);
}
`;

export function ponerSurtidores(motor, lista) {
	if (!lista?.length) return null;
	const c = motor.mundo.centro, grupo = new THREE.Group();
	grupo.name = 'surtidores';
	for (const s of lista) {
		const g = new THREE.InstancedBufferGeometry();
		g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0]), 3));
		g.setIndex([0, 1, 2, 0, 2, 3]);
		g.instanceCount = s.gotas || 3000;
		g.setAttribute('aNum', new THREE.InstancedBufferAttribute(Float32Array.from({length: g.instanceCount}, (_, i) => i), 1));
		const rumbo = (s.viento || 0) * Math.PI / 180, deriva = s.deriva || 0, abre = s.abre || 0, caida = s.caida || 0;
		const pos = new THREE.Vector3(s.p[0] - c[0], s.p[2] - c[2], c[1] - s.p[1]);
		const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
			name: 'surtidor', glslVersion: THREE.GLSL3,
			uniforms: {...comunes, uBoca: {value: new THREE.Vector4(pos.x, pos.y, pos.z, s.alto)},
				uForma: {value: new THREE.Vector4(Math.sin(rumbo) * deriva, -Math.cos(rumbo) * deriva, abre, s.radio || 0)},
				uGota: {value: new THREE.Vector4(s.bocas || 1, caida, s.grosor || .14, s.giro || 0)}},
			vertexShader: '#define PI 3.14159265\n' + luz + VERTICE, fragmentShader: 'precision highp float;\n#define PI 3.14159265\n' + luz + FRAGMENTO,
			transparent: true, depthWrite: false, side: THREE.DoubleSide, premultipliedAlpha: true,
			blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
		}));
		const ancho = Math.max(deriva * 1.6, abre * 1.2) + (s.radio || 0) + 2;
		m.geometry.boundingSphere = new THREE.Sphere(pos.clone().setY(pos.y + s.alto / 2), Math.hypot(ancho, s.alto / 2 + 1));
		if (s.lago) surtidorLago.value.set(pos.x + Math.sin(rumbo) * deriva * .22, pos.z - Math.cos(rumbo) * deriva * .22, s.lago, 1);
		m.renderOrder = 200;
		m.name = s.id || 'surtidor';
		// lejos basta con menos gotas: el grueso de cada una no baja de un píxel
		const todas = g.instanceCount;
		m.onBeforeRender = (r, e, camara) => { g.instanceCount = Math.round(todas * Math.min(1, Math.max(.3, 130 / camara.position.distanceTo(pos)))); };
		grupo.add(m);
	}
	motor.escena.add(grupo);
	// también en el espejo del agua (la cámara del reflejo pinta su propia escena)
	const espejo = motor.reflejo?.conj?.escena;
	if (espejo) for (const m of grupo.children) {
		const o = m.clone();
		o.onBeforeRender = m.onBeforeRender;
		espejo.add(o);
	}
	return grupo;
}
