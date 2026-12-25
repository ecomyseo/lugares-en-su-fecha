// Cómo es hoy algo que ha cambiado de forma, dibujado encima de la época: su contorno y lo que ha ganado o perdido. Tecla O.
// Opcional: solo lo usa el juego que traiga zona.hoy = {fichero, nombre}.
//
//   ponerHoy(motor, mandos, {fichero: 'lago_hoy.json', nombre: 'el lago de hoy'});
//
// fichero: {leyenda: [['#color', 'texto']], linea: [[[x, y, z], …]], gana: {p: [x, y, z, …], t: [índices]}, pierde: {…},
// arboles: [[x, y, z, modelo, alto, giro, especie]]}, en metros del juego. Los árboles se pintan con los modelos del propio juego, teñidos de rosa.
// Se pide la primera vez que se enseña.
import * as THREE from 'three';
import { MANDOS } from './hud.js';

const REFERENCIA = 1.45;          // exposición con la que se eligieron los colores
const CSS = `.hoy{position:fixed;right:420px;top:96px;z-index:12;font:14px/1.45 Roboto,"Segoe UI",Arial,sans-serif;color:#ebe6d6;user-select:none;display:flex;flex-direction:column;align-items:flex-end}
.hoy[hidden],.hoy [hidden]{display:none!important}
.hoy button{font:inherit;color:inherit;background:rgba(10,12,20,.72);border:1px solid rgba(235,230,214,.28);border-radius:4px;padding:6px 11px;cursor:pointer}
.hoy button.puesto{background:#cfe0ff;color:#10141f;border-color:#cfe0ff}
.hoy .leyenda{margin:8px 54px 0 0;padding:8px 12px;background:rgba(8,10,18,.8);border-radius:6px;text-align:left;font-size:12.5px}
.hoy .leyenda i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px}
@media (max-height:760px){.hoy{top:78px;font-size:13px}}`;

// la cinta del contorno: medio metro de cerca y, de lejos, lo que haga falta para que se vea
const VERTICE_CINTA = `in vec2 aLado;
void main() {
	vec4 v = viewMatrix * vec4(position, 1.0);
	float ancho = max(.28, -v.z * .0026);
	gl_Position = projectionMatrix * viewMatrix * vec4(position + vec3(aLado.x, 0.0, aLado.y) * ancho, 1.0);
}`;
const VERTICE_TELA = `out vec2 vP;
void main() {
	vP = position.xz;
	vec4 v = viewMatrix * vec4(position, 1.0);
	v.xyz *= .996;                                       // un pelo hacia la cámara: que no se confunda con el suelo
	gl_Position = projectionMatrix * v;
}`;
const TELA = `precision highp float;
in vec2 vP;
uniform vec3 uColor;
uniform float uLuz;
out vec4 colorSalida;
void main() {
	float r = (vP.x + vP.y) / 3.0, w = fwidth(r), raya = smoothstep(.36 - w, .36 + w, abs(fract(r) - .5));
	colorSalida = vec4(uColor * uLuz, mix(.36, .62, mix(raya, .28, clamp(w * 2.0, 0.0, 1.0))));
}`;

const VERTICE_ARBOL = `out vec2 vUv;
out vec3 vN;
void main() {
	vUv = uv;
	vN = normalize(mat3(instanceMatrix) * normal);
	gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0);
}`;
const ARBOL = `precision highp float;
uniform sampler2D mapa;
uniform float uLuz;
in vec2 vUv;
in vec3 vN;
out vec4 colorSalida;
void main() {
	vec4 t = texture(mapa, vUv);
	if (t.a < .4) discard;
	float g = dot(t.rgb, vec3(.3, .6, .1)), l = .7 + .3 * normalize(vN).y;
	colorSalida = vec4((vec3(1.0, .22, .62) * (.16 + g * 3.2) + t.rgb * .5) * l * uLuz, 1.0);
}`;
const CERCA = 90;                 // hasta aquí, árbol entero; más allá, la estampa de lejos

