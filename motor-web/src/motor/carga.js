// Descarga en paralelo de mundo.json y todo lo que nombra: texturas, mallas, instancias, sondas y cielo.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';

async function pedir(url, opciones) {
	const r = await fetch(url, opciones);
	if (!r.ok) throw new Error(`${url}: ${r.status} ${r.statusText}`);
	return r;
}

// En cuanto llega, la textura sube a la gráfica y se suelta la copia: cientos a la vez no caben dos veces en memoria.
function subir(renderer, t, ligero) {
	if (!t.isCompressedTexture) {
		renderer.initTexture(t);
		return t.image.width * t.image.height * 4 * 4 / 3;
	}
	for (let i = 0; i < ligero && t.mipmaps.length > 1 && t.image.width > 128; i++) {
		t.mipmaps.shift();
		t.image = {width: t.mipmaps[0].width, height: t.mipmaps[0].height};
	}
	const bytes = t.mipmaps.reduce((s, m) => s + m.data.byteLength, 0);
	t.onUpdate = () => { for (const m of t.mipmaps) m.data = null; };
	renderer.initTexture(t);
	return bytes;
}

// El navegador de pruebas tiene 1,5 GB para todo: sin lo pesado y lejano, y lo repetido sin su nivel más fino.
function aligerar(mundo) {
	const lejos = ([x0, y0, , x1, y1]) => Math.hypot(Math.max(x0, -x1, 0), Math.max(y0, -y1, 0));
	mundo.lotes = (mundo.lotes || []).filter(l => !(l.tri > 20000 && l.desde_m === 0 && lejos(l.caja) > 150));
	// lo que circula es poco y se ve de cerca: conserva su nivel fino
	const movil = new Set([...(mundo.moviles?.tranvias || []), ...(mundo.moviles?.coches || [])].map(v => v.malla));
	for (const [n, m] of Object.entries(mundo.mallas || {})) if (m.lods.length > 2 && !movil.has(n)) m.lods = m.lods.slice(1);
}

export async function cargarMundo(renderer, base, progreso, ligero) {
	// Los .json se piden siempre al servidor; lo demás lleva ?v=<fecha del json que lo nombra> y puede quedarse en caché.
	const json = async (ruta, opcional, de = base) => {
		const r = await fetch(de + ruta, {cache: 'no-cache'});
		if (!r.ok) { if (opcional && r.status === 404) return null; throw new Error(`${de + ruta}: ${r.status}`); }
		return {d: await r.json(), v: '?v=' + (Date.parse(r.headers.get('last-modified')) || Date.now())};
	};
	const {d: mundo, v} = await json('mundo.json');
	if (ligero === 2) aligerar(mundo);
	// la muestra (datos_min) no hornea luz propia: usa la de datos/
	let baseLuz = base, luz = await json('luz/luz.json', true);
	if (!luz && base !== 'datos/') luz = await json('luz/luz.json', true, baseLuz = 'datos/');

	const ktx2 = new KTX2Loader().setTranscoderPath(new URL('../../vendor/three/addons/libs/basis/', import.meta.url).href).detectSupport(renderer);
	const gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
	const png = new THREE.TextureLoader(), hdr = new HDRLoader();
	const binario = async (f, ver = v, de = base) => (await pedir(de + f + ver)).arrayBuffer();

	const texturas = new Map(), mallas = new Map(), instancias = new Map(), rejillas = [];
	let cielo = null, bytesTexturas = 0;
	const tareas = [];

	for (const [ruta, t] of Object.entries(mundo.texturas || {})) tareas.push(async () => {
		const x = await (t.f.endsWith('.ktx2') ? ktx2 : png).loadAsync(base + t.f + v);
		if (!x.isCompressedTexture) x.flipY = false;
		x.colorSpace = t.uso === 'color' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
		x.wrapS = x.wrapT = THREE.RepeatWrapping;
		x.anisotropy = 4;
		x.needsUpdate = true;
		bytesTexturas += subir(renderer, x, ligero);
		texturas.set(ruta, x);
	});

	const ficheros = new Set((mundo.lotes || []).map(l => l.f));
	for (const m of Object.values(mundo.mallas || {})) for (const l of m.lods) ficheros.add(l.f);
	for (const f of ficheros) tareas.push(async () => mallas.set(f, (await gltf.parseAsync(await binario(f), '')).scene));
	for (const [n, i] of Object.entries(mundo.instancias || {})) tareas.push(async () => instancias.set(n, new Float32Array(await binario(i.f))));

	if (luz) {
		for (const [i, r] of (luz.d.rejillas || []).entries()) tareas.push(async () => { rejillas[i] = {...r, datos: new Uint16Array(await binario(r.f, luz.v, baseLuz))}; });
		if (luz.d.marco) tareas.push(async () => { luz.d.marco.perfil.datos = new Float32Array(await binario(luz.d.marco.perfil.f, luz.v, baseLuz)); });
		if (luz.d.cielo) tareas.push(async () => {
			cielo = await hdr.loadAsync(baseLuz + luz.d.cielo.f + luz.v);
			cielo.generateMipmaps = false;
		});
	}

	const total = tareas.length;
	let hechas = 0, siguiente = 0;
	const obrero = async () => {
		while (siguiente < total) {
			await tareas[siguiente++]();
			progreso(++hechas / total, `Cargando ${hechas} de ${total}`);
		}
	};
	await Promise.all(Array.from({length: 8}, obrero));
	ktx2.dispose();
	return {mundo, luz: luz?.d || null, texturas, mallas, instancias, rejillas, cielo, bytesTexturas};
}
