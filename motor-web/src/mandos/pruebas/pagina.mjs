// node pagina.mjs <carpeta nueva>: monta una web de prueba (motor de pega con three, colisión inventada, datos reales de los mandos).
import { mkdirSync, writeFileSync, cpSync } from 'node:fs';
import { join } from 'node:path';
import { inventada } from './inventada.js';

const dir = process.argv[2];
mkdirSync(join(dir, 'datos'), { recursive: true });
cpSync('D:/dev/central-park-1981/web/mandos', join(dir, 'mandos'), { recursive: true });
const { mundo, json, datos, suelos, obstaculos } = inventada();
// para pintarlo, los mismos triángulos en ejes de three.js
const tres = l => l.flatMap(t => [0, 3, 6].flatMap(i => [t[i], t[i + 2], -t[i + 1]]));
writeFileSync(join(dir, 'datos/dibujo.json'), JSON.stringify([tres(suelos), tres(obstaculos)]));
writeFileSync(join(dir, 'datos/mundo.json'), JSON.stringify({ ...mundo, version: 1, colision: { f: 'colision.bin', json: 'colision.json' } }));
writeFileSync(join(dir, 'datos/colision.json'), JSON.stringify(json));
writeFileSync(join(dir, 'datos/colision.bin'), Buffer.from(datos.buffer));
writeFileSync(join(dir, 'index.html'), `<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Prueba</title>
<style>html,body{margin:0;height:100%;overflow:hidden}canvas#lienzo{display:block;width:100%;height:100%}</style>
<script type="importmap">{"imports":{"three":"/vendor/three/three.module.js"}}</script>
<canvas id="lienzo"></canvas>
<script type="module">
import * as THREE from 'three';
import {crearMandos} from '/src/mandos/index.js';
const lienzo = document.getElementById('lienzo');
const r = new THREE.WebGLRenderer({canvas: lienzo});
r.setSize(innerWidth, innerHeight, false);
const camara = new THREE.PerspectiveCamera(52, innerWidth / innerHeight, 0.25, 500), escena = new THREE.Scene();
escena.background = new THREE.Color(0x9db4cc);
const mundo = await (await fetch('datos/mundo.json')).json();
const [s, p] = await (await fetch('datos/dibujo.json')).json();
const pon = (v, color) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  g.computeVertexNormals();
  escena.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({color, side: 2})));
};
pon(s, 0xb9ac92); pon(p, 0x7d6a55);
const sol = new THREE.DirectionalLight(0xffffff, 2); sol.position.set(-3, 5, 2);
escena.add(sol, new THREE.AmbientLight(0xffffff, 0.8));
const antes = [];
let raf = 0, ultimo = 0, cuadros = 0;
const uno = dt => { antes.forEach(f => f(dt)); r.render(escena, camara); cuadros++; };
const bucle = t => { raf = requestAnimationFrame(bucle); if (t - ultimo < 30) return; uno(Math.min((t - ultimo) / 1000, 0.1)); ultimo = t; };
const motor = {lienzo, base: 'datos/', mundo, camara, renderer: r, alCada: f => antes.push(f), calidad: n => { motor.q = n; },
  empezar() { if (!raf) { ultimo = performance.now(); raf = requestAnimationFrame(bucle); } },
  pausar() { cancelAnimationFrame(raf); raf = 0; }, pintar: () => uno(0), get cuadros() { return cuadros; },
  medidas: () => ({fps: 30, ms_cpu: 1.2, ms_gpu: 8.4, llamadas: r.info.render.calls, triangulos: r.info.render.triangles, mb_texturas: 0, mb_mallas: 0, escala: 1})};
const zona = {vistas: [
  {nombre: 'plaza', titulo: 'La plaza', pos: [50, -52], mira: [31, -71, 2]},
  {nombre: 'alta', titulo: 'Desde arriba', pos: [45, -20, 70], mira: [45, -80, 20]}]};
const mandos = await crearMandos(motor, {zona});
window.juego = {motor, mandos, ver: n => mandos.ver(n), ir: (...a) => mandos.ir(...a)};
motor.pintar();
motor.empezar();
document.title = 'LISTO';
</script>`);
