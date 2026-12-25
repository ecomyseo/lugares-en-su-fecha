# Construcción en 3D de California Street, 1980

Se lee después de `CLAUDE.md`. El juego se pinta con el motor web `D:\dev\motor-web` (three.js, WebGL2; su `CONTRATO.md` dice qué hace cada campo). Las piezas
llevan el mismo formato que las de Central Park, así que también servirían para Unreal.

## El momento

**Sábado 6 de septiembre de 1980, 16:00.** Sol en azimut 243°, altura 39° (la tarde de la foto HAER de septiembre de 1981 y de la aérea de 1981). Cielo limpio con algo de bruma
hacia la bahía. Al bajar la calle hacia el este el sol queda detrás y a la izquierda: las fachadas que miran a poniente y las de la acera norte tienen sol rasante; las de la acera sur
están en sombra.

## Qué hay que construir: `datos/objetos.json`

Un solo inventario, ya sin repetidos (lo hace `tools/unificar.py`; los descartes, en `datos/descartados.json`). Cada objeto trae `pieza` (quién lo construye), `s`, `t`, `z` (suelo), `s_t` y
`huellas` en los edificios, y `descripcion` con materiales y colores. **Cada agente construye los objetos de su pieza y ninguno más.** Los informes de `datos/investigacion/*.md` y
`datos/rotulos/*.md` dicen de dónde sale cada dato. Lo que hoy existe y es posterior a 1981 no se pone.

| pieza | qué es | calle (s, t) |
|---|---|---|
| `suelo` | calzada, bordillos, aceras, vías del cable car, pintura, tapas, callejones, solares, patios | toda la banda |
| `mobiliario` | farolas, semáforos, señales, parquímetros, hidrantes, buzones, garita de Powell, poste de la sirena | calle |
| `vehiculos` | tranvías de cable, coches de 1965 a 1980, taxi | calle |
| `vegetacion` | los 84 árboles del plano y los arbustos | todo |
| `carteles` | rótulos, neones, toldos con letras, placas, banderas de rótulo | todo |
| `fondo` | edificios sin foto de la banda, el resto de la ciudad, puente de la bahía, bahía y colinas | detrás |
| `catedral` | Grace Cathedral, Cathedral House, Diocesan House, colegio, verja Crocker, aparcamiento | s −137 a −9, t 9 a 97 |
| `masonic` | Masonic, hotel Huntington, 1055, garaje 1045, 1021, 1001 | s −95 a 137, t −85 a −9 |
| `parque` | Huntington Park entero (suelo, fuentes, bancos, muros, caseta) | s 9 a 62, t 9 a 100 |
| `mansion` | la casa: mansión Flood, verja de bronce, jardines | s 62 a 139, t 9 a 100 |
| `fairmont` | Fairmont de 1907, anexo de KSFO, cuerpo de Powell, torre | s 155 a 285, t 9 a 101 |
| `mark_stanford` | Mark Hopkins y Stanford Court | s 155 a 285, t −95 a −9 |
| `powell_stockton` | las dos aceras de Powell a Stockton (University Club, garaje del 875...) | s 301 a 433 |
| `stockton_grant` | las dos aceras de Stockton a Grant (600 Stockton, Sing Chong, Sing Fat...) | s 448 a 577 |
| `old_st_marys` | Old St. Mary's y su casa parroquial | s 587 a 630, t 14 a 65 |
| `plaza` | St. Mary's Square, su podio, Quincy y los edificios de Grant 562 y California 675 | s 587 a 716, t −100 a −9 |
| `kearny` | International Building, Hartford, Pacific Mutual, 555 California y las casas viejas de Kearny | s 632 a 800 |

## Medidas y encaje

- Ejes del juego: metros, x este, y norte, z altitud real. La calle, `geo.de_calle(s, t)`. El suelo sin edificios, `geo.terreno()(x, y)`; el definitivo, `tools/cota.py` (lo escribe `suelo`).
- **La fachada va en la línea de la huella oficial** (`geo.capa("edificios")`, campo `sf16_bldgid` = `huellas`). Ni un metro delante ni detrás: los carteles, los toldos y las aceras cuentan con ello.
- Los muros bajan **1,5 m por debajo del suelo** para que la cuesta no enseñe rendijas. Los portales arrancan a la cota de su punto de la acera.
- **Tejados y alturas reales**: `datos/base/tejados.npz` (`z23`, `z10`: altitud medida con láser, 10 celdas por metro, s de −85 a 765, t de −104 a 108; se lee con `tools/tejados.py`). Las cornisas,
  petos, casetones y torreones se ponen a esas cotas.
