// El sonido de la calle, con sitio en el espacio. Todo se sintetiza aquí con WebAudio: no hay grabaciones ni derechos de nadie.
// Cable bajo la ranura, tranvías (rodadura, campana, freno), motores, claxon, sirena de niebla, palomas, murmullo y campana de iglesia.
// El viento, la ciudad, los pájaros y los pasos ya los pone src/mandos/sonido.js y aquí no se repiten.
//   const s = new SonidoCalle(motor, {palomas: [[x,y,z]], murmullo: [[x,y,z]], iglesia: [x,y,z], niebla: [x,y,z]}, () => callado);
//   lienzo.addEventListener('click', () => s.arrancar());          // el navegador pide un gesto
// Coordenadas del juego (x este, y norte, z altitud). Los tranvías y coches salen de motor.moviles.
const azar = (a, b) => a + Math.random() * (b - a);

export class SonidoCalle {
	constructor(motor, sitios = {}, callado = () => false) {
		this.motor = motor;
		this.sitios = sitios;
		this.callado = callado;
		this.ctx = null;
		this.tocados = {};                 // cuántas veces ha sonado cada cosa (para las pruebas)
		this.tranvias = new Map();
		this.cola = [];
		this.reloj = 0;
	}

	/** De ejes del juego a los de three. */
	aqui([x, y, z]) { const c = this.motor.mundo.centro; return {x: x - c[0], y: z - c[2], z: -(y - c[1])}; }

	arrancar() {
		if (this.ctx) return;
		const ctx = this.ctx = new (window.AudioContext || window.webkitAudioContext)();
		this.todo = ctx.createDynamicsCompressor();
		this.volumen = ctx.createGain();
		this.volumen.gain.value = 0;
		this.todo.connect(this.volumen).connect(ctx.destination);
		this.analizador = ctx.createAnalyser();
		this.volumen.connect(this.analizador);

		// ruido blanco y ruido grave, dos segundos en bucle
		const n = ctx.sampleRate * 2;
		this.blanco = ctx.createBuffer(1, n, ctx.sampleRate);
		this.pardo = ctx.createBuffer(1, n, ctx.sampleRate);
		const b = this.blanco.getChannelData(0), p = this.pardo.getChannelData(0);
		for (let i = 0, v = 0; i < n; i++) {
			b[i] = Math.random() * 2 - 1;
			v = (v + 0.02 * b[i]) / 1.02;
			p[i] = v * 3.5;
		}
		// golpecitos sueltos del cable en las poleas
		this.golpes = ctx.createBuffer(1, n, ctx.sampleRate);
		const g = this.golpes.getChannelData(0);
		for (let t = 0; t < n - 400; t += ctx.sampleRate * azar(0.07, 0.16) | 0) {
			const f = azar(0.3, 1);
			for (let i = 0; i < 400; i++) g[t + i] = (Math.random() * 2 - 1) * f * Math.exp(-i / 60);
		}
		// campanas: parciales con su caída
		this.campana = this.metal(1.6, [[1, 1, 1.4], [2.76, 0.6, 0.7], [5.4, 0.35, 0.35], [8.9, 0.2, 0.18]], 620);
		this.iglesiaBuf = this.metal(5, [[0.5, 0.5, 4], [1, 1, 2.8], [1.19, 0.55, 2], [1.5, 0.4, 1.6], [2, 0.5, 1.2], [2.6, 0.25, 0.8], [4.1, 0.15, 0.4]], 294);

		this.cables = ['California', 'Powell'].map(linea => {
			const vias = (this.motor.mundo.moviles?.tranvias || []).filter(t => t.linea.startsWith(linea)).map(t => t.p.map(q => this.aqui(q)));
			if (!vias.length) return null;
			const pn = this.punto(3.5, 1.6, 60);
			// zumbido grave de las poleas, rumor del cable en la ranura y su traqueteo
			for (const [f, v] of [[47, 0.09], [94.6, 0.035]]) this.tono('triangle', f, v, pn);
			this.bucle(this.pardo, 'bandpass', 170, 1.2, linea === 'California' ? 0.55 : 0.4, pn);
			this.bucle(this.golpes, 'bandpass', 1100, 2.5, 0.16, pn);
			return {vias, pn};
		}).filter(Boolean);

		this.motores = [0, 1, 2, 3].map(() => {
			const pn = this.punto(4, 1.4, 90), o = ctx.createOscillator(), f = ctx.createBiquadFilter(), v = ctx.createGain();
			o.type = 'sawtooth'; o.frequency.value = 35; f.type = 'lowpass'; f.frequency.value = 260; v.gain.value = 0;
			o.connect(f).connect(v).connect(pn);
			o.start();
			const r = this.bucle(this.pardo, 'lowpass', 500, 0.7, 0, pn);
			return {pn, o, f, v: v.gain, r: r.gain};
		});

		// el murmullo de la acera: ruido por las bandas de la voz, cada una a lo suyo
		this.voces = [];
		for (const s of this.sitios.murmullo || []) {
			const pn = this.punto(5, 1.5, 120, this.aqui(s));
			for (const f of [320, 540, 880, 1500]) this.voces.push(this.bucle(this.pardo, 'bandpass', f, 6, 0, pn));
		}

		this.motor.moviles.al((nombre, v) => this.suceso(nombre, v));
		this.proximos = {palomas: 2, claxon: azar(12, 40), niebla: azar(15, 35), voz: 0};
		this.horas(4, 14);                  // son las cuatro de la tarde
		this.siguienteCuarto = 900;
		// en pausa o sin el foco no suena nada
		setInterval(() => {
			const calla = !this.motor.activo() || this.callado();
			this.volumen.gain.setTargetAtTime(calla ? 0 : 0.9, ctx.currentTime, 0.1);
			if (!this.motor.activo()) { if (ctx.state === 'running') ctx.suspend(); } else if (ctx.state === 'suspended') ctx.resume();
		}, 250);
		ctx.resume();
	}

