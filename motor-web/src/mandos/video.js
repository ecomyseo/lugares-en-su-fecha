// Grabación del lienzo a 30 fps con MediaRecorder; al parar se descarga con la fecha en el nombre.
export class Video {
  constructor(lienzo, nombre, avisar) {
    this.lienzo = lienzo;
    this.nombre = nombre;
    this.avisar = avisar;
    this.rec = null;
  }

  get activo() { return !!this.rec; }
  get segundos() { return this.rec ? (this.llevado + (this.desde ? performance.now() - this.desde : 0)) / 1000 : null; }

  alternar() { if (this.rec) this.parar(); else this.empezar(); }

  empezar() {
    if (!this.lienzo?.captureStream || !window.MediaRecorder) return this.avisar('Este navegador no puede grabar vídeo');
    // H.264 primero: la gráfica lo codifica y el fichero se abre en cualquier sitio
    const tipo = ['video/mp4;codecs=avc1.640028', 'video/webm;codecs=vp8', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
    if (!tipo) return this.avisar('Este navegador no puede grabar vídeo');
    const flujo = this.lienzo.captureStream(30), trozos = [];
    const rec = this.rec = new MediaRecorder(flujo, { mimeType: tipo, videoBitsPerSecond: 12e6 });
    rec.ondataavailable = e => { if (e.data.size) trozos.push(e.data); };
    rec.onerror = e => { this.avisar('La grabación ha fallado: ' + (e.error?.message || 'error del navegador')); this.parar(); };
    rec.onstop = () => {
      flujo.getTracks().forEach(t => t.stop());
      if (!trozos.length) return this.avisar('La grabación ha salido vacía');
      const f = new Date(), d = n => String(n).padStart(2, '0');
      const nombre = `${this.nombre}_${f.getFullYear()}-${d(f.getMonth() + 1)}-${d(f.getDate())}_${d(f.getHours())}-${d(f.getMinutes())}-${d(f.getSeconds())}`
        + (tipo.startsWith('video/mp4') ? '.mp4' : '.webm');
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(trozos, { type: tipo }));
      a.download = nombre;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      this.avisar('Vídeo guardado en Descargas: ' + nombre);
    };
    rec.start(1000);
    this.llevado = 0;
    this.desde = performance.now();
    this.avisar('Grabando. F9 para terminar');
  }

  parar() {
    const r = this.rec;
    this.rec = null;
    if (r && r.state !== 'inactive') r.stop();
  }

  pausar(si) {
    if (!this.rec) return;
    if (si && this.rec.state === 'recording') { this.rec.pause(); this.llevado += performance.now() - this.desde; this.desde = 0; }
    else if (!si && this.rec.state === 'paused') { this.rec.resume(); this.desde = performance.now(); }
  }
}
