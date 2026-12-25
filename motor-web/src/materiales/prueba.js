// Banco de pruebas de los materiales con la luz del motor (luz.glsl.js) y una iluminación montada aquí: cielo, sondas y sombra.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { comunes } from '../motor/luz.glsl.js';
import { crearMaterial, crearHierba, centrar } from './index.js';

const JUEGO = '/central-park-1981/salida/';
const CENTRO = [45, -50, 17];
const q = new URLSearchParams(location.search), vista = q.get('v') ?? 'piezas';
centrar(CENTRO);

const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
R.setSize(innerWidth, innerHeight, false);
document.body.append(R.domElement);
R.debug.checkShaderErrors = true;
const escena = new THREE.Scene(), camara = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.05, 2000);

// ---------------------------------------------------------------- luz: sol de la hora del juego
const az = 223.07 * Math.PI / 180, alt = 26.3 * Math.PI / 180;
const dirSol = new THREE.Vector3(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt));
comunes.uDirSol.value.copy(dirSol);
comunes.uLuzSol.value.set(6.0, 4.9, 3.5);
comunes.uNiebla.value.w = 0.0002;

const cuboRT = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const cieloEsc = new THREE.Scene();
cieloEsc.add(new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), new THREE.ShaderMaterial({
  side: THREE.BackSide,
  vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'varying vec3 d; void main(){ vec3 n = normalize(d); vec3 c = mix(vec3(0.75, 0.86, 1.0), vec3(0.22, 0.40, 0.82), pow(max(n.y, 0.0), 0.5));'
    + ' if (n.y < 0.06) c = mix(vec3(0.11, 0.09, 0.05), c, smoothstep(-0.02, 0.06, n.y)); gl_FragColor = vec4(c * 0.95, 1.0); }',
})));
new THREE.CubeCamera(0.1, 100, cuboRT).update(R, cieloEsc);
comunes.uCielo.value = cuboRT.texture;
escena.background = cuboRT.texture;

// una rejilla de sondas uniforme: E(n) = a + b·n en ejes del juego (b.z = arriba)
{
  const arriba = [1.5, 1.95, 2.8], abajo = [0.75, 0.62, 0.40], d = new Uint16Array(2 * 2 * 6 * 4);
  for (let c = 0; c < 3; c++) for (let i = 0; i < 8; i++) {
    const o = (c * 8 + i) * 4;
    d.set([(arriba[c] + abajo[c]) / 2, 0, 0, (arriba[c] - abajo[c]) / 2].map(THREE.DataUtils.toHalfFloat), o);
  }
  const { uDirSol: s, uLuzSol: l, uNiebla: n } = comunes, antes = [s.value.clone(), l.value.clone(), n.value.clone()];
  const { ponerSondas } = await import('../motor/luz.js');
  ponerSondas({ luz: null, rejillas: [{ origen: [-300, -300, -20], paso: [600, 600, 200], n: [2, 2, 2], datos: d }] });
  [s.value, l.value, n.value] = antes;
}

// ---------------------------------------------------------------- texturas y materiales
const esperas = [], texs = new Map(), fichas = {}, materiales = new Map();
const LADO = +(q.get('lado') ?? 1024);
function textura(ruta) {
  if (texs.has(ruta)) return texs.get(ruta);
  const t = new THREE.Texture();
  t.flipY = false;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.anisotropy = 8;
  if (!/_(n|r)\.png$/.test(ruta)) t.colorSpace = THREE.SRGBColorSpace;
  esperas.push(fetch(JUEGO + ruta).then(r => { if (!r.ok) throw new Error('falta ' + ruta); return r.blob(); })
    .then(async b => {
      const o = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
      let img = await createImageBitmap(b, o);
      if (img.width > LADO) img = await createImageBitmap(img, { ...o, resizeWidth: LADO, resizeHeight: img.height * LADO / img.width, resizeQuality: 'high' });
      t.image = img;
      t.needsUpdate = true;
    }));
  texs.set(ruta, t);
  return t;
}
for (const p of ['bethesda', 'suelo', 'arboles', 'sur', 'cesped', 'edificios', 'mobiliario', 'arcos', 'vehiculos']) {
  const d = await (await fetch(JUEGO + p + '/materiales.json')).json();
  for (const [n, f] of Object.entries(d)) fichas[n] = { ...f, pieza: p };
}
function material(ranura) {
  if (!materiales.has(ranura)) {
    if (!fichas[ranura]) throw new Error('ranura desconocida ' + ranura);
    materiales.set(ranura, crearMaterial(ranura, fichas[ranura], { textura, comunes }));
  }
  return materiales.get(ranura);
}

