// Dentro de la página del juego: recorre las vistas de zona.json y mide cada una.
// Se inyecta (consola o Playwright add_script_tag) y se llama:   await medirVistas()          → {equipo, vistas: [...]}
// La ventana tiene que estar visible y con el foco: sin él el juego no dibuja.
window.medirVistas = async function ({ segundos = 10, asentar = 2, calidad = 'normal', descargar = false } = {}) {
  const { motor, mandos } = window.juego;
  const vistas = mandos.vistas.map(v => v.nombre);
  if (!vistas.length) throw new Error('zona.json no trae vistas');
  const espera = s => new Promise(r => setTimeout(r, s * 1000));
  let anterior = 0, tiempos = null;
  if (!window._medirEnganchado) {
    window._medirEnganchado = [];
    motor.alCada(() => window._medirEnganchado.forEach(f => f()));
  }
  window._medirEnganchado.length = 0;
  window._medirEnganchado.push(() => {
    const t = performance.now();
    if (tiempos && anterior) tiempos.push(t - anterior);
    anterior = t;
  });
  motor.calidad(calidad);
  const salida = [];
  for (const nombre of vistas) {
    mandos.pausar(false);
    window.juego.ver(nombre);
    await espera(asentar);
    const muestras = [];
    tiempos = []; anterior = 0;
    const t0 = performance.now();
    while (performance.now() - t0 < segundos * 1000) {
      await espera(0.5);
      muestras.push(motor.medidas());
    }
    const dur = (performance.now() - t0) / 1000, f = tiempos.sort((a, b) => a - b);
    tiempos = null;
    if (!f.length) throw new Error(`${nombre}: no se ha dibujado ningún fotograma (¿ventana sin foco o en pausa?)`);
    const media = k => {
      const v = muestras.map(m => m[k]).filter(Number.isFinite);
      return v.length ? +(v.reduce((a, b) => a + b, 0) / v.length).toFixed(2) : null;
    };
    salida.push({
      vista: nombre, fps: +(f.length / dur).toFixed(1), ms_cpu: media('ms_cpu'), ms_gpu: media('ms_gpu'),
      llamadas: media('llamadas'), triangulos: media('triangulos'), mb_texturas: media('mb_texturas'), mb_mallas: media('mb_mallas'),
      escala: media('escala'), fotograma_p99_ms: +f[Math.max(0, Math.ceil(f.length * 0.99) - 1)].toFixed(1),
    });
  }
  const gl = motor.renderer?.getContext?.(), info = gl?.getExtension('WEBGL_debug_renderer_info');
  const r = {
    fecha: new Date().toISOString(), calidad, segundos,
    equipo: { ventana: [innerWidth, innerHeight], grafica: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : null },
    vistas: salida,
  };
  console.table(salida);
  if (descargar) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(r, null, 1)], { type: 'application/json' }));
    a.download = `medidas_${calidad}_${r.fecha.slice(0, 19).replace(/[:T]/g, '-')}.json`;
    a.click();
  }
  return r;
};
