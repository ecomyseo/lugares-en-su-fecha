// Árboles señalados: un círculo en el pie y, con la tecla B, un icono con flecha encima, que se ve desde el aire y a través de las copas.
// Opcional: solo lo usa el juego que traiga zona.anillos.
//
//   ponerAnillos(motor, mandos, {nombre, leyenda: [['#c22', 'texto']], radio, colores: {rojo: [r, g, b] lineal}, lista: [[x, y, z, 'rojo', alto]]});
//
// Coordenadas del juego; z, la del suelo; alto, el del árbol (0 si no hay). «amarillo» se dibuja más pequeño: es lo supuesto.
import * as THREE from 'three';
import { MANDOS } from './hud.js';

const REFERENCIA = 1.45;          // exposición con la que se eligieron los colores

const CSS = `.anillos{position:fixed;right:236px;top:96px;z-index:12;font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;color:#ebe6d6;user-select:none;text-align:right}
.anillos[hidden],.anillos [hidden]{display:none!important}
.anillos button{font:inherit;color:inherit;background:rgba(10,12,20,.72);border:1px solid rgba(235,230,214,.28);border-radius:4px;padding:6px 11px;cursor:pointer}
.anillos button.puesto{background:#cfe0ff;color:#10141f;border-color:#cfe0ff}
.anillos .leyenda{margin-top:8px;padding:8px 12px;background:rgba(8,10,18,.8);border-radius:6px;text-align:left;font-size:12.5px}
.anillos .leyenda i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px}
@media (max-height:760px){.anillos{top:78px;font-size:13px}}`;

const VERTICE_ICONO = `in vec4 aSitio;
in vec4 aColor;
out vec2 vP;
out vec3 vC;
void main() {
	vP = position.xy;
	vC = aColor.rgb;
	vec4 v = modelViewMatrix * vec4(aSitio.xyz, 1.0), c = projectionMatrix * v;
	// en fracción de la altura de la pantalla: grande de cerca, sin bajar nunca de lo que se distingue
	float s = clamp(3.4 / max(-v.z * .5, 1.0), aColor.a * .55, aColor.a);
	// la punta de la flecha cae en el sitio
	c.xy += vec2(position.x * projectionMatrix[0][0] / projectionMatrix[1][1], position.y + 1.0) * s * c.w;
	// andando, los supuestos de lejos no se enseñan: se amontonarían en el horizonte
	if (aSitio.w > .5 && -v.z > 260.0 && cameraPosition.y - aSitio.y < 22.0) c = vec4(0.0, 0.0, 2.0, 1.0);
	gl_Position = c;
}`;
const ICONO = `precision highp float;
in vec2 vP;
in vec3 vC;
uniform float uLuz;
out vec4 colorSalida;
float forma(vec2 p, float m) {                       // disco y, debajo, la flecha que apunta al árbol
	float disco = length(p - vec2(0.0, .5)) - (.5 - m);
	float palo = max(abs(p.x) - (.15 - m * .8), max(p.y - .1, -p.y - .5));
	float punta = max(dot(vec2(abs(p.x), p.y + 1.0 - m * 1.7), normalize(vec2(.62, -.4))), p.y + .38 + m * .7);
	return min(disco, min(palo, punta));
}
float hoja(vec2 p) {                                 // hoja en estrella de cinco puntas, con su rabillo
	float a = atan(p.x, p.y), k = 6.2831853 / 5.0, b = abs(mod(a + k * .5, k) - k * .5);
	float r = length(p), e = r * cos(b) + r * sin(b) * 1.75 - .34;
	return min(e, max(abs(p.x) - .035, max(p.y, -p.y - .38)));
}
void main() {
	float w = fwidth(vP.y) * .9, d = forma(vP, 0.0);
	float fuera = 1.0 - smoothstep(-w, w, d);
	if (fuera < .01) discard;
	float dentro = 1.0 - smoothstep(-w, w, forma(vP, .07)), h = 1.0 - smoothstep(-w, w, hoja(vP - vec2(0.0, .5)));
	colorSalida = vec4(mix(mix(vec3(.01), vC, dentro), vec3(2.6), h) * uLuz, fuera);
}`;

