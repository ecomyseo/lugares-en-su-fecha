// node choques.mjs [carpeta de datos]  — anda por una colisión inventada (y por la de fabrica, si se da) a distintos fotogramas.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Colision } from '../colision.js';
import { Paseo, OJOS, ANDAR, CORRER } from '../paseo.js';
import { inventada, centro } from './inventada.js';

const { mundo, json, datos } = inventada();
const col = new Colision(json, datos, centro);
const SUR = Math.PI, NORTE = 0;
let n = 0;

function andar(x, y, z, rumbo, seg, fps = 30, m = {}) {
  const p = new Paseo(col);
  p.poner(x, y, z + OJOS);
  p.rumbo = rumbo;
  let salto = 0, ojo = p.ojos()[2];
  for (let i = 0; i < seg * fps; i++) {
    p.avanzar(1 / fps, { adelante: 1, lado: 0, subir: 0, correr: false, saltar: false, ...m });
    const o = p.ojos()[2];
    salto = Math.max(salto, Math.abs(o - ojo));
    ojo = o;
  }
  return Object.assign(p, { salto });
}
const prueba = (nombre, f) => { f(); n++; console.log('bien:', nombre); };

prueba('la velocidad no depende de los fotogramas', () => {
  const d = [5, 20, 30, 60, 144].map(f => andar(20, 0, 0, NORTE, 5, f).p[1]);
  assert.ok(Math.max(...d) - Math.min(...d) < 0.03, d.join(' '));
  assert.ok(Math.abs(d[1] - (5 * ANDAR - ANDAR / 10)) < 0.1, String(d[1]));
  const carreras = [5, 30, 60, 144].map(f => andar(20, 0, 0, NORTE, 3, f, { correr: true }));
  assert.ok(carreras.every(p => p.p[1] > 13 && p.p[1] < 15 && Math.abs(p.velocidad() - CORRER) < 0.001));
  assert.ok(Math.max(...carreras.map(p => p.p[1])) - Math.min(...carreras.map(p => p.p[1])) < 0.06);
});
prueba('la zancada se alarga y la carrera acelera sin ventaja en diagonal', () => {
  const p = andar(20, 0, 0, NORTE, 2, 60);
  assert.ok(Math.abs(p.andado / p.pasos - 0.88) < 0.001 && ANDAR > 1.6);
  const tramo = segundos => {
    for (let i = 0; i < segundos * 60; i++) p.avanzar(1 / 60, { adelante: 1, lado: 1, correr: true });
    return p.velocidad();
  };
  const a = tramo(0.25), b = tramo(0.5), c = tramo(1.5);
  assert.ok(ANDAR < a && a < b && b < c && Math.abs(c - CORRER) < 0.01, [a,b,c].join(' '));
  assert.ok(p.andado / p.pasos > 1);
  for (let i = 0; i < 40; i++) p.avanzar(1 / 60, { adelante: 0, lado: 0 });
  assert.equal(p.velocidad(), 0);
});
prueba('el paseo sencillo respeta las escaleras, la pared y el vuelo separado', () => {
  const p = new Paseo(col);
  p.poner(-14, -6, OJOS);
  p.rumbo = SUR;
  p.cambiarFisica(false);
  for (let i = 0; i < 300; i++) p.avanzar(1 / 30, { adelante: 1, lado: 0, saltar: true });
  assert.ok(p.enSuelo && p.piso === 6 && p.p[2] === 6);
  p.poner(-28, -30, 6 + OJOS);
  p.rumbo = NORTE;
  for (let i = 0; i < 200; i++) p.avanzar(1 / 30, { adelante: 1, lado: 0, correr: true });
  assert.ok(p.p[1] <= -20.2 && p.p[1] > -21);
  p.avanzar(1 / 30, { adelante: 0, lado: 0 });
  assert.equal(p.velocidad(), 0);
  p.alternar();
  const xyz = [...p.p];
  p.cambiarFisica(true);
  assert.ok(p.volando);
  assert.deepEqual(p.p, xyz);
  p.alternar();
  assert.equal(p.p[2], 6);
});
prueba('un toque corto salta una vez y mantener espacio no repite el salto', () => {
  for (const mantener of [false, true]) {
    const p = new Paseo(col);
    p.poner(20, 10, OJOS);
    let saltos = 0;
    for (let i = 0; i < 480; i++) {
      const suelo = p.enSuelo;
      p.avanzar(1 / 240, { adelante: 0, lado: 0, saltar: mantener || i === 0 });
      if (suelo && !p.enSuelo) saltos++;
    }
    assert.ok(p.enSuelo && saltos === 1 && p.pasos === 0);
  }
});
prueba('las esquinas cerradas bloquean y la altura máxima de un peldaño se admite', () => {
  const c = new Colision({ ...json, n: [2,2], capas: 1, origen: [0,0], z0: 0, paso: 1, escala: 0.01, escalon: 0.42 },
    new Int16Array([100, json.vacio, json.vacio, 142]), [0,0,0]);
  assert.equal(c.suelo(1.5, 1.5, 1), 1.42);
  const n = c.mover(0.99, 0.99, 1, 0.03, 0.03);
  assert.ok(!n || n[0] < 1 || n[1] < 1);
});
prueba('subir la escalinata sin tirones', () => {
  const p = andar(-14, -6, 0, SUR, 12);
  assert.ok(Math.abs(p.p[2] - 6) < 1e-6 && p.p[1] < -20, p.p.join(' '));
  assert.ok(p.salto < 0.08, 'salto de la vista por fotograma ' + p.salto);
});
prueba('bajarla', () => {
  const p = andar(-14, -24, 6, NORTE, 12);
  assert.ok(Math.abs(p.p[2]) < 1e-6 && p.p[1] > -10, p.p.join(' '));
  assert.ok(p.enSuelo && p.salto < 0.08, String(p.salto));
});
prueba('bajo la terraza se sigue en el piso de abajo', () => {
  const p = andar(0, -5, 0, SUR, 15);
  assert.ok(p.p[2] === 0 && p.p[1] < -20 && p.p[1] >= -40, p.p.join(' '));
});
prueba('el pretil no se atraviesa ni corriendo ni saltando', () => {
  for (const saltar of [false, true]) {
    const p = andar(-28, -30, 6, NORTE, 5, 15, { correr: true, saltar });
    assert.ok(p.p[1] <= -20.2 && p.p[2] >= 6 - 1e-6, p.p.join(' '));
  }
});
prueba('en diagonal contra una pared se resbala', () => {
  const p = andar(-30, -22, 6, NORTE + 0.7, 4);
  assert.ok(p.p[0] > -27 && p.p[1] <= -20.2, p.p.join(' '));
});
prueba('el tronco para', () => {
  const p = andar(5.05, 5, 0, NORTE, 6);
  assert.ok(Math.hypot(p.p[0] - 5, p.p[1] - 10) >= 0.65, p.p.join(' '));
});
prueba('no se entra en el agua', () => {
  const p = andar(20, 30, 0, NORTE, 15, 30, { correr: true });
  assert.ok(p.p[2] === 0 && p.p[1] <= 40 && p.p[1] > 39.3, p.p.join(' '));
});
prueba('no se sale del límite', () => {
  const p = andar(30, 20, 0, Math.PI / 2, 15, 30, { correr: true });
  assert.ok(p.p[0] <= 39 && p.p[0] > 38.3, p.p.join(' '));
});
prueba('saltar sube poco y vuelve', () => {
  const p = new Paseo(col);
  p.poner(20, 10, OJOS);
  let alto = 0;
  for (let i = 0; i < 60; i++) { p.avanzar(1 / 60, { adelante: 0, lado: 0, subir: 0, saltar: i === 0 }); alto = Math.max(alto, p.p[2]); }
  assert.ok(alto > 0.3 && alto < 0.4 && p.p[2] === 0 && p.enSuelo, String(alto));
});
prueba('volar y aterrizar en sitio firme', () => {
  const p = andar(20, 10, 0, NORTE, 0.1);
  p.alternar();
  p.cabeceo = 0.5;
  for (let i = 0; i < 300; i++) p.avanzar(1 / 30, { adelante: 1, lado: 0, subir: 1 });
  assert.ok(p.p[2] > 20 && p.p[1] > 59, p.p.join(' '));       // volando sí se sale y se pasa el agua
  p.alternar();
  assert.ok(!p.volando && p.p[2] >= -1 && p.p[1] <= 40, p.p.join(' '));
});
prueba('un fichero de otro tamaño se denuncia', () => {
  assert.throws(() => new Colision(json, datos.subarray(1), centro), /colision\.bin/);
});
prueba('rendimiento: un fotograma de física', () => {
  const p = andar(20, 0, 0, NORTE, 0.1);
  const t = performance.now();
  for (let i = 0; i < 3000; i++) { p.rumbo += 0.01; p.avanzar(1 / 30, { adelante: 1, lado: 0, subir: 0 }); }
  const ms = (performance.now() - t) / 3000;
  console.log(`      ${ms.toFixed(3)} ms por fotograma`);
  assert.ok(ms < 0.5);
});

