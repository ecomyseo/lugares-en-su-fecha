// Lotes e instancias: niveles de detalle por distancia, fundido tramado y descarte por celdas.
// Cada pasada (vista, sombra cercana, sombra de zona, reflejo) es un Conjunto con su escena y sus listas.
import * as THREE from 'three';
import {chapa} from '../materiales/chapa.js';

const CELDA = 32;
const _m = new THREE.Matrix4(), _caja = new THREE.Box3(), _esfera = new THREE.Sphere(), _p = new THREE.Vector3(), _q = new THREE.Quaternion();

// El fundido se inyecta en cualquier material: a = 0 entero; a > 0 se va (queda 1-a); a < 0 llega (lleva 1+a). Las dos tramas se complementan.
function conFundido(material, instanciado) {
	const antes = material.onBeforeCompile;
	if (!instanciado) material.uniforms.uFundido = {value: 0};
	material.onBeforeCompile = (s, r) => {
		antes.call(material, s, r);
		const main = /void\s+main\s*\(\s*(void)?\s*\)\s*\{/;
		if (instanciado) s.vertexShader = s.vertexShader.replace(main, 'attribute float aFundido;\nvarying float vFundido;\nvoid main() {\n\tvFundido = aFundido;');
		s.fragmentShader = s.fragmentShader.replace(main, `${instanciado ? 'varying float vFundido;' : 'uniform float uFundido;'}
void main() {
	{
		float a = ${instanciado ? 'vFundido' : 'uFundido'};
		if (a != 0.) {
			float t = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + max(uTrama, 0.) * 0.61803399);
			if (a > 0. ? t < a : t >= 1. + a) discard;
		}
	}`);
	};
	material.customProgramCacheKey = () => 'fundido' + instanciado;
	material.needsUpdate = true;
}

const conAlfa = (m, f) => m.alphaToCoverage || f?.tipo === 'hoja' || f?.tipo === 'recortado' || f?.tipo === 'hierba';

const LEJOS = 55;      // m: a partir de aquí el relieve no se ve

/** Convierte lo descargado en listas propias. material(ranura, instanciada, lejos) -> {material, sombra, ...} */
export function prepararMundo(datos, material) {
	const {mundo, mallas, instancias} = datos, hechos = new Map(), materiales = [];
	const dame = (ranura, inst, lejos) => {
		const k = ranura + (inst ? '#i' : '') + (lejos ? '#l' : '');
		let m = hechos.get(k);
		if (!m) {
			m = material(ranura, inst, lejos);
			m.ficha = mundo.materiales?.[ranura];
			m.alfa = conAlfa(m.material, m.ficha);
			conFundido(m.material, inst);
			hechos.set(k, m);
			materiales.push(m);
		}
		return m;
	};
	const primitivas = (f, inst, lejos) => {
		const escena = mallas.get(f), r = [];
		escena.updateMatrixWorld(true);
		escena.traverse(o => {
			if (!o.isMesh) return;
			const suya = o.geometry.attributes._pintura;            // coches fundidos en un lote: el color viene en cada vértice
			if (suya) { o.geometry.setAttribute('aPintura', suya); o.geometry.deleteAttribute('_pintura'); }
			o.geometry.computeBoundingBox();
			o.geometry.computeBoundingSphere();     // ahora: los vértices se sueltan al subirlos
			const ranura = o.material.name.replace(/\.\d+$/, '');
			r.push({geo: o.geometry, local: o.matrixWorld.clone(), ranura, ...dame(ranura, inst, lejos)});
		});
		return r;
	};

	const c = mundo.centro, lotes = (mundo.lotes || []).map(l => {
		const prims = primitivas(l.f, false, (l.desde_m || 0) >= LEJOS), caja = new THREE.Box3();
		for (const p of prims) caja.union(_caja.copy(p.geo.boundingBox).applyMatrix4(p.local));
		// la caja del mundo.json es la misma para todos los niveles (no la de la geometría, que varía): vale si coincide, relativa o absoluta
		if (l.caja) {
			const [x0, y0, z0, x1, y1, z1] = l.caja, centro = caja.getCenter(new THREE.Vector3());
			for (const [ox, oy, oz] of [[0, 0, 0], c]) {
				const b = new THREE.Box3(new THREE.Vector3(x0 - ox, z0 - oz, oy - y1), new THREE.Vector3(x1 - ox, z1 - oz, oy - y0));
				if (b.getCenter(_p).distanceTo(centro) < 8) { caja.copy(b); break; }
			}
		}
		let lamina = null;
		for (const p of prims) {
			if (p.ficha?.tipo !== 'agua') continue;
			const b = p.geo.boundingBox.clone().applyMatrix4(p.local), t = b.getSize(_p);
			if (t.y < 0.6 && t.x > 30 && t.z > 30) lamina = lamina ? lamina.union(b) : b;
		}
		return {prims, caja, desde: l.desde_m || 0, hasta: l.hasta_m ?? Infinity, sombra: l.sombra !== false, lamina};
	});

	const lista = [];
	for (const [nombre, def] of Object.entries(mundo.mallas || {})) {
		const d = instancias.get(nombre);
		if (!d?.length) continue;
		const campos = mundo.instancias[nombre]?.campos || 5;     // con 7, los dos últimos son cabeceo y alabeo: coches en cuesta
		const n = d.length / campos, lods = def.lods.map((l, k) => ({hasta: l.hasta_m ?? Infinity, prims: primitivas(l.f, true, k > 0 && def.lods[k - 1].hasta_m >= LEJOS)}));
		const caja = new THREE.Box3();
		for (const p of lods[0].prims) caja.union(_caja.copy(p.geo.boundingBox).applyMatrix4(p.local));
		const esfera = caja.getBoundingSphere(new THREE.Sphere());
		const matrices = lods.map(l => l.prims.map(() => new Float32Array(n * 16)));
		const centros = new Float32Array(n * 4), celdas = new Map(), q = new THREE.Quaternion(), eje = new THREE.Vector3(0, 1, 0);
		const s = new THREE.Vector3(), pos = new THREE.Vector3(), base = new THREE.Matrix4();
		const colores = lods.some(l => l.prims.some(p => p.ficha?.pintura)) ? new Float32Array(n * 3) : null, suyos = mundo.instancias[nombre]?.chapa;
		if (colores) for (let i = 0; i < n; i++) chapa(colores, i * 3, nombre, i, suyos?.[i]);
		for (let i = 0; i < n; i++) {
			const [x, y, z, giro, escala, cabeceo, alabeo] = d.subarray(i * campos, (i + 1) * campos);
			q.setFromAxisAngle(eje, giro);
			if (cabeceo) q.multiply(_q.setFromAxisAngle(_p.set(0, 0, 1), cabeceo));
			if (alabeo) q.multiply(_q.setFromAxisAngle(_p.set(1, 0, 0), alabeo));
			base.compose(pos.set(x, z, -y), q, s.setScalar(escala));
			lods.forEach((l, k) => l.prims.forEach((p, j) => _m.multiplyMatrices(base, p.local).toArray(matrices[k][j], i * 16)));
			_p.copy(esfera.center).applyMatrix4(base).toArray(centros, i * 4);
			centros[i * 4 + 3] = esfera.radius * escala;
			const clave = Math.floor(x / CELDA) + ',' + Math.floor(y / CELDA);
			if (!celdas.has(clave)) celdas.set(clave, []);
			celdas.get(clave).push(i);
		}
		const cc = [...celdas.values()].map(ids => {
			const b = new THREE.Box3();
			let r = 0;
			for (const i of ids) b.expandByPoint(_p.fromArray(centros, i * 4));
			const e = b.getBoundingSphere(new THREE.Sphere());
			for (const i of ids) r = Math.max(r, e.center.distanceTo(_p.fromArray(centros, i * 4)) + centros[i * 4 + 3]);
			e.radius = r;
			return {ids: Int32Array.from(ids), esfera: e, d: 0};
		});
		lista.push({nombre, n, lods, matrices, colores, centros, celdas: cc, radio: esfera.radius, sombra: def.sombra !== false, lejos: def.distancia_max || Infinity});
	}
	// primitivas(f, instanciada, lejos) queda a mano para quien pinte por su cuenta (moviles.js)
	return {lotes, mallas: lista, materiales, primitivas};
}

const porDistancia = (a, b) => a.d - b.d;
const ancho = h => Math.max(2, h * 0.1);

export class Conjunto {
	/** modo: 'vista' (con fundido), 'sombra' o 'reflejo' */
	constructor(mundo, modo) {
		this.modo = modo;
		this.escena = new THREE.Scene();
		this.escena.matrixWorldAutoUpdate = false;
		const sombra = modo === 'sombra';
		const vale = x => !sombra || x.sombra;
		const proyecta = p => (!sombra || p.sombra !== null) && (modo !== 'reflejo' || p.ficha?.tipo !== 'agua');
		const porDefecto = new THREE.MeshBasicMaterial({colorWrite: false, side: THREE.DoubleSide});
		const poner = (o, orden) => { o.matrixAutoUpdate = false; o.frustumCulled = false; o.visible = false; o.userData.alfa = orden; this.escena.add(o); return o; };

		// en el reflejo, de lo suelto solo lo que abulta: los trozos pequeños son casi todas las llamadas y no se ven en el agua
		const abulta = p => modo !== 'reflejo' || p.geo.index?.count > 6000;
		this.lotes = mundo.lotes.filter(vale).map(l => ({l, objetos: l.prims.filter(p => proyecta(p) && abulta(p)).map(p => {
			const o = poner(new THREE.Mesh(p.geo, sombra ? p.sombra || porDefecto : p.material), p.alfa ? 100 : 0);
			o.matrix.copy(p.local);
			o.matrixWorld.copy(p.local);
			if (!sombra) o.onBeforeRender = () => { p.material.uniforms.uFundido.value = o.userData.a; p.material.uniformsNeedUpdate = true; };
			o.userData.a = 0;
			// lo que ocupa este trozo (no la celda entera): lo que no llegue a unos 4 píxeles no merece su llamada
			const caja = p.geo.boundingBox.clone().applyMatrix4(p.local);
			o.userData.caja = caja;
			o.userData.mide = caja.getSize(_p).length();
			return o;
		})}));

		this.mallas = mundo.mallas.filter(vale).map(m => ({m, lods: m.lods.map((l, k) => l.prims.filter(proyecta).map(p => {
			let geo = p.geo, fundido = null, pintura = null;
			if (modo === 'vista') {
				geo = new THREE.BufferGeometry();
				geo.setIndex(p.geo.index);
				for (const k in p.geo.attributes) geo.setAttribute(k, p.geo.attributes[k]);
				fundido = new THREE.InstancedBufferAttribute(new Float32Array(m.n), 1).setUsage(THREE.DynamicDrawUsage);
				geo.setAttribute('aFundido', fundido);
				if (p.ficha?.pintura) geo.setAttribute('aPintura', pintura = new THREE.InstancedBufferAttribute(new Float32Array(m.n * 3), 3).setUsage(THREE.DynamicDrawUsage));
			}
			const o = poner(new THREE.InstancedMesh(geo, sombra ? p.sombra || porDefecto : p.material, m.n), p.alfa ? 100 : 0);
			o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
			o.boundingSphere = new THREE.Sphere();             // el descarte es nuestro; que three no la calcule
			geo.boundingSphere = p.geo.boundingSphere;
			return {o, fundido, pintura, de: m.matrices[k][l.prims.indexOf(p)], n: 0, cerca: 0};
		}))}));
	}

	/**
	 * frustum: lo que se ve; ojo: desde dónde se mide la distancia; minimo/factor: la distancia que elige el nivel es max(minimo, d * factor);
	 * lejos: no se pinta más allá; radioMin: ni lo más pequeño.
	 */
	llenar({frustum, ojo, minimo = 0, factor = 1, lejos = Infinity, radioMin = 0, todo = false}) {
		const tam = radioMin * 2;
		const fundir = this.modo === 'vista';
		const minimoVisto = todo ? 0 : fundir ? 0.012 * factor : this.modo === 'reflejo' ? 0.03 : 0;      // unos 5 píxeles en cada destino
		for (const {l, objetos} of this.lotes) {
			const d = l.caja.distanceToPoint(ojo), n = Math.max(minimo, d * factor);
			let a = 0, se = d < lejos;
			if (fundir) {
				const w0 = ancho(l.desde), w1 = ancho(l.hasta);
				if (l.desde > 0 && n < l.desde + w0 / 2) { const t = (n - l.desde + w0 / 2) / w0; se = se && t > 0; a = t - 1; }
				else if (n > l.hasta - w1 / 2) { const t = (n - l.hasta + w1 / 2) / w1; se = se && t < 1; a = Math.max(t, 0); }
			} else se = se && n >= l.desde && n < l.hasta;
			se = se && frustum.intersectsBox(l.caja) && (!tam || l.caja.max.y - l.caja.min.y > tam);
			const orden = Math.min(99, d / 4 | 0);
			for (const o of objetos) {
				o.visible = se && (!minimoVisto || o.userData.mide > o.userData.caja.distanceToPoint(ojo) * minimoVisto);
				o.userData.a = a;
				o.renderOrder = o.userData.alfa + orden;
			}
		}

		for (const {m, lods} of this.mallas) {
			for (const prims of lods) for (const p of prims) { p.n = 0; p.cerca = 99; }
			if (m.radio < radioMin) continue;
			const tope = Math.min(lejos, m.lejos);
			for (const c of m.celdas) c.d = c.esfera.center.distanceTo(ojo);
			m.celdas.sort(porDistancia);      // de cerca a lejos: la profundidad descarta lo tapado
			const c4 = m.centros, niveles = m.lods, ultimo = niveles.length - 1;
			for (const c of m.celdas) {
				if (c.d - c.esfera.radius > tope || !frustum.intersectsSphere(c.esfera)) continue;
				for (const i of c.ids) {
					_esfera.center.fromArray(c4, i * 4);
					_esfera.radius = c4[i * 4 + 3];
					const d = _esfera.center.distanceTo(ojo);
					if (d > tope || !frustum.intersectsSphere(_esfera)) continue;
					// en lo grande (celdas, monumentos) manda la distancia al borde, no al centro
					const n = Math.max(minimo, (d - Math.max(0, _esfera.radius - 10)) * factor);
					let k = 0;
					while (k < ultimo && n >= niveles[k].hasta) k++;
					const orden = d / 4 | 0;
					if (!fundir) {
						if (n < niveles[k].hasta) this.meter(m, lods, k, i, 0, orden);
						continue;
					}
					// ¿en la franja del cambio con el anterior o con el siguiente?
					let h = k > 0 ? niveles[k - 1].hasta : Infinity, w = ancho(h);
					if (k > 0 && n < h + w / 2) k--;
					else { h = niveles[k].hasta; w = ancho(h); }
					const t = (n - h + w / 2) / w;
					if (t <= 0 || h === Infinity) this.meter(m, lods, k, i, 0, orden);
					else if (t < 1) {
						this.meter(m, lods, k, i, t, orden);
						if (k < ultimo) this.meter(m, lods, k + 1, i, t - 1, orden);
					} else if (k < ultimo) this.meter(m, lods, k + 1, i, 0, orden);
				}
			}
			for (const prims of lods) for (const p of prims) {
				const o = p.o;
				o.count = p.n;
				o.visible = p.n > 0;
				if (!p.n) continue;
				o.renderOrder = o.userData.alfa + p.cerca;
				o.instanceMatrix.clearUpdateRanges();
				o.instanceMatrix.addUpdateRange(0, p.n * 16);
				o.instanceMatrix.needsUpdate = true;
				if (p.fundido) {
					p.fundido.clearUpdateRanges();
					p.fundido.addUpdateRange(0, p.n);
					p.fundido.needsUpdate = true;
				}
				if (p.pintura) { p.pintura.clearUpdateRanges(); p.pintura.addUpdateRange(0, p.n * 3); p.pintura.needsUpdate = true; }
			}
		}
	}

	meter(m, lods, k, i, a, orden) {
		const prims = lods[k];
		for (let j = 0; j < prims.length; j++) {
			const p = prims[j], de = p.de, a16 = p.o.instanceMatrix.array, o = p.n * 16, s = i * 16;
			for (let x = 0; x < 16; x++) a16[o + x] = de[s + x];
			if (p.fundido) p.fundido.array[p.n] = a;
			if (p.pintura) for (let x = 0; x < 3; x++) p.pintura.array[p.n * 3 + x] = m.colores[i * 3 + x];
			if (orden < p.cerca) p.cerca = orden;
			p.n++;
		}
	}

	soltar() {
		for (const {lods} of this.mallas) for (const prims of lods) for (const p of prims) p.o.dispose();
		this.escena.clear();
	}
}