// ---------------------------------------------------------------- objetos
const sombras = [];
function poner(geo, ranura, matrices) {
  if (geo.getAttribute('color') === undefined && (fichas[ranura].color_vertice || ['suelo', 'hierba'].includes(fichas[ranura].tipo))) {
    const n = geo.getAttribute('position').count;
    geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  }
  const m = material(ranura), o = new THREE.InstancedMesh(geo, m.material, matrices.length);
  matrices.forEach((x, i) => o.setMatrixAt(i, x));
  o.frustumCulled = false;
  escena.add(o);
  sombras.push([o, m.sombra]);
  return o;
}
const M = (x, y, z, giro = 0, e = 1) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z),
  new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), giro), new THREE.Vector3(e, e, e));
// coordenadas del juego → mundo de three
const J = (x, y, z) => new THREE.Vector3(x - CENTRO[0], z - CENTRO[2], CENTRO[1] - y);
const cargador = new GLTFLoader();
async function pieza(carpeta, malla, sitios) {
  const g = await cargador.loadAsync(`${JUEGO}${carpeta}/${malla}.glb`);
  g.scene.updateMatrixWorld(true);
  const lista = [];
  g.scene.traverse(o => { if (o.isMesh) lista.push(o); });
  for (const o of lista)
    poner(o.geometry.clone().applyMatrix4(o.matrixWorld), o.material.name,
      sitios.map(([x, y, z, giro = 0, e = 1]) => { const p = J(x, y, z); return M(p.x, p.y, p.z, giro * Math.PI / 180, e); }));
}
function plano(ranura, x, y, z, ancho, fondo, metrosUv) {
  const g = new THREE.PlaneGeometry(ancho, fondo).rotateX(-Math.PI / 2);
  const uv = g.getAttribute('uv');
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * ancho / metrosUv, uv.getY(i) * fondo / metrosUv);
  return poner(g, ranura, [M(x, y, z)]);
}

const BETH = [34.1, -81.2, 17.6, -14.5];
const tapas = [];                 // solo proyectan sombra
let hierba = null;

async function esferas(ranuras) {
  camara.fov = 40;
  const col = 7, filas = Math.ceil(ranuras.length / col);
  ranuras.forEach((r, i) => {
    const x = (i % col - (col - 1) / 2) * 2.5, z = (Math.floor(i / col) - (filas - 1) / 2) * 3.2;
    const esf = new THREE.SphereGeometry(0.55, 48, 32);
    const uv = esf.getAttribute('uv');
    for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * 3, uv.getY(k) * 1.5);
    poner(esf, r, [M(x - 0.55, 0.6, z)]);
    poner(new THREE.PlaneGeometry(1.1, 1.1).rotateX(-0.5), r, [M(x + 0.65, 0.6, z)]);
    // mitad izquierda al sol, mitad derecha de cada pareja a la sombra
  });
  plano('beth_losa', 0, 0, 0, 30, 30, 2);
  camara.position.set(0, filas * 3.1 + 3, filas * 2.6 + 4);
  camara.lookAt(0, 0, 0.6);
  // toldo que sombrea la columna derecha
  const tapa = new THREE.Mesh(new THREE.PlaneGeometry(5.0, filas * 3.4).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  tapa.position.set(6.4, 0.6, 0).addScaledVector(dirSol, 9);
  tapas.push(tapa);
}

