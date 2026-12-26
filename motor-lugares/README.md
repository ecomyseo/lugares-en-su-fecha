# motor-lugares

Das un sitio, un radio y una fecha con su hora, y monta un escenario por el que se pasea en el navegador (three.js): relieve, calles, agua, edificios, árboles, sol y estación de ese día. Cada cosa lleva apuntado si está **probada**, es **probable**, es **supuesta** o queda **fuera** por ser posterior.

No es una máquina del tiempo: reconstruye la planta y los volúmenes que se pueden fechar con datos abiertos. El aspecto de las fachadas es siempre supuesto. Lee «Límites» antes de fiarte de nada.

## Requisitos

- Python 3.10 o posterior.
- Node.js 20 o posterior.
- El motor **motor-web** (motor three.js y fábrica de datos), en una carpeta junto a esta. Si está en otro sitio, define la variable de entorno `MOTOR_WEB` o añade `"motor_web": "ruta"` a tu `lugar.json`.
- Conexión a Internet la primera vez (lo descargado se guarda y no se vuelve a pedir).
- Sirve cualquier ordenador: no hace falta Blender ni tarjeta gráfica para construir. Para pasear, un navegador con WebGL2.

## Instalación

```
pip install -r requirements.txt
cd ../motor-web
npm install
cd fabrica/piezas
npm install
```

## Ejemplo completo: Washington Square, Nueva York, 14 de junio de 1986

```
python -X utf8 crear.py ejemplos/washington_square_1986.json
python -X utf8 crear.py ejemplos/washington_square_1986.json servir
```

Abre http://127.0.0.1:8765/. Se anda con WASD o las flechas, se corre con Mayúsculas, Tab suelta el ratón, M abre el plano y las teclas 1 a 7 llevan a las vistas.

La primera vez tarda varios minutos (la construcción de fachadas es lo más lento). Todo queda en `obras/washington_square_1986/`:

| Carpeta o fichero | Qué es |
|---|---|
| `informe.md` | qué está probado, qué es supuesto y qué documentos buscar |
| `web/` | el escenario; se abre con `servidor.mjs` de motor-web |
| `revision/planta_y_aerea.png` | la planta del escenario junto a la aérea más próxima, a la misma escala y con rejilla de 50 m |
| `revision/vista*.png` | vistas a la altura de los ojos, sin navegador |
| `datos/` | descargas, `escena.json` (cada cosa con su veredicto), aéreas, fotos y cuadros por revisar |
| `salida/` | las piezas (GLB y materiales) que consume la fábrica |

## Tu propio lugar

```json
{
 "nombre": "Mi plaza",
 "centro": [40.4168, -3.7038],
 "radio": 200,
 "fecha": "1983-05-15",
 "hora": "12:00",
 "zona_horaria": "Europe/Madrid"
}
```

Las rutas son relativas a la carpeta del propio `lugar.json`.

| Campo | Obligatorio | Qué es |
|---|---|---|
| `nombre`, `fecha`, `hora`, `zona_horaria` | sí | fecha y hora locales; la zona es un nombre IANA |
| `centro` + `radio`, o `caja` `[sur, oeste, norte, este]` | sí | radio de 30 a 1500 m (200 por defecto) |
| `margen` | no | `{"antes": 5, "despues": 10}`: años alrededor de la fecha que valen como prueba |
| `carpeta` | no | dónde se guarda; por defecto `obras/<nombre>` |
| `aereas` | no | `[{"fichero": "a.jpg", "caja": [s, o, n, e], "ano": 1983, "licencia": "...", "autor": "..."}]`, con el norte arriba |
| `fotos` | no | `[{"fichero": "f.jpg", "titulo": "...", "fecha": "1984", "licencia": "..."}]` |
| `inventario_arboles` | no | `[{"fichero": "arboles.csv", "ano": 1990, "nombre": "...", "licencia": "...", "error_posicion_m": 0}]`; columnas `lat`, `lon`, `especie`, `diametro_m`, `plantado` |
| `pruebas` | no | `[{"id": "<id del informe>", "fecha": "1984", "fuente": "...", "existe": true}]`; con `"existe": false` se quita. Con `{"id": "...", "construido": "1895", "fuente": "..."}` se corrige el año equivocado de un registro (el informe lista las «fuentes en desacuerdo») |
| `descargar_aereas` | no | `false` para no bajar ninguna |
| `motor_web` | no | dónde está motor-web |

