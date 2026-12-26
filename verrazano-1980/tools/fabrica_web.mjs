// La fábrica de motor-web para el parque:   node tools/fabrica_web.mjs      (desde cualquier carpeta)
//
// Aplica las fichas de material que zona.json trae solo para la web (fabrica.fichas) y corrige al cargarla, sin tocar motor-web,
// dos cosas de fabrica.mjs:
// 1. Da el mismo nombre de fichero («tex/entorno_...ktx2») a todas las texturas que una pieza toma de otra con «../» y se cae.
// 2. Tira el color de vértice del suelo si la ficha no dice «color_vertice», y el sombreador de suelo lo multiplica siempre:
//    sin él el suelo sale negro, solo con el brillo del cielo.
// Cuando la fábrica lo arregle, este fichero sobra: node fabrica/piezas/fabrica.mjs D:/dev/verrazano-1980/web
import {registerHooks} from 'node:module';

const FABRICA = 'file:///D:/dev/motor-web/fabrica/piezas/fabrica.mjs';
const CAMBIOS = [
  ["materiales[r] = {...d, pieza};", "materiales[r] = {...d, ...Z.fabrica.fichas?.[r], pieza};"],
  ["basename(nombre ?? clave, '.png')", "basename(clave, '.png')"],
  ["(d?.color_vertice || d?.tipo === 'hierba')", "(d?.color_vertice || d?.tipo === 'hierba' || d?.tipo === 'suelo')"],
];

registerHooks({
  load(url, contexto, siguiente) {
    const r = siguiente(url, contexto);
    if (url !== FABRICA) return r;
    let fuente = r.source.toString();
    for (const [mal, bien] of CAMBIOS) {
      if (fuente.includes(mal)) fuente = fuente.replace(mal, bien);
      else console.log('AVISO fabrica_web: ya no está', mal);
    }
    return {...r, source: fuente};
  },
});

process.argv[2] = 'D:/dev/verrazano-1980/web';
await import(FABRICA);
