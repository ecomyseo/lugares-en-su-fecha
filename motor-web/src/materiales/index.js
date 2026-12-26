// Materiales del parque. Contrato:
//   crearMaterial(ranura, ficha, {textura(ruta), instanciada, comunes}) -> {material, sombra, actualizar(t)}
// comunes: los uniformes del motor (luz.glsl.js). Si traen centro {value: Vector3 en ejes del juego} se usa; si no, el motor
// llama a centrar(mundo.centro) una vez. El reflejo plano del lago lo lee reflejoAgua() de la luz.
import * as THREE from 'three';
import { LUZ_GLSL as luz } from '../motor/luz.glsl.js';
import { VERTICE, COMUN } from './glsl.js';
import { SUPERFICIE, VENTANA, VIDRIO } from './superficie.js';
import { SUELO } from './suelo.js';
import { HOJA, BRIZNA } from './hoja.js';
import { AGUA } from './agua.js';
import { CRISTALERA } from './cristalera.js';
import { leerHierba } from './hierba.js';

export { crearHierba, leerZonas } from './hierba.js';

// ------------------------------------------------------------------ texturas propias (se esperan al importar el módulo)
const cargador = new THREE.TextureLoader();
async function propia(nombre, color) {
  const t = await cargador.loadAsync(new URL('tex/' + nombre, import.meta.url).href);
  t.flipY = false;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const [ruidos, hojasT, arbolado, olas, terreno] = await Promise.all(
  [propia('ruidos.png'), propia('hojas.png', true), propia('arbolado.png'), propia('olas.png'), leerHierba()]);
arbolado.wrapS = arbolado.wrapT = THREE.ClampToEdgeWrapping;

const cota = (() => {
  const { lado, cota: c } = terreno;
  const d = new Uint16Array(lado * lado);
  for (let i = 0; i < d.length; i++) d[i] = THREE.DataUtils.toHalfFloat(c[i] / 100);
  const t = new THREE.DataTexture(d, lado, lado, THREE.RedFormat, THREE.HalfFloatType);
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
})();

const unPixel = (r, g, b) => {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1);
  t.needsUpdate = true;
  return t;
};
const blanco = unPixel(255, 255, 255);
const tiempo = { value: 0 };
const limite = { value: 21 };
const CENTRO = { value: new THREE.Vector3(45, -50, 0) };          // si el motor no pasa comunes.centro, debe llamar a centrar()
// la máscara de copas es de Central Park: en los demás mundos repartía hojarasca y manchas al azar
const enParque = c => Math.abs(c.x - 45) < 1 && Math.abs(c.y + 50) < 1;
// el chorro que cae en el lago: (x, z) de three, radio de la espuma y 1 si lo hay. Lo pone motor/surtidores.js
export const surtidorLago = { value: new THREE.Vector4() };
export const centrar = ([x, y, z]) => CENTRO.value.set(x, y, z);

// ------------------------------------------------------------------ sombra
const FRAG_SOMBRA = /* glsl */`
precision highp float;
in vec2 vUv;
out vec4 colorSalida;
#ifdef RECORTADO
uniform sampler2D mapa;
#endif
void main() {
  #ifdef PELADO
    if (vUv.y < 0.875) discard;
  #endif
  #ifdef RECORTADO
    if (texture(mapa, vUv).a < 0.33) discard;
  #endif
  colorSalida = vec4(gl_FragCoord.z);
}
`;