## Pasos sueltos

`python -X utf8 crear.py lugar.json <paso> [<paso>...]`

1. `recoger`: descarga relieve, OpenStreetMap, OpenHistoricalMap, catálogos de la ciudad y aéreas.
2. `fechar`: pone veredicto y prueba a cada cosa (`datos/escena.json`).
3. `construir`: genera las piezas en `salida/`.
4. `montar`: sol, fábrica de motor-web, cielo, plano y página.
5. `comprobar`: **termina en fallo** si hay un tronco en agua, calzada o edificio, un edificio fuera de época, un aviso de la fábrica o falta un fichero.
6. `informe`: `informe.md`.
7. `ver`: imágenes en `revision/`.

Para borrar las descargas y pedirlas de nuevo, elimina `datos/crudo/`.

## Cómo decide la época

| Veredicto | Cuándo |
|---|---|
| probado | un documento fechado dentro del margen lo muestra y no hay duda de que ya estaba |
| probable | un registro (catastro, `start_date`) lo fecha antes, o un documento posterior dentro del margen lo muestra |
| supuesto | nada lo fecha, o las fechas cabalgan la pedida |
| fuera | `start_date`, `year_built` o año de catastro posteriores, o `end_date` anterior. No se construye |

Con los datos abiertos casi nunca sale «probado»: eso llega cuando tú añades en `pruebas` las fotos y documentos que has mirado.

## Añadir una ciudad

Un fichero en `catalogo/` con la caja que cubre, su licencia y las direcciones de sus datos (mira `nueva_york.json`): huellas con año de construcción en GeoJSON, inventarios de árboles en JSON y aéreas en teselas. Las consultas usan la sintaxis SODA (`$where`).

## Límites reales

- **Catálogo municipal: solo Nueva York.** En otros sitios la época depende de las fechas que haya en OpenStreetMap y OpenHistoricalMap, que suelen ser pocas: casi todo saldrá «supuesto», incluidos edificios que quizá no existían.
- El catastro es el de hoy: un edificio derribado antes de hoy solo aparece si está en OpenHistoricalMap. Un año de construcción no dice cómo era la fachada entonces.
- Fachadas genéricas por año y tipo; no hay escaleras de incendios, rótulos, escaparates reales, tejados inclinados ni monumentos con su forma (un arco y pedestales genéricos).
- Sin farolas, bancos, vallas, coches ni gente.
- Calles, aceras y caminos son los de hoy, con anchos estimados.
- El relieve es el de hoy. Fuera de Estados Unidos es grosero (decenas de metros de resolución). Puentes, túneles y pasos a distinto nivel no se modelan.
- La luz no está horneada: sol con sombras y una luz ambiente sin oclusión. Solo de día.
- La estación se deduce del mes con un clima templado.
- Las aéreas anteriores a 2000 rara vez tienen servicio abierto: se apuntan para buscarlas a mano.
- `ver` es un dibujo aproximado para revisar, no lo que se verá en el navegador.
- Antes de dar un escenario por bueno hay que compararlo cuadro a cuadro con la aérea y las fotos de época (`datos/revision/cuadros.json`).

## Pruebas

```
python -X utf8 -m unittest discover -s pruebas
python -X utf8 pruebas/mutaciones.py
```

La segunda reintroduce fallos conocidos en una copia y exige que la primera los cace. Ninguna usa la red.
