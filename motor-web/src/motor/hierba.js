// Césped alrededor del jugador: lo reparte crearHierba (src/materiales); aquí se le dan las cuatro matas y su material.
import * as THREE from 'three';

const MATAS = ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b'];

// las matas van sueltas en InstancedMesh: la escala de la cuantización tiene que estar ya en los vértices
function hornear(geo, matriz) {
	const g = new THREE.BufferGeometry();
	g.setIndex(geo.index);
	for (const [nombre, a] of Object.entries(geo.attributes)) {
		if (nombre !== 'position' && nombre !== 'normal') { g.setAttribute(nombre, a); continue; }
		const f = new Float32Array(a.count * 3);
		for (let i = 0; i < a.count; i++) f.set([a.getX(i), a.getY(i), a.getZ(i)], i * 3);
		g.setAttribute(nombre, new THREE.BufferAttribute(f, 3));
	}
	g.applyMatrix4(matriz);
	g.computeBoundingSphere();
	return g;
}

export async function ponerHierba(crearHierba, datos, lista, material, escena, leerZonas, base) {
	const def = datos.mundo.mallas || {};
	if (!crearHierba || !MATAS.every(n => def[n])) return null;
	let ranura;
	const geometrias = MATAS.map(n => {
		const s = datos.mallas.get(def[n].lods[0].f);
		s.updateMatrixWorld(true);
		const o = s.getObjectByProperty('isMesh', true);
		ranura = o.material.name.replace(/\.\d+$/, '');
		return hornear(o.geometry, o.matrixWorld);
	});
	const zonas = datos.mundo.hierba ? await leerZonas(base) : null;       // sin mapa propio, el de Central Park
	const h = await crearHierba({geometrias, material: material(ranura), centro: datos.mundo.centro, zonas, ...(zonas ? {paso: 0.6, maximo: 3200} : {})});
	escena.add(h.grupo);
	return h;
}