	// ------------------------------------------------------------------ piezas
	metal(largo, parciales, base) {
		const sr = this.ctx.sampleRate, buf = this.ctx.createBuffer(1, largo * sr | 0, sr), d = buf.getChannelData(0);
		let tope = 0;
		for (let i = 0; i < d.length; i++) {
			const t = i / sr;
			let s = 0;
			for (const [r, a, cae] of parciales) s += a * Math.exp(-t * 3 / cae) * Math.sin(2 * Math.PI * base * r * t + r);
			d[i] = s * Math.min(1, t * 900);
			tope = Math.max(tope, Math.abs(d[i]));
		}
		for (let i = 0; i < d.length; i++) d[i] /= tope;
		return buf;
	}

	punto(ref, caida, lejos, pos) {
		const p = this.ctx.createPanner();
		p.panningModel = 'equalpower';
		p.distanceModel = 'inverse';
		p.refDistance = ref; p.rolloffFactor = caida; p.maxDistance = lejos;
		p.connect(this.todo);
		if (pos) this.mover(p, pos, true);
		return p;
	}

	mover(p, q, ya) {
		const t = this.ctx.currentTime;
		for (const [a, v] of [['positionX', q.x], ['positionY', q.y], ['positionZ', q.z]]) {
			if (ya) p[a].value = v;
			else p[a].setTargetAtTime(v, t, 0.05);
		}
	}

	bucle(buffer, tipo, f, q, volumen, destino) {
		const s = this.ctx.createBufferSource(), filtro = this.ctx.createBiquadFilter(), g = this.ctx.createGain();
		s.buffer = buffer; s.loop = true;
		filtro.type = tipo; filtro.frequency.value = f; filtro.Q.value = q;
		g.gain.value = volumen;
		s.connect(filtro).connect(g).connect(destino);
		s.start(0, Math.random() * buffer.duration);
		return g;
	}

	tono(tipo, f, volumen, destino) {
		const o = this.ctx.createOscillator(), g = this.ctx.createGain();
		o.type = tipo; o.frequency.value = f; g.gain.value = volumen;
		o.connect(g).connect(destino);
		o.start();
		return g;
	}

	/** Una nota que entra, se mantiene y se apaga; de f0 a f1. */
	nota(destino, {tipo = 'sine', f0, f1 = f0, t = 0, dura, volumen, filtro, ataque = 0.03}) {
		const ctx = this.ctx, ini = ctx.currentTime + t, o = ctx.createOscillator(), g = ctx.createGain();
		o.type = tipo;
		o.frequency.setValueAtTime(f0, ini);
		o.frequency.linearRampToValueAtTime(f1, ini + dura);
		g.gain.setValueAtTime(0, ini);
		g.gain.linearRampToValueAtTime(volumen, ini + ataque);
		g.gain.setValueAtTime(volumen, ini + dura * 0.7);
		g.gain.linearRampToValueAtTime(0, ini + dura);
		let a = o;
		if (filtro) { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = filtro; a = o.connect(f); }
		a.connect(g).connect(destino);
		o.start(ini);
		o.stop(ini + dura + 0.05);
	}

