// Motor común (CONTRATO.md): carga, bucle a 30/60/0, niveles de detalle, sombras guardadas, reflejo, postproceso y resolución adaptable.
import * as THREE from 'three';
import {comunes} from './luz.glsl.js';
import {cargarMundo} from './carga.js';
import {prepararMundo, Conjunto} from './escena.js';
import {ponerSondas, ambiente, crearCielo, calle, Sombras, Reflejo} from './luz.js';
import {tomarReflejos} from './reflejos.js';
import {Post} from './post.js';
import {ponerHierba} from './hierba.js';
import {Moviles} from './moviles.js';
import {Calendario, ubicacion} from './calendario.js';

// lo que ya está en la gráfica no hace falta dos veces en memoria
function soltar() { this.array = null; }
const CALIDADES = {
	// tope: parte de la resolución de salida que se pinta; la acumulación temporal pone el resto
	ahorro: {fps: 30, tope: 0.6, ao: false, gpu: 9},
	normal: {fps: 30, tope: 0.8, ao: true, gpu: 12},
	fluido: {fps: 60, tope: 0.8, ao: true, gpu: 13},
	// para mirar y comparar: cada píxel de la pantalla, sin bajar nunca la resolución, y el detalle fino hasta 2,5 veces más lejos
	// FSR 1 en Ultra Quality conserva el detalle lejano y la resolución del lienzo.
	fsr: {fps: 60, tope: 1 / 1.3, ao: true, gpu: Infinity, detalle: 0.4, nativa: true, fsr: true},
	tope: {fps: 60, tope: 1, ao: true, gpu: Infinity, detalle: 0.4, nativa: true},
};
const PIXELES = 1600 * 900;