export function ponerHoy(motor, mandos, { fichero, nombre = 'lo de hoy' }) {
  const c = motor.mundo.centro, grupo = new THREE.Group(), uLuz = { value: 1 };
  const mundo = (x, y, z, alza) => [x - c[0], z - c[2] + alza, c[1] - y];
  grupo.name = 'hoy';
  grupo.visible = false;
  motor.escena.add(grupo);

  const poner = (g, opciones) => {
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, transparent: true, depthWrite: false, ...opciones }));
    m.frustumCulled = false;
    grupo.add(m);
    return m;
  };
  function tela({ p, t }, color, nombreMalla) {
    if (!t.length) return;
    const q = new Float32Array(p.length), g = new THREE.BufferGeometry();
    for (let i = 0; i < p.length; i += 3) q.set(mundo(p[i], p[i + 1], p[i + 2], 0.12), i);
    g.setAttribute('position', new THREE.BufferAttribute(q, 3));
    g.setIndex(new THREE.BufferAttribute(Uint32Array.from(t), 1));
    poner(g, { name: nombreMalla, uniforms: { uColor: { value: new THREE.Vector3(...color) }, uLuz }, vertexShader: VERTICE_TELA, fragmentShader: TELA }).renderOrder = 300;
  }
  function cinta(lineas) {
    const pos = [], lado = [], ind = [];
    for (const l of lineas) {
      const n = l.length, base = pos.length / 3;
      for (let i = 0; i < n; i++) {
        const a = l[(i + n - 1) % n], b = l[(i + 1) % n], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / d, ny = (b[0] - a[0]) / d;
        const q = mundo(...l[i], 0.25);
        pos.push(...q, ...q);
        lado.push(nx, -ny, -nx, ny);
        const u = base + i * 2, v = base + (i + 1) % n * 2;
        ind.push(u, u + 1, v, v, u + 1, v + 1);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('aLado', new THREE.Float32BufferAttribute(lado, 2));
    g.setIndex(ind);
    // se ve también a través de árboles y suelo: es la marca, no un objeto
    poner(g, { name: 'hoy_contorno', uniforms: { uLuz }, depthTest: false, vertexShader: VERTICE_CINTA,
      fragmentShader: 'precision highp float;\nuniform float uLuz;\nout vec4 colorSalida;\nvoid main() { colorSalida = vec4(vec3(2.6, .1, 1.1) * uLuz, .92); }' }).renderOrder = 1990;
  }

  // los árboles nuevos: el nivel medio cerca y la estampa lejos, repartidos otra vez cada medio segundo
  const plantas = [];
  function plantar(lista) {
    const porModelo = new Map();
    for (const a of lista) (porModelo.get(a[3]) || porModelo.set(a[3], []).get(a[3])).push(a);
    const base = new THREE.Matrix4(), q = new THREE.Quaternion(), eje = new THREE.Vector3(0, 1, 0), s = new THREE.Vector3(), p = new THREE.Vector3();
    for (const [modelo, arboles] of porModelo) {
      const malla = motor.listas.mallas.find(m => m.nombre === modelo);
      if (!malla) throw new Error('No está el modelo de árbol ' + modelo);
      const alto = malla.lods[0].prims.reduce((v, x) => Math.max(v, x.geo.boundingBox.clone().applyMatrix4(x.local).max.y), 0);
      const niveles = [malla.lods[1], malla.lods.at(-1)].map(l => l.prims.map(prim => {
        const m = new THREE.InstancedMesh(prim.geo, new THREE.ShaderMaterial({ name: 'hoy_arbol', glslVersion: THREE.GLSL3, side: THREE.DoubleSide,
          uniforms: { mapa: prim.material.uniforms.mapa, uLuz }, vertexShader: VERTICE_ARBOL, fragmentShader: ARBOL }), arboles.length);
        m.frustumCulled = false;
        m.count = 0;
        grupo.add(m);
        return { m, local: prim.local };
      }));
      const sitios = arboles.map(([x, y, z, , h, giro]) => {
        const [a, b, d] = mundo(x, y, z, 0);
        return { pos: new THREE.Vector3(a, b, d), m: base.compose(p.set(a, b, d), q.setFromAxisAngle(eje, giro * Math.PI / 180), s.setScalar(h / alto)).clone() };
      });
      plantas.push({ niveles, sitios });
    }
  }
  const m4 = new THREE.Matrix4();
  function repartir() {
    for (const { niveles, sitios } of plantas) for (const [k, nivel] of niveles.entries()) for (const { m, local } of nivel) {
      let n = 0;
      for (const t of sitios) if ((t.pos.distanceTo(motor.camara.position) < CERCA) === (k === 0)) m.setMatrixAt(n++, m4.multiplyMatrices(t.m, local));
      m.count = n;
      m.instanceMatrix.needsUpdate = true;
    }
  }

  const estilo = document.createElement('style'), caja = document.createElement('div'), boton = document.createElement('button'), letrero = document.createElement('div');
  estilo.textContent = CSS;
  document.head.append(estilo);
  caja.className = 'hoy';
  letrero.className = 'leyenda';
  letrero.hidden = true;
  caja.append(boton, letrero);
  document.body.append(caja);
  const rotulo = () => { boton.textContent = `${grupo.visible ? 'Quitar' : 'Mostrar'} ${nombre} (O)`; boton.classList.toggle('puesto', grupo.visible); letrero.hidden = !grupo.visible; };
  rotulo();

  let pedido = null;
  const cargar = () => pedido ||= fetch(fichero, { cache: 'no-cache' }).then(r => {
    if (!r.ok) throw new Error(`${fichero}: ${r.status}`);
    return r.json();
  }).then(d => {
    tela(d.gana, [0.02, 0.75, 2.2], 'hoy_gana');
    tela(d.pierde, [2.3, 0.62, 0.03], 'hoy_pierde');
    cinta(d.linea);
    if (d.arboles?.length) plantar(d.arboles);
    for (const [tinte, texto] of d.leyenda) {
      const l = document.createElement('div'), punto = document.createElement('i');
      punto.style.background = tinte;
      l.append(punto, texto);
      letrero.append(l);
    }
  });
  async function alternar() {
    try {
      await cargar();
    } catch (e) {
      pedido = null;
      console.error(e);
      mandos.hud.decir(`No se ha podido cargar ${nombre}`, 5);
      return;
    }
    grupo.visible = !grupo.visible;
    if (grupo.visible) repartir();
    rotulo();
  }
  boton.onclick = alternar;
  boton.addEventListener('pointerup', () => setTimeout(() => boton.blur()));
  for (const t of ['click', 'mousedown', 'wheel']) caja.addEventListener(t, q => q.stopPropagation());
  addEventListener('keydown', q => {
    if (q.code !== 'KeyO' || q.repeat || mandos.atlas?.abierto || q.ctrlKey || q.metaKey || q.altKey) return;
    alternar();
    q.preventDefault();
  });
  const fila = ['O', `mostrar o quitar ${nombre}, encima del de la época`], f = mandos.hud.ayuda.querySelector('table').insertRow();
  MANDOS.push(fila);
  for (const t of fila) f.insertCell().textContent = t;

  const expo = motor.post.mFinal.uniforms.uExpo;
  let reloj = 0;
  motor.alCada(dt => {
    if (grupo.visible && (reloj += dt) > 0.5) { reloj = 0; repartir(); }
    uLuz.value = REFERENCIA / Math.max(expo.value, 1e-6); caja.hidden = !!mandos.atlas?.abierto || mandos.hud.raiz.hidden;
  });
  return { alternar, grupo };
}