	toque(buffer, destino, t, volumen, tono = 1) {
		const s = this.ctx.createBufferSource(), g = this.ctx.createGain();
		s.buffer = buffer; s.playbackRate.value = tono; g.gain.value = volumen;
		s.connect(g).connect(destino);
		s.start(this.ctx.currentTime + t);
	}

	suelto(pos, ref = 6) {                // un punto para algo que suena una vez
		const p = this.punto(ref, 1.2, 800, pos);
		setTimeout(() => p.disconnect(), 9000);
		return p;
	}

	contar(n) { this.tocados[n] = (this.tocados[n] || 0) + 1; }

	// ------------------------------------------------------------------ lo que pasa
	suceso(nombre, v) {
		if (!this.ctx || this.ctx.state !== 'running') return;
		this.contar(nombre);
		if (nombre === 'claxon') return this.claxon(v.pos, 0.3);
		const t = this.tranvia(v);
		if (nombre === 'arranque') for (const d of [0, 0.42]) this.toque(this.campana, t.pn, d, 0.7);
		if (nombre === 'campana') {
			// repique del cobrador antes del cruce: corto, corto, largo
			for (const [d, a] of [[0, 0.6], [0.17, 0.45], [0.34, 0.6], [0.62, 0.45], [0.8, 0.75]]) this.toque(this.campana, t.pn, d, a, 1.02);
		}
		if (nombre === 'freno') {
			// zapata de madera y de pino sobre el raíl: chirrido que sube y un soplido
			this.nota(t.pn, {tipo: 'sawtooth', f0: 1700, f1: 2250, dura: 1.3, volumen: 0.04, filtro: 3200, ataque: 0.3});
			this.nota(t.pn, {f0: 2900, f1: 3300, t: 0.3, dura: 0.9, volumen: 0.025, ataque: 0.2});
		}
	}

	claxon(pos, volumen) {
		const p = this.suelto(pos, 8), largo = azar(0.25, 0.6);
		for (const f of [392, 466]) this.nota(p, {tipo: 'sawtooth', f0: f, dura: largo, volumen, filtro: 1800, ataque: 0.01});
	}

	tranvia(v) {
		let t = this.tranvias.get(v);
		if (!t) {
			const pn = this.punto(5, 1.3, 150);
			this.tranvias.set(v, t = {pn, rueda: this.bucle(this.pardo, 'lowpass', 240, 1, 0, pn), garganta: this.bucle(this.blanco, 'bandpass', 2300, 9, 0, pn),
				junta: this.bucle(this.golpes, 'lowpass', 600, 1, 0, pn)});
			this.mover(pn, v.pos, true);
		}
		return t;
	}

	horas(n, t) {
		const sitio = this.sitios.iglesia;
		if (!sitio) return;
		this.cola.push({en: this.reloj + t, f: () => {
			const p = this.suelto(this.aqui(sitio), 30);
			for (let i = 0; i < n; i++) this.toque(this.iglesiaBuf, p, i * 2.4, 0.8);
			this.contar('iglesia');
		}});
	}

