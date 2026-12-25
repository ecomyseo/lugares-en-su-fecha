// La gente que anda: ciclo de paso horneado en una textura de vértices, rutas por la acera y espera en los cruces.
// Uso, después de await motor.cargar():  const gente = await crearCaminantes(motor, 'gente/');   (no hace nada si no hay gente/caminantes.json)
// Datos: ver salida/gente/NOTAS.md del juego de San Francisco. Los materiales son los del mundo (ranuras de la gente quieta).
import * as THREE from 'three';

const Y = new THREE.Vector3(0, 1, 0);
const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _m = new THREE.Matrix4(), _esf = new THREE.Sphere();

// lee el vértice gl_VertexID del fotograma que toca (mezclando dos); bloque 0 posición, 1 normal
const LEER = `
uniform highp sampler2D uVat;
uniform int uBase, uFilas, uCuadros;
vec3 deVat(float fase, int bloque) {
	int v = gl_VertexID + uBase;
	float f = fract(fase) * float(uCuadros);
	int a = int(f) % uCuadros, b = (a + 1) % uCuadros;
	ivec2 p = ivec2(v % 1024, v / 1024 + bloque * uCuadros * uFilas);
	return mix(texelFetch(uVat, p + ivec2(0, a * uFilas), 0).xyz, texelFetch(uVat, p + ivec2(0, b * uFilas), 0).xyz, fract(f));
}
`;

function conPaso(base, uniforms) {
	let vs = base.vertexShader;
	if (!vs.includes('vec4(position, 1.0)')) throw new Error('caminantes: el sombreador de vértices ha cambiado');
	vs = vs.replace(/void\s+main\s*\(\s*\)\s*\{/, LEER + 'in float aFase;\nvoid main() {')
		.replace('vec4(position, 1.0)', 'vec4(deVat(aFase, 0), 1.0)').replace('mat3(m) * normal', 'mat3(m) * deVat(aFase, 1)');
	const m = new THREE.ShaderMaterial({name: base.name + '_anda', glslVersion: base.glslVersion, uniforms: {...base.uniforms, ...uniforms},
		defines: {...base.defines}, vertexShader: vs, fragmentShader: base.fragmentShader, side: base.side, vertexColors: base.vertexColors});
	return m;
}

/** Los atributos tal cual vienen en el GLB, en su orden (el de la textura de vértices): sin cargador que los reordene. */
function leerGlb(buf) {
	const v = new DataView(buf), n = v.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n))), ini = 28 + n;
	const tipos = {5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array}, comp = {SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4};
	const acc = i => {
		const a = j.accessors[i], b = j.bufferViews[a.bufferView], T = tipos[a.componentType];
		return new THREE.BufferAttribute(new T(buf.slice(ini + (b.byteOffset || 0), ini + (b.byteOffset || 0) + a.count * comp[a.type] * T.BYTES_PER_ELEMENT)), comp[a.type], !!a.normalized);
	};
	return j.meshes[0].primitives.map(p => {
		const g = new THREE.BufferGeometry();
		g.setIndex(acc(p.indices));
		g.setAttribute('position', acc(p.attributes.POSITION));
		g.setAttribute('normal', acc(p.attributes.NORMAL));
		g.setAttribute('uv', acc(p.attributes.TEXCOORD_0));
		g.setAttribute('color', acc(p.attributes.COLOR_0));
		return {material: j.materials[p.material].name, geo: g};
	});
}