export function ponerAnillos(motor, mandos, { nombre = 'Árboles señalados', leyenda = [], radio = 1.8, colores, lista }) {
  if (!lista?.length) return null;
  const c = motor.mundo.centro, m4 = new THREE.Matrix4(), n = lista.length;
  const color = new Float32Array(n * 3), sitio = new Float32Array(n * 4), pinta = new Float32Array(n * 4);
  // los supuestos primero: los identificados quedan encima
  const orden = [...lista].sort((a, b) => (b[3] === 'amarillo') - (a[3] === 'amarillo'));
  const g = new THREE.TorusGeometry(radio, 0.09, 6, 40).rotateX(Math.PI / 2);
  const uLuz = { value: 1 };
  const pies = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({
    name: 'anillos', glslVersion: THREE.GLSL3, uniforms: { uLuz },
    vertexShader: 'in vec3 aColor;\nout vec3 vN, vC;\nvoid main() { vN = normal; vC = aColor; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
    fragmentShader: 'precision highp float;\nin vec3 vN, vC;\nuniform float uLuz;\nout vec4 colorSalida;\nvoid main() { colorSalida = vec4(vC * (.65 + .35 * normalize(vN).y) * uLuz, 1.0); }',
  }), n);
  orden.forEach(([x, y, z, k, alto = 0], i) => {
    if (!colores[k]) throw new Error('anillo sin color: ' + k);
    pies.setMatrixAt(i, m4.makeTranslation(x - c[0], z - c[2] + 0.07, c[1] - y));
    color.set(colores[k], i * 3);
    sitio.set([x - c[0], z - c[2] + alto + 0.8, c[1] - y, k === 'amarillo' ? 1 : 0], i * 4);
    pinta.set([...colores[k], k === 'amarillo' ? 0.036 : 0.062], i * 4);
  });
  g.setAttribute('aColor', new THREE.InstancedBufferAttribute(color, 3));
  pies.name = 'anillos';
  pies.computeBoundingSphere();
  motor.escena.add(pies);

  const gi = new THREE.InstancedBufferGeometry();
  gi.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  gi.setIndex([0, 1, 2, 0, 2, 3]);
  gi.instanceCount = n;
  gi.setAttribute('aSitio', new THREE.InstancedBufferAttribute(sitio, 4));
  gi.setAttribute('aColor', new THREE.InstancedBufferAttribute(pinta, 4));
  const iconos = new THREE.Mesh(gi, new THREE.ShaderMaterial({ name: 'iconos', glslVersion: THREE.GLSL3, uniforms: { uLuz },
    vertexShader: VERTICE_ICONO, fragmentShader: ICONO, transparent: true, depthTest: false, depthWrite: false }));
  iconos.name = 'iconos de árboles';
  iconos.frustumCulled = false;
  iconos.renderOrder = 2000;
  iconos.visible = false;
  motor.escena.add(iconos);

  const estilo = document.createElement('style'), boton = document.createElement('button');
  estilo.textContent = CSS;
  document.head.append(estilo);
  const caja = document.createElement('div'), letrero = document.createElement('div');
  caja.className = 'anillos';
  letrero.className = 'leyenda';
  for (const [tinte, texto] of leyenda) {
    const l = document.createElement('div'), punto = document.createElement('i');
    punto.style.background = tinte;
    l.append(punto, texto);
    letrero.append(l);
  }
  caja.append(boton, letrero);
  document.body.append(caja);
  const poner = v => {
    iconos.visible = v;
    boton.classList.toggle('puesto', v);
    boton.textContent = `${v ? 'Quitar' : 'Mostrar'} ${nombre} (B)`;
    letrero.hidden = !v || !leyenda.length;
  };
  poner(false);
  boton.onclick = () => poner(!iconos.visible);
  boton.addEventListener('pointerup', () => setTimeout(() => boton.blur()));
  for (const t of ['click', 'mousedown', 'wheel']) caja.addEventListener(t, q => q.stopPropagation());
  addEventListener('keydown', q => {
    if (q.code !== 'KeyB' || q.repeat || mandos.atlas?.abierto || q.ctrlKey || q.metaKey || q.altKey) return;
    poner(!iconos.visible);
    q.preventDefault();
  });
  const fila = ['B', `mostrar o quitar ${nombre}: icono y flecha encima de cada uno`], f = mandos.hud.ayuda.querySelector('table').insertRow();
  MANDOS.push(fila);
  for (const t of fila) f.insertCell().textContent = t;
  // mismo brillo en pantalla de día, de noche y a la sombra
  const expo = motor.post.mFinal.uniforms.uExpo;
  motor.alCada(() => { uLuz.value = REFERENCIA / Math.max(expo.value, 1e-6); caja.hidden = !!mandos.atlas?.abierto || mandos.hud.raiz.hidden; });
  return { poner, pies, iconos, uLuz };
}
