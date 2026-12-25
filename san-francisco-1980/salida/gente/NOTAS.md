# La gente de California Street, sábado 6 de septiembre de 1980

## Qué hay

- **Cuerpos**: avatares de Microsoft Rocketbox (licencia MIT, personajes sintéticos, sin rostros de personas reales), bajados por `bajar.py` a `D:/dev/san-francisco-1980_dl/gente/`.
  La ropa se ha reteñido a los colores de las fotos de 1979-1981 (conserva pliegues y costuras), con vaqueros de campana, grano de tela, rojeces en la piel y sombra de contacto en el
  color de vértice. Cabezas cambiadas de cuerpo para la población chinoamericana. Complementos modelados: gafas, cámaras, periódico, bolsas rosas, bolsos, cartera, caja, mochila, placa, galones.
- **Quietos**: `instancias.json` + `<persona>_<postura>[_lod1|_lod2].glb` (nivel 0: 7.000-7.600 triángulos; 1: 1.900; 2: 460). Ranuras: `gente_a0`…`gente_a6` (atlas de 2048, siete personas por hoja) y `gente_pelo`.
- **Pasajeros**: `pasajeros.json` = `{malla_del_tranvía: [[malla, x, y, z, giro_grados, escala]]}`, ejes del coche (x delante, y izquierda, z desde el raíl).
- **Los que andan**: `caminantes.json` + `caminantes/`; el módulo es `D:/dev/motor-web/src/motor/caminantes.js`.

## Orden de los guiones

`bajar.py` → `extraer.py` (Blender) → `hacer.py` → `colocar.py --rehacer` → `caminar.py` → `publicar.py`. `hoja.py` (Blender) pinta las figuras para mirarlas; `brazos.py` avisa si alguna de pie queda con los brazos abiertos. `colocar.py` deja `comprobacion.txt`.
Si cambian otras piezas, repetir `colocar.py --rehacer` y `caminar.py --rutas`.

## Para montar los que andan

1. `python -X utf8 publicar.py` copia a `web/gente/` (no a `web/datos/`, que `fabrica` borra).
2. En `web/index.html`, después de `await motor.cargar(...)`:
   `const {crearCaminantes} = await import('/src/motor/caminantes.js'); await crearCaminantes(motor, 'gente/');`
3. Las ranuras `gente_*` tienen que estar en `mundo.json` (las pone `fabrica` con las figuras quietas).

## Formato de `caminantes.json`

```
{"version": 1,
 "modelos": [{"nombre", "velocidad": m/s (la del pie, sin patinar), "periodo": s del ciclo, "fotogramas": 20,
   "niveles": [{"glb", "vat", "nv", "ancho": 1024, "filas", "tri", "hasta_m",
                "primitivas": [{"material", "base": primer vértice de la primitiva en la textura, "nv"}]}]}],
 "rutas": [{"p": [[x, y, z]] del juego, por la acera, "esperas": [{"m": metros de ruta del bordillo, "sentido": 1|-1, "s", "eje", "x", "y": centro del cruce}]}],
 "caminantes": [{"modelo", "ruta", "s0": m, "sentido": 1|-1, "fase": 0..1, "lado": m, "escala"}]}
```

`vat`: RGBA en media precisión, sin cabecera, textura de `ancho` × (2 · fotogramas · filas). Vértice `i` (índice del GLB más `base`), fotograma `f`: posición en el téxel
`(i % 1024, f · filas + i // 1024)`; normal, igual más `fotogramas · filas` filas. Ejes locales del GLB (Y arriba, +x delante, pies en 0). El orden de los vértices es el del GLB: no pasar
esas mallas por `fabrica` ni por meshopt.

## Supuesto (no probado)

Quién está exactamente en cada sitio y lo que lleva: las fotos dan la esquina de Grant y el tipo de ropa; el resto se ha repartido por densidad. Los uniformes del Muni, portero y botones son sobrios
(sin insignias de empresa).