// lejos: niveles de detalle que solo se ven a distancia; sin relieve ni mapa de rugosidad, que allí no se distinguen y cuestan dos lecturas
export function crearMaterial(ranura, ficha, { textura, comunes = {}, lejos = false }) {
  // los cristales de coche sin foto: la luneta es vidrio y la luna, un negro pulido
  if (ficha.tipo === 'cristal') ficha = { ...ficha, tipo: 'vidrio', color: [0.02, 0.028, 0.03], rugosidad: 0.05 };
  if (ficha.tipo === 'luna') ficha = { ...ficha, tipo: 'opaco', rugosidad: 0.14 };
  const tipo = ficha.tipo ?? 'opaco';
  const tex = v => textura(`${ficha.pieza}/${v}`);
  const u = { ...comunes, centro: comunes.centro ?? CENTRO, tiempo, limite, ruidos: { value: ruidos } };
  const def = {};
  const opciones = {};
  let cuerpo;

  const lista = typeof ficha.color !== 'string';
  const rgb = ficha.tinte ?? [1, 1, 1];
  const color = lista ? (ficha.color ?? [0.35, 0.35, 0.35]) : [1, 1, 1];
  u.tinte = { value: new THREE.Color(color[0] * rgb[0], color[1] * rgb[1], color[2] * rgb[2]) };
  const rug = ficha.rugosidad ?? (tipo === 'vidrio' ? 0.12 : 0.8);
  u.rugosidad = { value: typeof rug === 'string' ? 1 : rug };
  u.metal = { value: ficha.metal ?? 0 };
  u.variacion = { value: ficha.variacion ?? 0 };
  if (ficha.color_vertice) { def.COLOR_VERTICE = ''; opciones.vertexColors = true; }

  if (tipo === 'suelo') {
    cuerpo = SUELO;
    if (/cesped|pradera|green|bosque|tierra|arena/.test(ranura)) def.BLANDO = '';
    opciones.vertexColors = true;
    const t = (lado, sufijo) => ({ value: tex(`tex/${ficha[lado]}${sufijo}.png`) });
    Object.assign(u, { Aa: t('a', ''), An: t('a', '_n'), Ar: t('a', '_r'), Ba: t('b', ''), hojasT: { value: hojasT }, arbolado: { value: enParque(u.centro.value) ? arbolado : unPixel(0, 0, 0) } });
    for (const [k, v] of Object.entries({ ea: 2, eb: 2, me: 0.4, grietas: 0, hojas: 1, hojarasca: 0, macro: 1, fuerza: 1, pinta: 0 }))
      u[k] = { value: ficha[k] ?? v };
    if (typeof ficha.desgaste === 'string') {
      const [ox, oy, ux, uy, s0, s1, t0, t1] = ficha.desgaste_marco;
      def.DESGASTE = '';
      u.desgaste = { value: tex(ficha.desgaste) };
      u.desMarco = { value: new THREE.Vector4(ox, oy, ux, uy) };
      u.desCaja = { value: new THREE.Vector4(s0, t0, 1 / (s1 - s0), 1 / (t1 - t0)) };
    }
  } else if (tipo === 'agua') {
    cuerpo = AGUA;
    u.olas = { value: olas };
    const c = ficha.color ?? [0.022, 0.034, 0.02];
    u.tinte = { value: new THREE.Color(...(Array.isArray(c) ? c : [0.022, 0.034, 0.02])) };
    u.tinte.value.multiplyScalar(1.3);
    u.rugosidad = { value: 0.05 };
    u.uSurtidor = surtidorLago;
    if (ranura === 'beth_agua') def.FUENTE = '';
    else if (enParque(u.centro.value)) {                         // el mapa de cotas es el de Central Park: en los demás mundos ensuciaba el agua de limo
      def.COTA = '';
      u.cota = { value: cota };
      u.cotaCaja = { value: new THREE.Vector3(terreno.x0, terreno.y0, terreno.lado) };
    }
  } else if (tipo === 'hierba') {
    cuerpo = BRIZNA;
    def.HIERBA = def.LUZ_VERTICE = '';
    if (ficha.segada) def.SEGADA = '';
    opciones.vertexColors = true;
    opciones.side = THREE.DoubleSide;
    u.arbolado = { value: enParque(u.centro.value) ? arbolado : unPixel(0, 0, 0) };
    u.transluz = { value: 0.9 };
  } else if (tipo === 'vidrio') {
    cuerpo = VIDRIO;
    if (/chorro/.test(ranura)) def.CHORRO = '';
    Object.assign(opciones, { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, premultipliedAlpha: true });
  } else if (tipo === 'cristalera') {
    cuerpo = CRISTALERA;
    opciones.side = THREE.DoubleSide;
    if (ficha.tienda) def.TIENDA = '';
  } else if (tipo === 'ventana') {
    cuerpo = VENTANA;
    opciones.side = THREE.DoubleSide;
    u.mapa = { value: lista ? blanco : tex(ficha.color) };
    u.mapaRugosidad = { value: typeof rug === 'string' ? tex(rug) : blanco };
  } else {
    // opaco, recortado, hoja, emisivo; lo que no se conozca (coche, luna, cristal) se pinta como opaco
    u.mapa = { value: lista ? blanco : tex(ficha.color) };
    if (typeof ficha.normal === 'string' && (!lejos || ficha.lamina)) { def.NORMAL = ''; u.mapaNormal = { value: tex(ficha.normal) }; }
    if (tipo === 'hoja') {
      cuerpo = HOJA;
      def.VIENTO = def.LUZ_VERTICE = '';
      u.transluz = { value: ficha.transluz ?? 0.8 };
      u.chispa = { value: ficha.chispa ?? 0 };
      if (ficha.lamina && 'NORMAL' in def) def.LAMINA = '';
      opciones.side = THREE.DoubleSide;
    } else {
      cuerpo = SUPERFICIE;
      if (typeof rug === 'string' && lejos) u.rugosidad = { value: 0.8 };
      else if (typeof rug === 'string') { def.RUGOSIDAD = ''; u.mapaRugosidad = { value: tex(rug) }; }
      if (tipo === 'recortado') def.RECORTADO = '';
      opciones.side = THREE.DoubleSide;                          // una cara mal orientada no puede ser un agujero; superficie.js le da la vuelta a la normal
      // obra y piedra de los edificios (lo que ya pide manchas grandes): suciedad de calle y relieve fino. Vehículos, gente, rótulos y metal, no
      const fachada = ficha.fachada ?? (tipo === 'opaco' && (ficha.variacion ?? 0) > 0 && !(ficha.metal > 0.3) && !/^(vehiculos|gente|vegetacion|suelo)$/.test(ficha.pieza ?? '') ? 1 : 0);
      if (fachada && !lejos) def.FACHADA = Number(fachada).toFixed(2);
      if (tipo === 'emisivo') { def.EMISIVO = ''; u.intensidad = { value: ficha.intensidad ?? 1.5 }; }
      else u.intensidad = { value: 0 };
      const barniz = ficha.barniz ?? (ficha.pieza === 'vehiculos' && tipo === 'opaco' && /coche|furgon|camion|taxi|autobus|vehic|pintura/.test(ranura) ? 1 : 0);
      if (barniz && !lejos) { def.BARNIZ = ''; u.barniz = { value: barniz }; }
      if (typeof ficha.pintura === 'string') { def.PINTURA = ''; u.mapaPintura = { value: tex(ficha.pintura) }; }
      if (typeof ficha.detalle === 'string' && !lejos) {
        def.DETALLE = '';
        u.detalle = { value: tex(ficha.detalle) };
        u.detalleNormal = { value: typeof ficha.detalle_normal === 'string' ? tex(ficha.detalle_normal) : unPixel(128, 128, 255) };
        u.detalleMetros = { value: ficha.detalle_m ?? 2 };
        u.detalleFuerza = { value: ficha.detalle_fuerza ?? 0.8 };
      }
    }
  }

  const material = new THREE.ShaderMaterial({
    name: ranura, glslVersion: THREE.GLSL3, uniforms: u, defines: def,
    vertexShader: 'LUZ_VERTICE' in def ? '#define PI 3.14159265\n' + luz + VERTICE : VERTICE, fragmentShader: COMUN.replace('#define PI 3.14159265', '#define PI 3.14159265\n' + luz) + cuerpo,
    ...opciones,
  });
  // las sombras se guardan: sin viento. Lo translúcido, el agua y las briznas no dan sombra (null)
  const recorte = tipo === 'hoja' || tipo === 'recortado';
  const sombra = tipo === 'vidrio' || tipo === 'agua' || tipo === 'hierba' ? null : new THREE.ShaderMaterial({
    name: ranura + '_sombra', glslVersion: THREE.GLSL3, uniforms: recorte ? { mapa: u.mapa, tiempo, limite } : { tiempo, limite },
    defines: recorte ? { RECORTADO: '' } : {}, vertexShader: VERTICE, fragmentShader: FRAG_SOMBRA,
    side: THREE.DoubleSide,
  });
  return { material, sombra, actualizar: t => { tiempo.value = t; } };
}