const V = {
  extras: () => {
    fichas.x_detalle = { ...fichas.beth_sillar, detalle: 'tex/sillar.png', detalle_normal: 'tex/sillar_n.png', detalle_m: 0.6 };
    return esferas(['x_detalle', 'veh_cristal', 'veh_vidrio', 'mob_calle_luz', 'sur_cristal', 'arcos_pintada', 'mob_malla', 'carroceria', 'arcos_hiedra', 'ed_arbol', 'ed_muro', 'ed_lejos', 'sur_bronce_verde', 'sur_agua']);
  },
  esferas1: () => esferas(['beth_sillar', 'beth_moldura', 'beth_talla', 'beth_granito', 'beth_caliza', 'beth_ladrillo', 'beth_losa', 'beth_bronce', 'beth_fundicion',
    'beth_hierro', 'beth_banco', 'beth_viga', 'beth_minton_a', 'beth_minton_b', 'beth_asfalto', 'beth_tela', 'beth_est_angel', 'beth_chorro', 'arb_corteza', 'sur_ladrillo', 'sur_dorado']),
  esferas2: () => esferas(['suelo_cesped', 'suelo_pradera', 'suelo_tierra', 'suelo_bosque', 'suelo_asfalto', 'suelo_carril', 'suelo_senda', 'suelo_hormigon', 'suelo_roca',
    'suelo_herradura', 'suelo_arena', 'suelo_hex', 'arb_hoja', 'arb_hoja2', 'arb_lejos', 'arb_hojarasca', 'sur_vidrio', 'sur_luz', 'sur_malla', 'ed_ventana', 'beth_agua']),
  async piezas() {
    for (const m of ['bethesda_arcada', 'bethesda_balaustradas', 'bethesda_escalinata_o', 'bethesda_escalinata_e', 'bethesda_escalinata_c', 'bethesda_plaza', 'bethesda_fuente', 'bethesda_agua', 'bethesda_chorros'])
      await pieza('bethesda', m, [BETH]);
    await pieza('bethesda', 'bethesda_angel', [[48.206, -31.447, 24.07, 255.5]]);
    await pieza('arboles', 'olmo_a', [[0, -20, 17, 40], [95, -40, 17, 200, 0.9], [20, 20, 17, 0, 1.1]]);
    plano('suelo_cesped', 0, -0.6, 0, 500, 500, 3);
    camara.position.copy(J(16, -96, 27));
    camara.lookAt(J(48, -33, 19));
  },
  async fuente() {
    for (const m of ['bethesda_plaza', 'bethesda_fuente', 'bethesda_agua', 'bethesda_chorros']) await pieza('bethesda', m, [BETH]);
    await pieza('bethesda', 'bethesda_angel', [[48.206, -31.447, 24.07, 255.5]]);
    camara.position.copy(J(39, -44, 20.3));
    camara.lookAt(J(48.5, -31, 19.8));
  },
  async bronce() {
    await pieza('bethesda', 'bethesda_angel', [[48.206, -31.447, 24.07, 255.5]]);
    await pieza('bethesda', 'bethesda_fuente', [BETH]);
    camara.fov = 32;
    camara.position.copy(J(45.5, -35.5, 25.4));
    camara.lookAt(J(48.2, -31.4, 25.2));
  },
  async balaustrada() {
    for (const m of ['bethesda_arcada', 'bethesda_balaustradas', 'bethesda_escalinata_o', 'bethesda_escalinata_e', 'bethesda_plaza']) await pieza('bethesda', m, [BETH]);
    camara.position.copy(J(+(q.get('x') ?? 30), +(q.get('y') ?? -70), +(q.get('z') ?? 19.2)));
    camara.lookAt(J(+(q.get('mx') ?? 24), +(q.get('my') ?? -84), +(q.get('mz') ?? 19.6)));
  },
  async sillar() {                  // a dos metros de la piedra, al sol
    await V.balaustrada();
    camara.fov = 50;
  },
  async olmo() {
    await pieza('arboles', 'olmo_a', [[45, -50, 17, 0]]);
    await pieza('arboles', 'hojarasca', [[43, -38, 17.02, 30, 1.4], [46, -36, 17.02, 100], [41, -35, 17.02, 250]]);
    await pieza('arboles', 'olmo_a_lod2', [[15, -90, 17], [80, -90, 17]]);
    plano('suelo_cesped', 0, 0, 0, 300, 300, 3);
    camara.position.copy(J(+(q.get('x') ?? 34), +(q.get('y') ?? -18), +(q.get('z') ?? 18.7)));
    camara.lookAt(J(45, -50, 25));
  },
  async suelos() {                  // lo que se pisa, a la altura de los ojos
    ['suelo_asfalto', 'suelo_senda', 'suelo_tierra', 'suelo_bosque'].forEach((r, i) => plano(r, (i - 1.5) * 4, 0, -60, 4, 130, 3));
    camara.position.set(0, 1.65, 4);
    camara.lookAt(0, 0, -4);
  },
  async lago() {
    await pieza('suelo', 'suelo_agua_the_lake', [[0, 0, 0]]);
    await pieza('bethesda', 'bethesda_bow', [BETH]);
    camara.position.set(...J(+(q.get('x') ?? 20), +(q.get('y') ?? 40), +(q.get('z') ?? 19)));
    camara.lookAt(J(-50, 150, 16.6));
  },
  async cesped() {
    const geos = [];
    for (const m of ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b']) {
      const g = await cargador.loadAsync(`${JUEGO}cesped/${m}.glb`);
      let geo;
      g.scene.traverse(o => { if (o.isMesh) geo = o.geometry; });
      geos.push(geo);
    }
    const mat = material('cesped_brizna');
    hierba = await crearHierba({ geometrias: geos, material: mat.material, centro: CENTRO });
    escena.add(hierba.grupo);
    // el primer sitio con césped denso cerca de la terraza, y el suelo a la cota real
    const gx = +(q.get('x') ?? 100), gy = +(q.get('y') ?? -100), h = hierba.altura(gx, gy);
    const p = J(gx, gy, h);
    const g = new THREE.PlaneGeometry(60, 60, 60, 60).rotateX(-Math.PI / 2), pos = g.getAttribute('position'), uv = g.getAttribute('uv');
    for (let i = 0; i < pos.count; i++) {
      pos.setY(i, hierba.altura(gx + pos.getX(i), gy - pos.getZ(i)) - h);
      uv.setXY(i, pos.getX(i) / 3, pos.getZ(i) / 3);
    }
    g.computeVertexNormals();
    poner(g, 'suelo_cesped', [M(p.x, p.y, p.z)]);
    camara.position.copy(J(gx, gy, h + 1.65));
    camara.lookAt(J(gx + 3, gy + 8, h));
  },
};