// con los datos de verdad: desde cada vista a pie se anda en 16 direcciones sin salir nunca del suelo ni dar saltos
if (process.argv[2]) prueba('la colisión de ' + process.argv[2], () => {
  const d = process.argv[2], zona = JSON.parse(readFileSync(d + '/../zona.json', 'utf8'));
  const j = JSON.parse(readFileSync(d + '/colision.json', 'utf8')), b = readFileSync(d + '/colision.bin');
  const real = new Colision(j, new Int16Array(b.buffer, b.byteOffset, b.length / 2), zona.centro), [cx, cy, cz] = zona.centro;
  for (const v of zona.vistas) {
    const [x, y, z] = v.pos;
    const piso = real.sitio(x - cx, y - cy, z - cz - OJOS + 1);
    if (!piso || Math.abs(z - cz - OJOS - piso[2]) > 0.6) { console.log(`      ${v.nombre}: sin piso bajo la cámara`); continue; }
    let lejos = 0, salto = 0;
    for (let k = 0; k < 16; k++) {
      const p = new Paseo(real);
      p.poner(x - cx, y - cy, z - cz);
      p.rumbo = k * Math.PI / 8;
      let ojo = p.ojos()[2];
      for (let i = 0; i < 30 * 30; i++) {
        p.avanzar(1 / 30, { adelante: 1, lado: 0, subir: 0, correr: true });
        const o = p.ojos()[2];
        salto = Math.max(salto, Math.abs(o - ojo)); ojo = o;
        assert.ok(real.suelo(p.p[0], p.p[1], p.piso) !== null, `${v.nombre}: fuera del suelo en ${p.p}`);
      }
      lejos = Math.max(lejos, Math.hypot(p.p[0] - (x - cx), p.p[1] - (y - cy)));
    }
    console.log(`      ${v.nombre}: hasta ${lejos.toFixed(0)} m, salto máximo de la vista ${(salto * 100).toFixed(1)} cm por fotograma`);
  }
});
console.log(n, 'pruebas');