	// ------------------------------------------------------------------ cada fotograma
	actualizar(dt) {
		const ctx = this.ctx;
		if (!ctx || ctx.state !== 'running' || dt <= 0) return;
		const t = ctx.currentTime, cam = this.motor.camara, L = ctx.listener, e = cam.matrixWorld.elements, ojo = cam.position;
		const poner = (a, v) => a.setTargetAtTime(v, t, 0.04);
		if (L.positionX) {
			poner(L.positionX, ojo.x); poner(L.positionY, ojo.y); poner(L.positionZ, ojo.z);
			poner(L.forwardX, -e[8]); poner(L.forwardY, -e[9]); poner(L.forwardZ, -e[10]);
			poner(L.upX, e[4]); poner(L.upY, e[5]); poner(L.upZ, e[6]);
		} else {
			L.setPosition(ojo.x, ojo.y, ojo.z);
			L.setOrientation(-e[8], -e[9], -e[10], e[4], e[5], e[6]);
		}
		this.reloj += dt;
		while (this.cola.length && this.cola[0].en <= this.reloj) this.cola.shift().f();
		if (this.reloj >= this.siguienteCuarto) {
			const q = Math.round(this.siguienteCuarto / 900);
			this.horas(q % 4 ? 1 : 4 + q / 4, 0);
			this.siguienteCuarto += 900;
		}

		// el cable suena donde la vía pasa más cerca del oído
		for (const c of this.cables) {
			let mejor = 1e18, q = null;
			for (const via of c.vias) for (const p of via) {
				const d = (p.x - ojo.x) ** 2 + (p.z - ojo.z) ** 2;
				if (d < mejor) { mejor = d; q = p; }
			}
			this.mover(c.pn, q);
		}
		const vs = this.motor.moviles.vehiculos;
		for (const v of vs) {
			if (v.tipo !== 'tranvia') continue;
			const s = this.tranvia(v), anda = v.fuera > 0 ? 0 : v.v / 4.2;
			this.mover(s.pn, v.pos);
			poner(s.rueda.gain, anda * 0.9);
			poner(s.garganta.gain, anda * anda * 0.05);
			poner(s.junta.gain, anda * 0.35);
		}
		const coches = vs.filter(v => v.tipo === 'coche' && !v.fuera).sort((a, b) => a.pos.distanceToSquared(ojo) - b.pos.distanceToSquared(ojo));
		this.motores.forEach((m, i) => {
			const v = coches[i];
			if (!v) { poner(m.v, 0); poner(m.r, 0); return; }
			this.mover(m.pn, v.pos);
			// ralentí grave; en cuesta arriba sube de vueltas y de fuerza
			const carga = Math.max(0, v.a) * 0.5 + Math.max(0, v.f.y) * 4;
			poner(m.o.frequency, 29 + v.v * 4.5 + carga * 12);
			poner(m.f.frequency, 220 + v.v * 35 + carga * 260);
			poner(m.v, 0.13 + carga * 0.14);
			poner(m.r, 0.12 + v.v * 0.05);
		});

		const p = this.proximos;
		if ((p.voz -= dt) <= 0) {
			p.voz = 0.12;
			for (const g of this.voces) g.gain.setTargetAtTime(Math.random() ** 2 * 1.6, t, 0.08);
		}
		if ((p.claxon -= dt) <= 0) {
			p.claxon = azar(18, 55);
			const a = azar(0, 6.28), d = azar(120, 300);
			this.claxon({x: ojo.x + Math.cos(a) * d, y: ojo.y - 10, z: ojo.z + Math.sin(a) * d}, 0.5);
			this.contar('claxon lejano');
		}
		if ((p.niebla -= dt) <= 0 && this.sitios.niebla) {
			p.niebla = azar(70, 160);
			// dos tonos graves desde la bahía; lejísimos: sin caída, solo la dirección
			const pn = this.suelto(this.aqui(this.sitios.niebla), 2000);
			for (const [de, f, largo] of [[0, 116, 2.4], [3.1, 87, 3.6]]) {
				this.nota(pn, {tipo: 'sawtooth', f0: f, f1: f * 0.985, t: de, dura: largo, volumen: 0.11, filtro: 420, ataque: 0.5});
				this.nota(pn, {f0: f / 2, t: de, dura: largo, volumen: 0.1, ataque: 0.5});
			}
			this.contar('niebla');
		}
		if ((p.palomas -= dt) <= 0 && this.sitios.palomas?.length) {
			p.palomas = azar(1.5, 6);
			const s = this.aqui(this.sitios.palomas[Math.random() * this.sitios.palomas.length | 0]);
			if (Math.hypot(s.x - ojo.x, s.z - ojo.z) > 70) return;
			const pn = this.suelto({x: s.x + azar(-6, 6), y: s.y, z: s.z + azar(-6, 6)}, 2.5), f = azar(380, 470);
			// arrullo: «ru-cuuu-cu»
			for (const [de, largo, sube] of [[0, 0.2, 1.05], [0.28, 0.55, 1.18], [0.95, 0.22, 0.96]])
				this.nota(pn, {f0: f, f1: f * sube, t: de, dura: largo, volumen: 0.16, ataque: 0.07});
			this.contar('paloma');
		}
	}

	/** Nivel eficaz de lo que sale ahora (para las pruebas). */
	nivel() {
		if (!this.ctx) return 0;
		const d = new Float32Array(this.analizador.fftSize);
		this.analizador.getFloatTimeDomainData(d);
		return Math.sqrt(d.reduce((s, x) => s + x * x, 0) / d.length);
	}
}