- **El color** sale, por este orden: de foto en color de antes de 1983, de foto moderna del mismo material sin repintar, de la descripción escrita. Lo demás se marca como no probado.
- Suelos con dueño: `datos/terrenos.json` (lo escribe `suelo` lo primero): polígonos de suelo que hace cada pieza (parque, mansión, catedral, plaza, patios). `suelo` hace todo lo demás, aceras incluidas.

## Lo común: `salida/comun/` y `blender/kit.py`

- `salida/comun/materiales.json`: materiales compartidos, ranuras `c_*` (ladrillos, piedras, estucos, hormigones, metales, pinturas, tejas, vidrios de ventana...). **Se usan antes que uno propio**: cada textura
  nueva cuesta memoria. El color de cada edificio se da por color de vértice (`kit.color`), no con otra textura. Una pieza solo añade ranuras propias (`<pieza>_*`) para lo que es único: relieves,
  vidrieras, azulejos, letreros.
- `blender/kit.py`: constructor de mallas (muros con huecos, ventanas, cornisas con su perfil, columnas, balaustres, arcos, almohadillado, escaleras de incendios, verjas...), oclusión en el color de vértice,
  niveles de detalle y exportación. La cabecera del fichero es el manual.
- `blender/ver.py`: pinta en Cycles, por CPU, una o varias piezas de `salida/` con sus materiales, su sol y su cielo, desde un punto de la calle.

## Entrega: `salida/<pieza>/`

- `<malla>.glb` (nivel 0), `<malla>_lod1.glb`, `<malla>_lod2.glb`: metros, `export_yup=True`, **sin imágenes dentro**, `COLOR_0` con el tinte y la oclusión, UV en metros reales divididos por el lado de la textura.
- `instancias.json`: `{"mallas": {"<malla>": {"lods": 3, "colision": "compleja|caja|ninguna", "sombra": true, "distancia_max": 0, "pantallas": [1.0, 0.25, 0.08]}}, "instancias": {"<malla>": [[x, y, z, giro_grados, escala], ...]}}`.
  Los edificios van en una instancia en `[x0, y0, 0, 0, 1]` o ya en coordenadas del mundo con `[0, 0, 0, 0, 1]`; lo repetido (bancos, balaustres sueltos, farolas), con instancias.
- `materiales.json` solo con las ranuras propias. `tex/`: PNG con lado potencia de 2, 2048 como mucho, normales en OpenGL.
- `NOTAS.md`: qué hay, con qué fuente, qué se ha supuesto. `datos/dudas/<pieza>.json`: lista de lo que no está probado, `[{"que", "por_que", "que_haria_falta"}]`.
- Los guiones, en `salida/<pieza>/*.py`: se pueden repetir de una vez con `gen.py`.

## Presupuesto (es una gráfica integrada)

| pieza | triángulos nivel 0 | texturas propias |
|---|---|---|
| `catedral`, `mansion`, `fairmont`, `old_st_marys` | 260.000 | 40 MB en la gráfica |
| `masonic`, `mark_stanford`, `powell_stockton`, `stockton_grant`, `kearny`, `parque`, `plaza` | 200.000 | 25 MB |
| `suelo` | 250.000 | 60 MB |
| `mobiliario` | 4.000 por objeto | 20 MB |
| `vehiculos` | 14.000 por coche, 45.000 por tranvía | 60 MB |
| `vegetacion` | 12.000 por árbol | 60 MB |
| `carteles` | 40.000 en total | 40 MB |
| `fondo` | 300.000 | 60 MB |

Nivel 1, la cuarta parte (se ve de 45 a 150 m); nivel 2, la vigésima (a partir de 150 m, y desde ahí las ventanas tienen que seguir viéndose). El kit quita detalle por capas; no hace falta diezmar.

## La vara de medir

