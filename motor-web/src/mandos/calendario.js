const css = [
  '.cielo-panel{color:#f3f5fa;background:#101a29f5;box-shadow:0 12px 50px #03091870;border:1px solid #788da8;border-radius:15px;margin:auto 22px auto auto;padding:18px 20px;width:min(350px,calc(100vw - 20px));max-height:calc(100dvh - 26px);box-sizing:border-box;font:14px/1.35 "Segoe UI",sans-serif;font-variant-numeric:tabular-nums;color-scheme:dark;overflow:auto}',
  '.cielo-panel::backdrop{background:#07101917}',
  '.cielo-panel *{box-sizing:border-box}.cielo-panel h2{font-size:21px;margin:0;font-weight:600}.cielo-panel header,.cielo-panel .fila{display:flex;justify-content:space-between;align-items:center;gap:8px}.cielo-panel label{flex:1;min-width:0}',
  '.cielo-panel small,.cielo-panel label{color:#c3d1e1;font-size:13px}.cielo-panel p{margin:8px 0}.cielo-panel .fecha-local{margin:16px 0 8px}',
  '.cielo-panel input,.cielo-panel button{font:inherit;border:1px solid #52657e;padding:7px 8px;border-radius:6px;color:#fff;background:#1f3047}.cielo-panel button{cursor:pointer}.cielo-panel input{display:block;width:100%;margin-top:5px;font-size:15px;min-height:36px}',
  '.cielo-panel :focus-visible{outline:2px solid #ffa}.cielo-panel button:hover{border-color:#ffce72}.cielo-panel input[type=range]{margin:0;padding:0;accent-color:#ffc365;min-height:22px;cursor:pointer}.cielo-panel svg{display:block;width:100%;height:auto;margin:8px auto 0}',
  '.cielo-panel .horas button{flex:1;font-size:12px;padding:5px 0;color:#c9d7ea;background:none}.cielo-panel strong{font-size:15px;display:block;color:#ffdc91}.cielo-panel .info{margin-top:12px;border-top:1px solid #35495e;padding-top:6px}.cielo-panel output{display:block;color:#ffda90;min-height:18px;font-size:12px}',
  '.cielo-panel .aplicar{background:#ffd17e;color:#101827;font-weight:700;flex:1}.cielo-panel footer{margin-top:10px}.cielo-panel[aria-busy=true]{cursor:progress}.cielo-panel[aria-busy=true] button{pointer-events:none;opacity:.65}',
  '@media(max-width:550px){.cielo-panel{margin:auto;padding:14px}}',
  '.cielo-panel select{font:inherit;background:#182941;color:white;border:1px solid #52657e;padding:7px;border-radius:6px;max-width:100%}.cielo-panel .reloj{margin-top:10px}.cielo-panel .reloj button{color:#ffdc91;flex-shrink:0}.cielo-panel .reloj label{flex:0 1 auto}.cielo-panel .reloj select{flex:1;min-width:0}',
  '.cielo-hora{position:fixed;bottom:22px;right:24px;z-index:13;color:#ffdc91;background:#071321e8;border:1px solid #ffdc91;border-radius:6px;padding:8px 12px;font:14px "Segoe UI",sans-serif;font-variant-numeric:tabular-nums;cursor:pointer}.hud[hidden]~.cielo-hora{display:none}',
].join('\n');

const grados = v => v.toFixed(1).replace('.', ',') + '°';
const hhmm = minutos => [Math.floor(minutos/60), minutos%60].map(n => String(n).padStart(2,'0')).join(':');

