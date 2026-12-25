// Mundo inventado, pasado por el mismo constructor que usa fabrica: plaza a cota 0, terraza a 6, dos escalinatas de 36 peldaños,
// pasadizo bajo la terraza, pretiles, un tronco y un lago.
import { construir } from '../../../fabrica/piezas/colision.mjs';

export const centro = [45, -50, 20];
export function inventada() {
  const suelos = [], obstaculos = [], agua = [];
  const losa = (l, x0, y0, x1, y1, z) => l.push([x0, y0, z, x1, y0, z, x1, y1, z].map(Number), [x0, y0, z, x1, y1, z, x0, y1, z]);
  const pared = (x1, y1, x2, y2, z0, z1) => obstaculos.push([x1, y1, z0, x2, y2, z0, x2, y2, z1], [x1, y1, z0, x2, y2, z1, x1, y1, z1]);
  losa(suelos, -40, -10, 40, 40, 0);                       // plaza
  losa(suelos, -40, -60, 40, -20, 6);                      // terraza
  losa(suelos, -6, -40, 6, -10, 0);                        // arcada, debajo de la terraza
  for (const x of [-18, 10]) for (let i = 0; i < 36; i++)  // escalinatas: huella 0,28 m, contrahuella 0,167 m
    losa(suelos, x, -10 - (i + 1) * 10 / 36, x + 8, -10 - i * 10 / 36, (i + 1) * 6 / 36);
  losa(suelos, -40, 40, 40, 60, -2);                       // lecho del lago
  losa(agua, -40, 40, 40, 60, -1);
  for (const [a, b] of [[-40, -18], [-10, -6], [-6, 6], [6, 10], [18, 40]]) pared(a, -20, b, -20, 6, 7);
  for (const x of [-6, 6]) pared(x, -40, x, -10, 0, 5.5);
  const limite = [[-39, -59], [39, -59], [39, 59], [-39, 59]];
  // todo en absoluto, como los datos de verdad
  const abs = t => t.map((v, i) => v + centro[i % 3]);
  const lim = limite.map(([x, y]) => [x + centro[0], y + centro[1]]);
  const col = construir({ limite: lim, suelos: suelos.map(abs), obstaculos: obstaculos.map(abs), agua: agua.map(abs),
    circulos: [[5 + centro[0], 10 + centro[1], 0.5, centro[2], 12 + centro[2]]], inicio: [centro[0], centro[1], centro[2]], z0: centro[2] });
  return { mundo: { centro, limite: lim }, json: col.json, datos: col.bin, suelos, obstaculos };
}