await V[vista]();
camara.updateProjectionMatrix();
camara.updateMatrixWorld();
await Promise.all(esperas);
hierba?.actualizar(camara);

// ---------------------------------------------------------------- sombra guardada (un mapa sirve de cerca y de zona)
{
  const lado = +(q.get('sombra') ?? (vista.startsWith('esferas') ? 30 : 90)), fondo = 600;
  const rt = new THREE.WebGLRenderTarget(2048, 2048);
  rt.depthTexture = new THREE.DepthTexture(2048, 2048);
  rt.depthTexture.compareFunction = THREE.LessEqualCompare;
  rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.LinearFilter;
  const cam = new THREE.OrthographicCamera(-lado / 2, lado / 2, lado / 2, -lado / 2, 0, fondo);
  const foco = new THREE.Vector3();
  camara.getWorldDirection(foco).multiplyScalar(vista.startsWith('esferas') ? 0 : lado * 0.25).add(vista.startsWith('esferas') ? new THREE.Vector3() : camara.position);
  cam.position.copy(foco).addScaledVector(dirSol, fondo / 2);
  cam.lookAt(foco);
  cam.updateMatrixWorld();
  const antes = sombras.map(([o]) => o.material), fondoEsc = escena.background;
  escena.background = null;
  sombras.forEach(([o, s]) => { if (s) o.material = s; else o.visible = false; });
  tapas.forEach(t => escena.add(t));
  R.setRenderTarget(rt);
  R.clear();
  R.render(escena, cam);
  tapas.forEach(t => escena.remove(t));
  sombras.forEach(([o], i) => { o.material = antes[i]; o.visible = true; });
  escena.background = fondoEsc;
  const mat = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
  comunes.uSombraCerca.value = comunes.uSombraZona.value = rt.depthTexture;
  comunes.uMatCerca.value.copy(mat);
  comunes.uMatZona.value.copy(mat);
  comunes.uSombraM.value.set(lado, fondo, lado, fondo);
}

// ---------------------------------------------------------------- pintar: HDR con MSAA y curva AgX
const hdr = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, samples: 4 });
const pantalla = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  uniforms: { t: { value: hdr.texture } },
  vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: 'uniform sampler2D t; varying vec2 u; void main(){ gl_FragColor = texture2D(t, u);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}',
}));
R.toneMapping = THREE.AgXToneMapping;
R.toneMappingExposure = +(q.get('exp') ?? 1);
for (const m of materiales.values()) m.actualizar(+(q.get('t') ?? 3));
R.setRenderTarget(hdr);
R.render(escena, camara);
R.setRenderTarget(null);
R.render(pantalla, new THREE.Camera());
const gl = R.getContext(), e = gl.getError();
if (e) console.error('WebGL error ' + e);
console.log('llamadas', R.info.render.calls, 'programas', R.info.programs.length, 'unidades', gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS));
document.title = 'LISTO';