export async function crearCaminantes(motor, base = 'gente/') {
	if (!motor.moviles) return null;
	const r = await fetch(base + 'caminantes.json', {cache: 'no-cache'});
	if (!r.ok) return null;
	const d = await r.json(), v = '?v=' + (Date.parse(r.headers.get('last-modified')) || Date.now()), c = motor.mundo.centro;
	const binario = async f => { const q = await fetch(base + f + v); if (!q.ok) throw new Error(base + f + ': ' + q.status); return q.arrayBuffer(); };
	const fichas = motor.listas.materiales;
	const material = nombre => fichas.find(m => m.material.name === nombre && 'NORMAL' in m.material.defines) || fichas.find(m => m.material.name === nombre);

	const vista = new THREE.Group(), sombra = new THREE.Group(), velocidad = new THREE.Group();
	const rutas = d.rutas.map(ru => {
		const p = ru.p.map(([x, y, z]) => new THREE.Vector3(x - c[0], z - c[2], -(y - c[1]))), l = [0];
		for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i].x - p[i - 1].x, p[i].z - p[i - 1].z));
		return {p, l, largo: l[l.length - 1], esperas: ru.esperas};
	});
	const gente = d.caminantes.map(g => ({...g, s: g.s0, f: g.fase, quieto: 0, desvio: 0, hacia: 0, lod: -1, pos: new THREE.Vector3(), rumbo: null, matriz: new THREE.Matrix4(),
		antes: new THREE.Matrix4(), fAntes: g.fase, cruzando: false, nuevo: true}));

	const modelos = await Promise.all(d.modelos.map(async (md, k) => {
		const suyos = gente.filter(g => g.modelo === k);
		if (!suyos.length) return null;
		const niveles = await Promise.all(md.niveles.map(async nv => {
			const [glb, vat] = await Promise.all([binario(nv.glb), binario(nv.vat)]);
			const t = new THREE.DataTexture(new Uint16Array(vat), nv.ancho, 2 * md.fotogramas * nv.filas, THREE.RGBAFormat, THREE.HalfFloatType);
			t.internalFormat = 'RGBA16F';
			t.needsUpdate = true;
			const prims = leerGlb(glb).map((p, i) => {
				const m = material(p.material);
				if (!m) { console.warn('Caminante sin material:', p.material); return null; }
				const info = nv.primitivas[i], n = suyos.length;
				const u = {uVat: {value: t}, uBase: {value: info.base}, uFilas: {value: nv.filas}, uCuadros: {value: md.fotogramas}};
				const dinamico = (tam) => new THREE.InstancedBufferAttribute(new Float32Array(n * tam), tam).setUsage(THREE.DynamicDrawUsage);
				const fase = dinamico(1), faseAntes = dinamico(1), antes = dinamico(16);
				const malla = (mat, grupo) => {
					const g = new THREE.BufferGeometry();
					g.setIndex(p.geo.index);
					for (const a in p.geo.attributes) g.setAttribute(a, p.geo.attributes[a]);
					g.setAttribute('aFase', fase);
					g.setAttribute('aFaseAntes', faseAntes);
					g.setAttribute('aAntes', antes);
					const o = new THREE.InstancedMesh(g, mat, n);
					o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
					o.frustumCulled = false;
					o.matrixAutoUpdate = false;
					o.count = 0;
					o.visible = false;
					grupo.add(o);
					return o;
				};
				const vel = motor.moviles.materialVelocidad({uniforms: u, side: m.material.side, cuerpo: `${LEER}
in float aFase, aFaseAntes;
in mat4 aAntes;
void posiciones(out vec4 a, out vec4 b) {
	a = modelMatrix * instanceMatrix * vec4(deVat(aFase, 0), 1.);
	b = modelMatrix * aAntes * vec4(deVat(aFaseAntes, 0), 1.);
}`});
				return {vista: malla(conPaso(m.material, u), vista), sombra: m.sombra && i === 0 ? malla(conPaso(m.sombra, u), sombra) : null,
					velocidad: malla(vel, velocidad), fase, faseAntes, antes};
			}).filter(Boolean);
			return {hasta: nv.hasta_m, prims};
		}));
		return {def: md, niveles, suyos};
	}));

	// cada espera, con el cruce del motor que tenga al lado
	const cruceDe = e => {
		let mejor = -1, dm = 30;
		motor.moviles.cruces.forEach((q, i) => {
			const dd = Math.hypot(q.x - (e.x - c[0]), q.z + (e.y - c[1]));
			if (dd < dm) { dm = dd; mejor = i; }
		});
		return mejor;
	};
	for (const ru of rutas) for (const e of ru.esperas) e.cruce = cruceDe(e);

	const punto = (ru, s, out) => {
		let a = 0, b = ru.l.length - 1;
		while (b - a > 1) { const m = a + b >> 1; if (ru.l[m] <= s) a = m; else b = m; }
		const k = Math.min(1, Math.max(0, (s - ru.l[a]) / (ru.l[b] - ru.l[a] || 1)));
		return out.lerpVectors(ru.p[a], ru.p[b], k);
	};
	const a1 = new THREE.Vector3(), a2 = new THREE.Vector3();

	// Rodea lo que tiene delante (quien mira y los demás): se aparta hacia un lado y vuelve a su línea al dejarlo atrás. true: ni así cabe, que espere.
	const PASO_LIBRE = 0.85, VISTA = 3.4, MARGEN = 1.35;
	function esquivar(g, dt, camara) {
		const co = Math.cos(g.rumbo), se = Math.sin(g.rumbo);
		let cerca = Infinity, lateral = 0, tope = false;
		const mira = (x, z, y, quieto) => {
			const dx = x - g.pos.x, dz = z - g.pos.z;
			if (Math.abs(dx) > VISTA || Math.abs(dz) > VISTA || Math.abs(y - g.pos.y) > 2.5) return;
			const delante = dx * co - dz * se, lado = dx * se + dz * co;
			if (quieto && delante > 0 && delante < 0.6 && Math.abs(lado) < 0.45) tope = true;
			if (delante < -0.5 || delante > VISTA || Math.abs(lado + g.desvio) > PASO_LIBRE || delante >= cerca) return;
			cerca = delante;
			lateral = lado + g.desvio;                                 // respecto a su línea, no a donde está ahora
		};
		mira(camara.position.x, camara.position.z, camara.position.y - 1.65, true);
		for (const o of gente) if (o !== g && o.rumbo !== null) mira(o.pos.x, o.pos.z, o.pos.y, false);
		let meta = 0;
		if (cerca < Infinity) {
			if (!g.hacia) {
				g.hacia = lateral > 0.02 ? -1 : 1;                       // por el lado que queda más libre; de frente, cada uno por su derecha
				if (Math.abs(g.lado + lateral + g.hacia * PASO_LIBRE) > MARGEN && Math.abs(g.lado + lateral - g.hacia * PASO_LIBRE) < Math.abs(g.lado + lateral + g.hacia * PASO_LIBRE)) g.hacia *= -1;
			}
			meta = lateral + g.hacia * PASO_LIBRE;
		} else g.hacia = 0;
		const v = 0.9 * dt;
		g.desvio += Math.max(-v, Math.min(v, meta - g.desvio));
		return tope;
	}

	function mover(g, md, dt, camara) {
		const ru = rutas[g.ruta];
		let paso = md.velocidad * g.escala * dt;
		// en el bordillo: se espera al verde de California (se cruzan las transversales)
		g.cruzando = false;
		for (const e of ru.esperas) {
			if (e.sentido !== g.sentido || e.cruce < 0) continue;
			const falta = (e.m - g.s) * g.sentido;
			if (falta >= 0 && falta <= paso && motor.moviles.semaforo(e.cruce) !== 'calle') paso = falta;
			else if (falta < 0 && falta > -14) g.cruzando = true;
		}
		if (g.rumbo !== null && esquivar(g, dt, camara)) paso = 0;
		const anda = paso > md.velocidad * dt * 0.3;
		g.fAntes = g.f;
		if (anda) g.f += paso / (md.velocidad * g.escala * md.periodo);
		else {                                            // parado: se acaba el paso hasta juntar los pies
			const meta = Math.ceil(g.f * 2 - 1e-3) / 2;
			g.f = Math.min(meta, g.f + dt / md.periodo);
		}
		g.s += paso * g.sentido;
		if (g.s > ru.largo) { g.s = ru.largo; g.sentido = -1; g.desvio = -g.desvio; } else if (g.s < 0) { g.s = 0; g.sentido = 1; g.desvio = -g.desvio; }
	}

	function colocar(g, dt) {
		const ru = rutas[g.ruta];
		punto(ru, g.s, g.pos);
		punto(ru, g.s - 1.2 * g.sentido, a1);
		punto(ru, g.s + 1.2 * g.sentido, a2);
		const meta = Math.atan2(-(a2.z - a1.z), a2.x - a1.x);
		if (g.rumbo === null || dt === 0) g.rumbo = meta;
		else g.rumbo += Math.atan2(Math.sin(meta - g.rumbo), Math.cos(meta - g.rumbo)) * Math.min(1, dt * 5);
		g.pos.x += Math.sin(g.rumbo) * (g.lado + g.desvio);
		g.pos.z += Math.cos(g.rumbo) * (g.lado + g.desvio);
		g.antes.copy(g.matriz);
		g.matriz.compose(g.pos, _q.setFromAxisAngle(Y, g.rumbo), _s.setScalar(g.escala));
		if (g.nuevo || dt === 0) { g.antes.copy(g.matriz); g.fAntes = g.f; g.nuevo = false; }
	}

	const obstaculos = [];
	return motor.moviles.pintor({
		vista, sombra, velocidad, gente,
		obstaculos: () => obstaculos,
		actualizar(dt, camara, frustum, caja) {
			obstaculos.length = 0;
			for (const md of modelos) {
				if (!md) continue;
				for (const g of md.suyos) {
					mover(g, md.def, Math.min(dt, 0.1), camara);
					colocar(g, dt);
					const lejos = g.pos.distanceTo(camara.position);
					_esf.center.copy(g.pos).y += 0.9;
					_esf.radius = 1.2;
					g.lejos = lejos;
					g.visto = frustum.intersectsSphere(_esf);
					g.lod = md.niveles.findIndex(n => lejos < n.hasta);
					if (g.cruzando) obstaculos.push([g.pos.x, g.pos.y, g.pos.z, 0.45]);
					if (caja && lejos < 40) caja.expandByPoint(_esf.center);
				}
				md.niveles.forEach((nv, k) => {
					for (const p of nv.prims) {
						let n = 0, ns = 0;
						// primero los que se ven; detrás, los de cerca que solo dan sombra
						for (const g of md.suyos) if (g.lod === k && g.visto) escribir(p, g, n++);
						ns = n;
						for (const g of md.suyos) if (g.lod === k && !g.visto && g.lejos < 30) escribir(p, g, ns++);
						p.vista.count = n; p.vista.visible = n > 0;
						p.velocidad.count = n; p.velocidad.visible = n > 0;
						if (p.sombra) { p.sombra.count = k < 2 ? ns : 0; p.sombra.visible = k < 2 && ns > 0; }
						if (ns) {
							for (const o of [p.vista, p.velocidad, p.sombra]) if (o) o.instanceMatrix.needsUpdate = true;
							p.fase.needsUpdate = p.faseAntes.needsUpdate = p.antes.needsUpdate = true;
						}
					}
				});
			}
		},
	});

	function escribir(p, g, i) {
		for (const o of [p.vista, p.velocidad, p.sombra]) if (o) o.setMatrixAt(i, g.matriz);
		p.fase.array[i] = g.f % 1;
		p.faseAntes.array[i] = g.fAntes % 1;
		g.antes.toArray(p.antes.array, i * 16);
	}
}