export class Motor {
	constructor({lienzo, base = 'datos/', calidad = 'normal', ligero}) {
		this.lienzo = lienzo;
		this.base = base;
		this.renderer = new THREE.WebGLRenderer({canvas: lienzo, antialias: false, depth: false, stencil: false,
			powerPreference: 'high-performance', preserveDrawingBuffer: false});
		this.renderer.autoClear = false;
		this.renderer.info.autoReset = false;
		// los sombreadores que no compilen tienen que verse en pantalla, no quedarse en la consola
		this.renderer.debug.onShaderError = (gl, programa, vs, fs) => {
			if (gl.isContextLost()) return;                       // ya lo cuenta webglcontextlost
			const texto = `Sombreador: ${gl.getProgramInfoLog(programa)} ${gl.getShaderInfoLog(vs)} ${gl.getShaderInfoLog(fs)}`;
			console.error(texto);
			this.alFallar?.(new Error(texto.slice(0, 1500)));
		};
		// sin gráfica (el navegador de pruebas pinta por CPU) la memoria no da: texturas a la mitad y sombras de 2048
		const info = this.renderer.getContext().getExtension('WEBGL_debug_renderer_info');
		// 0: todo; 1: texturas a la mitad y sombras de 2048; 2: además sin lo pesado y lejano (el de oficio sin gráfica)
		this.ligero = ligero ?? (/swiftshader|llvmpipe|software/i.test(info ? this.renderer.getContext().getParameter(info.UNMASKED_RENDERER_WEBGL) : '') ? 2 : 0);
		comunes.uSombraRes.value = [4096, 2048, 1024][this.ligero];
		this.camara = new THREE.PerspectiveCamera(55, 16 / 9, 0.25, 3000);
		this.escena = new THREE.Scene();          // lo que añadan otros (mandos); el mundo va en sus conjuntos
		this.post = new Post(this.renderer, this.camara);
		comunes.uTrama.value = this.ligero ? -1 : 0;               // sin gráfica se pinta un solo fotograma: nada que acumular
		this.antes = [];
		this.moviles = new Moviles(this);          // tranvías, coches y quien más se mueva solo
		this.corriendo = false;
		this.escala = 1;
		this.tiempo = 0;
		this.raf = 0;
		this.m = {fps: 0, ms_cpu: 0, ms_gpu: 0, llamadas: 0, triangulos: 0, mb_texturas: 0, mb_mallas: 0, escala: 1};
		this.frustum = new THREE.Frustum();
		this.ancho = new THREE.PerspectiveCamera();
		this.matriz = new THREE.Matrix4();
		this.ojo = new THREE.Vector3(Infinity, 0, 0);
		this.giro = new THREE.Quaternion();
		this.lente = '';
		this.gl = this.renderer.getContext();
		this.reloj = this.gl.getExtension('EXT_disjoint_timer_query_webgl2');
		this.consultas = [];
		this.calidad(calidad);

		this.bucle = this.bucle.bind(this);
		const revisar = () => this.arrancarBucle();
		addEventListener('focus', revisar);
		addEventListener('blur', revisar);
		document.addEventListener('visibilitychange', revisar);
		addEventListener('resize', () => { this.medirLienzo(); if (this.mundo && !this.activo()) this.pintar(); });
		lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); this.pausar(); this.alFallar?.(new Error('La tarjeta gráfica ha soltado el contexto WebGL: recarga la página.')); });
	}

	async cargar(progreso = () => {}) {
		const datos = await cargarMundo(this.renderer, this.base, (p, t) => progreso(p * 0.85, t), this.ligero);
		this.mundo = datos.mundo;
		const hay = (await fetch(new URL('../materiales/index.js', import.meta.url), {method: 'HEAD'})).ok;
		const {crearMaterial, crearHierba, leerZonas} = await import(hay ? '../materiales/index.js' : './basico.js');
		comunes.centro.value.fromArray(this.mundo.centro);
		if (!hay) console.log('Sin src/materiales: se usa el material básico.');

		progreso(0.87, 'Preparando la luz');
		this.expo = ponerSondas(datos);
		this.rejillas = datos.rejillas;
		this.ojoHecho = 1;
		this.cupula = crearCielo(this.renderer, datos.cielo);
		this.escena.add(this.cupula);

		progreso(0.9, 'Preparando los materiales');
		const textura = ficha => ruta => {
			const t = datos.texturas.get(ruta) || datos.texturas.get(`${ficha?.pieza}/${ruta}`);
			if (!t) console.warn('Falta la textura', ruta, 'de', ficha?.pieza);
			return t || null;
		};
		const material = (ranura, instanciada, lejos) => {
			const ficha = datos.mundo.materiales?.[ranura];
			if (!ficha) console.warn('Ranura sin ficha:', ranura);
			return crearMaterial(ranura, ficha || {tipo: 'opaco'}, {textura: textura(ficha), instanciada, comunes, lejos});
		};
		const mundo = this.listas = prepararMundo(datos, material);
		this.vista = new Conjunto(mundo, 'vista');
		this.sombras = new Sombras(this.renderer, mundo);
		this.reflejo = new Reflejo(this.renderer, mundo, this.cupula, !!this.q?.nativa);
		this.hierba = await ponerHierba(crearHierba, datos, mundo, ranura => {
			const m = material(ranura, true);
			mundo.materiales.push(m);
			return m.material;
		}, this.vista.escena, leerZonas, this.base);
		this.moviles.cargar(mundo);
		this.medirMemoria(datos);
		this.medirLienzo();

		progreso(0.94, 'Compilando los sombreadores');
		await new Promise(r => setTimeout(r));
		for (const c of [this.vista, this.sombras.cerca.conj, {escena: this.moviles.escena}]) await this.renderer.compileAsync(c.escena, this.camara);
		progreso(0.97, 'Pintando las sombras');
		await new Promise(r => setTimeout(r));
		this.sombras.pintarZona(this.mundo.limite);
		const ejes = this.ligero > 1 ? null : calle();
		if (ejes) {
			progreso(0.98, 'Tomando los reflejos de la calle');
			await new Promise(r => setTimeout(r));
			const t = performance.now();
			this.panoramas = tomarReflejos(this.renderer, mundo, this.cupula, ejes.marco, ejes.cota);
			console.log(`${this.panoramas} reflejos de calle en ${Math.round(performance.now() - t)} ms`);
		}
		progreso(0.99, 'Calentando la gráfica');
		await this.calentar();
		this.renderer.setRenderTarget(null);
		progreso(1, 'Listo');
	}

	/**
	 * Direct3D no termina de compilar un material hasta que lo pinta por primera vez, y entonces para el juego (segundos, con la máquina cargada). Se
	 * pinta aquí todo una vez, en pequeño y en todos sus niveles, para que andando no haya nada nuevo que compilar.
	 */
	async calentar() {
		if (this.ligero) return;
		const todo = {intersectsBox: () => true, intersectsSphere: () => true}, r = this.renderer, t = performance.now();
		this.camara.updateMatrixWorld();
		for (const factor of [1e-4, 1, 1e4]) {
			this.vista.llenar({frustum: todo, ojo: this.camara.position, factor, todo: true});
			r.setRenderTarget(this.post.escena);
			r.clear();
			r.render(this.vista.escena, this.camara);
			await new Promise(r => setTimeout(r));
		}
		r.render(this.escena, this.camara);
		this.ojo.x = Infinity;
		this.fotograma(0, true);
		this.post.nuevo = true;
		console.log(`Gráfica caliente en ${Math.round(performance.now() - t)} ms`);
	}

	alCada(f) { this.antes.push(f); }

	crearCalendario(nombre, zona) {
		const sitio = ubicacion(nombre, zona);
		this.calendario = sitio ? new Calendario(this, sitio) : null;
		return this.calendario;
	}

	calidad(nombre) {
		const c = CALIDADES[nombre];
		if (!c) throw new Error('Calidad desconocida: ' + nombre);
		this.nombreCalidad = nombre;
		this.q = c;
		this.ojo.x = Infinity;                                     // que rehaga las listas: cambia el detalle
		this.escala = c.tope;
		this.holgura = 0;
		this.reflejo?.calidad(!!c.nativa);
		this.post.hayAo = c.ao;
		if (this.mundo) { this.medirLienzo(); if (!this.activo()) this.pintar(); }
	}

	medirLienzo() {
		const w = this.lienzo.clientWidth || innerWidth, h = this.lienzo.clientHeight || innerHeight;
		const k = this.q.nativa ? devicePixelRatio : Math.min(1, Math.sqrt(PIXELES / (w * h)));       // lienzo nativo en calidad máxima y FSR
		this.renderer.setSize(Math.round(w * k), Math.round(h * k), false);
		this.camara.aspect = w / h;
		this.camara.updateProjectionMatrix();
		this.escalar(this.escala);
	}

	escalar(e) {
		this.escala = e;
		const c = this.renderer.domElement;
		this.post.tamano(Math.max(1, Math.round(c.width * e)), Math.max(1, Math.round(c.height * e)), c.width, c.height, !!this.q.fsr);
	}

	activo() { return this.corriendo && !document.hidden && document.hasFocus(); }

	empezar() {
		this.corriendo = true;
		this.arrancarBucle();
	}

	pausar() {
		this.corriendo = false;
		this.arrancarBucle();
	}

	arrancarBucle() {
		if (this.activo()) {
			if (!this.raf) {
				this.ultimo = this.proximo = performance.now();
				this.raf = requestAnimationFrame(this.bucle);
			}
		} else {
			cancelAnimationFrame(this.raf);
			this.raf = 0;
			this.m.fps = 0;
		}
	}

	bucle(ahora) {
		if (!this.activo()) { this.raf = 0; this.m.fps = 0; return; }
		this.raf = requestAnimationFrame(this.bucle);
		const paso = 1000 / this.q.fps;
		if (ahora < this.proximo - 3) return;                      // aún no toca: no se pinta de más
		this.proximo = Math.max(this.proximo + paso, ahora);
		const dt = Math.max(0, (ahora - this.ultimo) / 1000);
		this.ultimo = ahora;
		this.dtReal = dt;
		if (dt > 0) this.m.fps += (1 / dt - this.m.fps) * (this.m.fps ? 0.08 : 1);
		this.fotograma(Math.min(dt, 0.1), false);
		this.ajustar(ahora);
	}

	/** Una imagen suelta y entera, con las sombras y el reflejo al día aunque el motor esté en pausa: se suman varios fotogramas. */
	pintar(n = this.ligero ? 1 : 16) {
		const e = this.escala;
		if (e < 1 && !this.ligero && !this.q.fsr) this.escalar(1);                // parada no hay prisa: a resolución entera
		this.ojo.x = Infinity;
		this.post.nuevo = this.post.suelta = true;
		for (let i = 0; i < n; i++) this.fotograma(0, !i);
		this.post.suelta = false;
		if (e < 1 && !this.ligero && !this.q.fsr) this.escalar(e);
	}

	// las listas solo se rehacen si la cámara se ha movido lo bastante; el margen del frustum cubre lo que falte
	listar() {
		const c = this.camara, lente = c.fov + '/' + c.aspect + '/' + c.zoom;
		if (c.position.distanceToSquared(this.ojo) < 1 && Math.abs(c.quaternion.dot(this.giro)) > this.limiteGiro && lente === this.lente) return;
		this.ojo.copy(c.position);
		this.giro.copy(c.quaternion);
		this.lente = lente;
		const a = this.ancho, t = Math.tan(c.fov * Math.PI / 360) / c.zoom, margen = Math.tan(5 * Math.PI / 180);
		// El margen horizontal se estrecha en pantallas anchas. Renovar antes de descubrir el borde.
		const extra = Math.atan(t * c.aspect + margen) - Math.atan(t * c.aspect);
		this.limiteGiro = Math.cos(0.4 * extra);
		const mitad = Math.atan(t) * 180 / Math.PI + 5;
		a.fov = 2 * mitad;
		a.aspect = (t * c.aspect + margen) / Math.tan(mitad * Math.PI / 180);
		a.near = c.near;
		a.far = c.far;
		a.updateProjectionMatrix();
		this.frustum.setFromProjectionMatrix(this.matriz.multiplyMatrices(a.projectionMatrix, c.matrixWorldInverse));
		this.vista.llenar({frustum: this.frustum, ojo: c.position, factor: this.q.detalle || 1});
	}

	fotograma(dt, entero) {
		const t0 = performance.now(), r = this.renderer;
		this.tiempo += dt;
		comunes.uTiempo.value = this.tiempo;
		for (const f of this.antes) f(dt);
		this.camara.updateMatrixWorld();
		this.adaptar(dt, entero);
		this.moviles.actualizar(dt);
		for (const m of this.listas.materiales) m.actualizar?.(this.tiempo);

		const q = this.medirGpu();
		this.sombras.actualizar(this.camara.position, entero);
		r.info.reset();                                            // las sombras guardadas no cuentan
		this.moviles.pintarSombra(r);
		this.listar();
		this.hierba?.actualizar(this.camara);
		this.reflejo.actualizar(this.camara, this.frustum, entero);
		const quieta = this.post.temblar();
		r.setRenderTarget(this.post.escena);
		r.clear();
		r.render(this.vista.escena, this.camara);
		r.render(this.moviles.escena, this.camara);
		r.render(this.escena, this.camara);
		this.moviles.pintarVelocidad(r, this.post);
		quieta();
		this.post.pintar();
		if (q) this.gl.endQuery(this.reloj.TIME_ELAPSED_EXT);

		this.m.llamadas = r.info.render.calls;
		this.m.triangulos = r.info.render.triangles;
		const cpu = performance.now() - t0;
		this.m.ms_cpu += (cpu - this.m.ms_cpu) * (this.m.ms_cpu ? 0.1 : 1);
	}

	// El ojo se adapta a lo oscuro (bajo la arcada), como la cámara de quien hace la foto dentro: al raso no cambia nada.
	adaptar(dt, entero) {
		// media geométrica de lo que rodea al ojo y lo que tiene delante (hasta 12 m): en la boca de un pórtico manda lo de dentro
		const c = this.camara, d = c.getWorldDirection(this.mira ||= new THREE.Vector3()).setY(0).normalize(), p = this.punto ||= new THREE.Vector3();
		let suma = 0, n = 0;
		for (let m = 0; m <= 12; m += 4) {
			const v = ambiente(this.rejillas, p.copy(c.position).addScaledVector(d, m));
			if (v !== null) { suma += Math.log(Math.max(v, 4e-3)); n++; }
		}
		const e = n ? Math.exp(suma / n) : null;
		const quiere = e === null ? 1 : Math.min(12, Math.max(1, (0.13 / Math.max(e, 1e-3)) ** 0.95));
		this.ojoHecho = entero ? quiere : this.ojoHecho + (quiere - this.ojoHecho) * Math.min(1, dt * 1.6);
		this.post.mFinal.uniforms.uExpo.value = this.expo * this.ojoHecho;
	}

	medirGpu() {
		if (!this.reloj) return null;
		const gl = this.gl;
		while (this.consultas.length && gl.getQueryParameter(this.consultas[0], gl.QUERY_RESULT_AVAILABLE)) {
			const q = this.consultas.shift(), ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6;
			if (!gl.getParameter(this.reloj.GPU_DISJOINT_EXT)) this.m.ms_gpu += (ms - this.m.ms_gpu) * (this.m.ms_gpu ? 0.1 : 1);
			gl.deleteQuery(q);
		}
		if (this.consultas.length > 3) return null;
		const q = gl.createQuery();
		gl.beginQuery(this.reloj.TIME_ELAPSED_EXT, q);
		this.consultas.push(q);
		return q;
	}

	// Baja la resolución si el fotograma no llega y la sube cuando sobra, de décima en décima y sin vaivenes.
	ajustar(ahora) {
		if (this.q.nativa) return;  // Escala fija en calidad máxima y FSR Ultra Quality.
		if (ahora - (this.cambio || 0) < 1500) return;
		const {ms_gpu, fps} = this.m, q = this.q;
		const falta = ms_gpu ? ms_gpu > q.gpu : fps < q.fps * 0.85;
		const sobra = ms_gpu ? ms_gpu < q.gpu * 0.7 : fps > q.fps * 0.97;
		// Sin cronómetro de GPU esperar tres intervalos buenos antes de recuperar resolución.
		this.holgura = sobra && this.escala < q.tope ? (this.holgura || 0) + 1 : 0;
		const subir = sobra && (ms_gpu > 0 || this.holgura >= 3);
		const e = Math.round(10 * (this.escala + (falta ? -0.1 : subir ? 0.1 : 0))) / 10;
		const nueva = Math.min(q.tope, Math.max(0.5, e));
		this.cambio = ahora;
		if (Math.abs(nueva - this.escala) > 0.01) { this.holgura = 0; this.escalar(nueva); }
	}

	medirMemoria(datos) {
		let tex = datos.bytesTexturas, mallas = 0;
		const vistos = new Set();
		const sumar = a => {
			const d = a.isInterleavedBufferAttribute ? a.data : a;
			if (!vistos.has(d)) { vistos.add(d); mallas += d.array.byteLength; d.onUpload(soltar); }
		};
		for (const x of [...this.listas.lotes, ...this.listas.mallas.flatMap(m => m.lods)]) for (const {geo} of x.prims) {
			Object.values(geo.attributes).forEach(sumar);
			if (geo.index) sumar(geo.index);
		}
		// instancias (vista, sombra cercana y reflejo) y destinos: 3 mapas de 4096 (16 + 8 bits), HDR con MSAA y cadena de brillo
		for (const m of this.listas.mallas) mallas += m.n * 64 * 3 * m.lods.reduce((s, l) => s + l.prims.length, 0);
		tex += 3 * comunes.uSombraRes.value ** 2 * 3 + PIXELES * 40 + comunes.uSondas.value.image.data.byteLength * 2 + 256 * 256 * 6 * 4 * 4 / 3;
		this.m.mb_texturas = tex / 1048576;
		this.m.mb_mallas = mallas / 1048576;
	}

	medidas() {
		const v = this.moviles.m;
		return {...this.m, escala: this.escala, ms_moviles: v.ms, llamadas_moviles: v.llamadas, triangulos_moviles: v.triangulos, vehiculos: v.vehiculos};
	}
}