export function crearPanel(ciclo, liberar) {
  const panel = document.createElement('dialog'), ef = ciclo.efemerides;
  panel.className = 'cielo-panel';
  panel.setAttribute('aria-labelledby', 'titulo-cielo');
  panel.innerHTML = '<header><div><h2 id="titulo-cielo">Cielo y calendario</h2><small></small></div><button data-accion="cerrar" aria-label="Cerrar calendario">✕</button></header>' +
    '<div class="fila fecha-local"><label>Fecha<input type="date" min="1900-01-01" max="2099-12-31" required></label><label>Hora local<input type="time" required></label></div>' +
    '<svg viewBox="0 0 300 78" role="img" aria-label="Trayectoria del Sol sobre el horizonte durante el día"><defs><linearGradient id="luz-dia"><stop stop-color="#f38a4a"/><stop offset=".5" stop-color="#ffe4a0"/><stop offset="1" stop-color="#f38a4a"/></linearGradient></defs>' +
    '<path d="M5 61H295" fill="none" stroke="#7990a9" stroke-dasharray="3 4"/><path id="curva-sol" fill="none" stroke="url(#luz-dia)" stroke-width="2"/><line stroke="#f8c56d" stroke-width="1" y1="6" y2="73"/><circle r="4.3" fill="#ffd867"/></svg>' +
    '<input aria-label="Minuto del día" type="range" min="0" max="1439" step="1">' +
    '<div class="fila horas"><button data-accion="salida">Salida<strong></strong></button><button data-accion="mediodia">Mediodía<strong></strong></button><button data-accion="ocaso">Puesta<strong></strong></button></div>' +
    '<div class="info"><p id="pos-sol"></p><p id="pos-luna"></p></div><div class="fila"><button data-accion="hoy">Ahora</button><button data-accion="inicial">Cielo inicial</button></div>' +
    '<div class="fila reloj"><label for="ritmo-cielo">Ritmo</label><select id="ritmo-cielo"><option value="1">Tiempo real</option><option value="60" selected>1 min/s</option><option value="300">5 min/s</option></select><button data-accion="reloj">Iniciar reloj</button></div>'+
    '<footer><output aria-live="polite"></output><div class="fila"><button class="aplicar" data-accion="aplicar">Aplicar y dejar fijo</button></div></footer>';
  const estilo = document.createElement('style');
  estilo.textContent = css;
  document.head.append(estilo);
  document.body.append(panel);
  const el = s => panel.querySelector(s), fecha=el('[type=date]'), hora=el('[type=time]'), rango=el('[type=range]'), aviso=el('output');
  const efem = ['salida','mediodia','ocaso'];
  const reloj=el('[data-accion=reloj]'), ritmo=el('select');
  const detener=document.createElement('button');
  detener.className='cielo-hora';
  document.body.append(detener);
  detener.onclick=()=>{detener.blur();ciclo.detener();};
  ciclo.cambio=()=>{
    const marcha=ciclo.velocidad>0;
    detener.hidden=!marcha || panel.open;
    reloj.textContent=marcha?'Detener reloj':'Iniciar reloj';
    ritmo.disabled=marcha;
    if(marcha){
      const {fecha,hora}=ef.local(ciclo.ms);
      detener.textContent=fecha.split('-').reverse().join('/')+' · '+hora+' · Detener reloj';
    }
  };
  ciclo.cambio();
  panel.onclose=()=>{ciclo.enPanel=false;ciclo.cambio();};
  let trazada, jornada, actual, ocupado=false;
  const altura = ang => 61 - Math.max(-13, ang) * .6;
  function actualizar() {
    actual = null;
    aviso.textContent = '';
    try {
      if (!fecha.validity.valid || !hora.validity.valid) throw Error('Revisa la fecha y la hora.');
      jornada = ef.jornada(fecha.value);
      const ms=ef.instante(fecha.value,hora.value);
      const minutos = Number(hora.value.slice(0,2))*60 + Number(hora.value.slice(3,5));
      rango.value=String(minutos);
      rango.setAttribute('aria-valuetext',hora.value);
      const dif=(Date.parse(fecha.value+'T'+hora.value+':00Z')-ms)/3600000;
      el('small').textContent=ciclo.sitio.ciudad+' · UTC'+(dif>=0?'+':'−')+Math.abs(dif);
      if (trazada!==fecha.value) {
        const arco=[];
        for (let t=jornada.inicio;t<jornada.fin;t+=600000) {
          const s=ef.calcular(t);
          if (s.sol.alt<-.83) continue;
          const min=Number(s.hora.slice(0,2))*60+Number(s.hora.slice(3,5));
          arco.push((arco.length?'L':'M')+(5+290*min/1440).toFixed(1)+' '+altura(s.sol.alt).toFixed(1));
        }
        el('#curva-sol').setAttribute('d',arco.join(' '));
        for (const k of efem) el('[data-accion='+k+'] strong').textContent=jornada[k]||'—';
        trazada=fecha.value;
      }
      actual=ef.calcular(ms);
      const x=5+290*minutos/1440;
      for(const atributo of ['x1','x2']) el('line').setAttribute(atributo,x);
      el('circle').setAttribute('cx',x);
      el('circle').setAttribute('cy',altura(actual.sol.alt));
      el('#pos-sol').textContent='Sol · Altura '+grados(actual.sol.aparente)+' · Azimut '+grados(actual.sol.az);
      el('#pos-luna').textContent='Luna · '+Math.round(actual.luna.fase*100)+' % iluminada · Altura '+grados(actual.luna.alt);
      aviso.textContent=actual.sol.alt < -6 ? 'Noche' : actual.sol.alt < -.83 ? 'Crepúsculo' : 'Día';
    } catch (e) { aviso.textContent=e.message; }
    el('.aplicar').disabled=!actual;
    reloj.disabled=!actual&&!ciclo.velocidad;
  }
  function cargar(ms) {
    const v=ef.local(ms);
    fecha.value=v.fecha;
    hora.value=v.hora;
    actualizar();
  }
  function abrir() {
    if (panel.open) return;
    liberar();
    cargar(ciclo.ms);
    panel.showModal();
    ciclo.enPanel=true;
    ciclo.cambio();
  }
  fecha.oninput=hora.oninput=actualizar;
  rango.oninput=()=>{hora.value=hhmm(+rango.value);actualizar();};
  for (const k of efem) el('[data-accion='+k+']').onclick=()=>{
    if (!jornada?.[k]) return;
    hora.value=jornada[k];
    actualizar();
  };
  panel.oncancel=e=>{if(ocupado)e.preventDefault();};
  panel.onkeydown=e=>{
    e.stopPropagation();
    if(e.code==='KeyQ'&&!e.repeat&&!ocupado)panel.close();
  };
  panel.onclick=async e=>{
    e.stopPropagation();
    const accion=e.target.closest('button')?.dataset.accion;
    if (!accion||ocupado) return;
    if (accion==='cerrar') return panel.close();
    if (accion==='hoy') return cargar(Date.now());
    if (accion!=='inicial'&&accion!=='aplicar'&&accion!=='reloj')return;
    if(accion==='aplicar'&&!actual)return;
    const ms=actual?.ms;
    ocupado=true;
    panel.setAttribute('aria-busy','true');
    aviso.textContent='Actualizando el cielo y las sombras…';
    try {
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      if (accion==='inicial') ciclo.restaurar();
      else if (accion==='reloj' && ciclo.velocidad) ciclo.detener();
      else await ciclo.aplicar(ms,accion==='reloj'?Number(ritmo.value):0);
      panel.close();
    } catch (err) { aviso.textContent=err.message; }
    finally { ocupado=false;panel.removeAttribute('aria-busy'); }
  };
  return {abrir,panel};
}