- Una foto real del mismo sitio al lado del render, desde el mismo punto. Se miran ampliados los dos. Si se nota que es un juego, se rehace.
- A pie, de 1 a 30 m: ventanas hundidas en su hueco con marco, hojas y alféizar; cornisas con su perfil; juntas; suciedad bajo los alféizares y en los zócalos; vidrio con reflejo y cortinas; puertas con tiradores,
  peldaños, buzones, interfonos, bajantes, respiraderos.
- Nada de cajas con una foto pegada. Nada de ornamento «genérico» donde una foto enseña el de verdad.
- Lo que no se ve en ninguna foto se resuelve con lo que se sabe (año, plantas, uso, altura medida) y del modo más sobrio, y se apunta en `datos/dudas/`.

## Fotos

- `referencia/<area>/` (con licencia, `indice.json`): se pueden usar también como textura de relieves y rótulos, con su crédito en `salida/<pieza>/CREDITOS.md`.
- Con derechos: **solo se miran** (sfinfilm.com, bayarearadio.org, theradiohistorian.com, opensfhistory.org, foundsf.org...). Las mejores de la calle: `https://sfinfilm.com/wp-content/uploads/2018/05/70scalifoneuse.jpg`
  (3505 x 6821: Hartford, University Club, garaje del 875 con el indio, garita y tranvía) y las entradas de sfinfilm.com sobre Nob Hill, Crest Garage y California Street. Se bajan al scratchpad propio
  para verlas con Read, no al proyecto, y no se convierten en texturas.
- Prohibido: historicaerials.com y Google (Maps, Street View, Earth). Peticiones con User-Agent `map-research/1.0`, sin datos del usuario.
- La hoja más útil de todas: `referencia/calle/HAER_CA-12-4_California_hacia_el_este_1981_mini.jpg` y `referencia/powell_stockton/HAER_CA-12-4_vista_este_California_c1981.jpg` (dominio público, septiembre de 1981).

## Máquina y convivencia

- El usuario está trabajando en el ordenador. Se puede llegar al 90 % de CPU, pero todo con prioridad baja (`nice -n 15` en Git Bash). **Cada agente, un proceso pesado a la vez**; Blender con `-t 3`. Memoria: como mucho 2 GB
  por proceso. Cerrar lo arrancado.
- Renders por CPU, 960 x 540 como mucho y 24 a 48 muestras con reducción de ruido. Nada de navegador ni de Unreal: el motor lo prueba quien monta.
- Órdenes de menos de un minuto en primer plano; lo largo, en segundo plano con su registro.
- Cada uno escribe solo en `salida/<su pieza>/`, `renders/`, `datos/dudas/<su pieza>.json` y los ficheros que aquí se le asignan. Lo de los demás se lee.
- Ficheros con la herramienta Write; nada de heredoc a fichero ni `python -c` con comillas dobles. Sin git. No borrar lo que no se ha creado.
- Un fallo en lo común se arregla en lo común si es de una línea y se apunta al final de este fichero; si es mayor, se rodea y se cuenta en el informe.

## Cambios

- **24/12, 14:50. Fotos nuevas del usuario, a color y de 1979 y 1983: leer `datos/fotos_usuario.md` antes de seguir.** Están en `referencia/usuario/`. Mandan sobre los inventarios. Cambian cosas ya hechas: el «palo con altavoces» es un
  poste de **madera** con las bocinas cortas y anchas; el frente del cable car 51 se ve entero; hay carteles nuevos en Grant (PARKING / St. Mary's Square Garage, City of Shanghai, Chinatown wax museum con bombillas).
- `blender/kit.py`, `blender/ver.py` y `salida/comun/` (37 materiales) ya están. La cabecera de `kit.py` es el manual.
- **24/12, 15:12. El usuario ha visto el previo en el navegador: «me gusta que funcione en navegador... haz todos así pero sube la calidad, debe ser más realista».** Los tres juegos (San Francisco, Central Park y el parque de Brooklyn) van con este motor. El
  realismo pesa ahora tanto como el gasto: texturas nítidas a un metro, sombras con detalle, vidrios que reflejan lo que tienen enfrente, hojas a su tamaño, suciedad y desgaste. Se compara siempre con una foto real del mismo sitio.
