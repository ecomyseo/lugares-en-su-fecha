# motor-web: motor three.js común para Central Park 1981 y San Francisco 1980

## Qué pide el usuario

- «Si en vez de usar Unreal puedes usar three.js con la misma calidad y no consumiendo 100 % de recursos del ordenador, haz una prueba.»
- «El parque de Central Park, haz un previo con three.js a ver si se puede hacer sin consumir recursos a lo bestia.»
- Rechaza los gráficos pobres y todo lo inventado. La vara de medir es una foto real del mismo sitio.
- **Brújula siempre a la vista** con los puntos cardinales, en todos los escenarios. Tab suelta el ratón, M abre el mapa, F9 graba vídeo.

## Presupuesto (Radeon Vega 7 integrada, 12 hilos, memoria compartida; ventana de 1600 x 900)

| | tope |
|---|---|
| GPU por fotograma, en la vista más cargada | 12 ms |
| Hilo principal por fotograma | 4 ms |
| Llamadas de dibujo por fotograma | 450 |
| Triángulos en pantalla (sin las sombras guardadas) | 1,8 millones |
| Texturas y mallas en la GPU | 600 MB |
| `web/datos/` en disco | 250 MB |
| Arranque hasta poder andar | 20 s |

Modo normal: 30 fotogramas por segundo **de verdad** (no se dibuja más). Modo fluido: 60. En pausa, con la pestaña oculta o la ventana sin foco, cero
fotogramas. Si un fotograma se pasa del tiempo, baja la resolución interna sola (de 100 % a 60 %) y la sube cuando sobra.

## Con qué se consigue la calidad sin gastar

El sol no se mueve, así que casi toda la luz se calcula una vez:

1. **Luz indirecta horneada** en una rejilla de sondas (Cycles, fuera de línea): cielo más rebotes. Se lee con tres texturas 3D.
2. **Sol en tiempo real con mapas de sombra guardados**: uno cercano de 4096 que solo se repinta cuando el jugador se aleja más de 10 m del centro, y uno
   de toda la zona que se pinta una vez. Lo que se mueve lleva su propia sombra pequeña.
3. **Cielo y reflejos** de un panorama horneado con el mismo sol; el lago lleva un reflejo plano pequeño (512 x 288) que se renueva cada tres fotogramas
   y solo si se ve el agua.
4. **Texturas comprimidas para la GPU** (BC7 color y hojas, BC5 normales, BC4 rugosidad, con todos sus niveles) y mallas `EXT_meshopt_compression`.
5. **Instancias, niveles de detalle y descarte por celdas**; lo estático de una misma ranura, fundido por celdas.
6. Un solo pase HDR con MSAA 4x y `alphaToCoverage` en las hojas; después, oclusión de contacto a media resolución si cabe, brillo suave y curva AgX.

Motor gráfico: **WebGL2 con `THREE.WebGLRenderer`**, sombreadores propios en GLSL 3 (`ShaderMaterial`), módulos ES sin empaquetador (importmap a
`motor-web/vendor/`, copiado de `node_modules`). Nada se pide a Internet al jugar.

## Ejes

Los datos van en los ejes del juego: metros, **x este, y norte, z arriba**, z altitud real. En three.js: `X = x, Y = z, Z = -y`. El giro de una instancia
son grados antihorarios vistos desde arriba, desde el este: `rotation.y = giro * PI / 180`. Los GLB ya vienen con la Y arriba (`export_yup`).
La precisión de la GPU obliga a restar el centro de la zona: `mundo.json` lo trae en `centro` y todo lo que va a la GPU se guarda relativo a él.

## Carpetas y dueños (cada agente escribe solo en lo suyo)

```
D:\dev\motor-web\
  package.json, vendor\, servidor.mjs            motor
  src\motor\     carga, escena, niveles, sombras, postproceso, calidad adaptativa      motor
  src\materiales\  sombreadores de todas las fichas de materiales.json y del agua      materiales
  src\mandos\    paseo, choques, brújula, mapa, vídeo, menú, sonido                    mandos
  fabrica\piezas\  de salida\ a web\datos\                                             fabrica
  fabrica\luz\     sondas, cielo                                                       luz
  medir\           consumo                                                             medidor
D:\dev\central-park-1981\web\     index.html, zona.json, jugar_web.bat, datos\ (generado)
```

De `D:\dev\central-park-1981` y `D:\dev\verrazano-1980` todo lo demás es **solo lectura**.

## `web/datos/mundo.json` (lo escribe `fabrica`)

```
{
 "version": 1,
 "centro": [x, y, z],                        // origen de todo lo que va a la GPU
 "limite": [[x, y], ...],                    // polígono por el que se puede andar
 "texturas": {"<pieza>/tex/x.png": {"f": "tex/<pieza>_x.ktx2", "uso": "color|normal|rugosidad|datos", "alfa": false, "ancho": 2048, "alto": 2048}},
 "materiales": {"<ranura>": {...la ficha de materiales.json tal cual, "pieza": "bethesda"}},
 "lotes": [{"f": "mallas/lote_x.glb", "caja": [x0, y0, z0, x1, y1, z1], "ranuras": ["beth_sillar"], "tri": 1234, "desde_m": 0, "hasta_m": 60, "sombra": true}],
 "mallas": {"<malla>": {"lods": [{"f": "mallas/x.glb", "tri": 1234, "hasta_m": 40}, ...], "caja": [...], "radio": 3.1, "sombra": true}},
 "instancias": {"<malla>": {"f": "inst/<malla>.bin", "n": 48}},          // Float32: x, y, z (relativos a centro), giro en radianes, escala
 "colision": {"f": "colision.bin", "json": "colision.json"},             // suelo por donde se anda (varios pisos) y obstáculos
 "alturas": {"f": "alturas.bin", "origen": [x, y], "paso": 1.0, "n": [nx, ny]}   // Float32, cota del suelo exterior
}
```

- `lotes`: lo que solo está una vez, fundido por ranura y celda; una entrada por nivel de detalle, con la distancia en la que manda (`desde_m`, `hasta_m`).
- `mallas` + `instancias`: lo repetido. Los niveles van de cerca a lejos y el último lleva `hasta_m: null`.
- Cada malla GLB lleva una primitiva por ranura y el nombre de la ranura en `material.name`. Atributos: POSITION, NORMAL, TEXCOORD_0, COLOR_0 (si lo trae)
  y TEXCOORD_1 solo si lo pide algún material. Cuantizados y con `EXT_meshopt_compression`.

## `web/datos/luz/luz.json` (lo escribe `luz`)

```
{
 "sol": {"dir": [x, y, z], "color": [r, g, b]},           // hacia el sol, ejes del juego; iluminancia lineal del sol de cara
 "exposicion": 1.0,                                       // multiplica el color final antes de la curva AgX
 "niebla": {"color": [r, g, b], "densidad": 0.0, "altura": 0.0},
 "cielo": {"f": "luz/cielo.hdr"},                         // equirrectangular 2048 x 1024, centro de la imagen = norte, este a la derecha, sin el disco del sol
 "rejillas": [{"nombre": "cerca", "origen": [x, y, z], "paso": [dx, dy, dz], "n": [nx, ny, nz], "f": "luz/cerca.bin"}, ...]
}
```

- Cada sonda guarda, por canal de color, la irradiancia lineal en la normal: `E(n) = a + b·n`, sin el sol directo (cielo y todos los rebotes, incluidos los
  del sol). Fichero: tres volúmenes seguidos (rojo, verde, azul) de RGBA en media precisión `(a, bx, by, bz)`, ejes del juego; x es lo que más corre,
  luego y, luego z. `origen` y `paso` en coordenadas relativas a `centro`. Color saliente difuso = `albedo * (E + sol.color * max(n·l, 0) * sombra) / PI`.
- La primera rejilla que contiene el punto manda; entre una y otra se funde en los últimos dos pasos.

## Trozos de GLSL comunes (`src/motor/luz.glsl.js`, los escribe `motor` lo primero; `materiales` los usa)

```glsl
vec3  irradiancia(vec3 p, vec3 n);              // sondas; p relativa a centro, en ejes de three.js (Y arriba)
float sombraSol(vec3 p, vec3 n);                // 0 en sombra, 1 al sol; mezcla el mapa cercano y el de zona
vec3  reflejo(vec3 p, vec3 r, float rugosidad); // cielo prefiltrado, apagado por lo que tapan las sondas
vec3  luzSol();   vec3 dirSol();                // color e iluminancia, dirección hacia el sol (three.js)
vec3  niebla(vec3 c, vec3 p);                   // perspectiva aérea
```

`src/materiales/index.js` exporta `crearMaterial(ranura, ficha, {textura(ruta) -> THREE.Texture, instanciada, comunes}) -> {material, sombra, actualizar(t)}`, donde
`comunes` son los uniformes compartidos que mantiene el motor y `sombra` es el material de profundidad (hojas y recortados con su alfa).

## Motor (`src/motor/motor.js`)

```js
const m = new Motor({lienzo, base: 'datos/', calidad: 'normal'});
await m.cargar(p => ...);          // p de 0 a 1 y un texto
m.camara; m.escena; m.mundo;       // THREE.PerspectiveCamera, THREE.Scene, mundo.json
m.alCada(dt => ...);               // antes de pintar
m.empezar(); m.pausar(); m.pintar();   // pintar() saca un fotograma suelto aunque esté en pausa (capturas y medidas)
m.medidas();                       // {fps, ms_cpu, ms_gpu, llamadas, triangulos, mb_texturas, mb_mallas, escala}
m.calidad('ahorro' | 'normal' | 'fluido');
```

`window.juego = {motor, mandos, ver(nombre), ir(x, y, z_ojos, mx, my, mz, fov)}` queda a mano para las pruebas. `index.html?vista=<nombre>&quieto=1` abre una vista de
`zona.json` y pinta un solo fotograma; al acabar pone `document.title = 'LISTO'`.

## Máquina

- Procesos pesados con prioridad baja (`nice -n 15` en Git Bash, o `PriorityClass BelowNormal`): el usuario está trabajando en el ordenador. Puede usarse
  el 90 % de la CPU, pero hay otros agentes a la vez: Blender con `-t 6` como mucho y un proceso pesado por agente. Cerrar lo que se arranque.
- **Navegador**: solo `python D:\dev-tools\consumo\navegador_ia.py` (`captura`, `ejecutar`, `python guion.py`): Chromium sin ventana y **por CPU** (SwiftShader), con un
  tope de 15 % de CPU, 1536 MB y cinco minutos. Sirve para ver que pinta bien y cazar errores de JavaScript, no para medir la gráfica. Capturas de
  960 x 540 y de un solo fotograma. Nada de lanzar otro navegador por otra vía. **La medida con la gráfica la hace la sesión principal.**
- Servidor: `node D:\dev\motor-web\servidor.mjs <carpeta web> <puerto>`; siempre `127.0.0.1`, nunca `localhost`. Cada agente usa su puerto y lo cierra al acabar.
- Ficheros con la herramienta Write; nada de heredoc de bash ni `python -c` con comillas dobles (hay un cerrojo que los bloquea). Sin git.
- Lo que se descargue, solo paquetes de npm conocidos (three, @gltf-transform/*, meshoptimizer, codificadores KTX2 o Basis). Ningún ejecutable suelto.

## Cambios

- materiales, `suelo`: campo opcional `desgaste` (textura de datos, ruta como las demás) con `desgaste_marco` = [ox, oy, ux, uy, s0, s1, t0, t1] (origen y eje unitario en coordenadas del juego, y la caja en metros a lo largo y a lo ancho). R aceite, grasa y humedad (oscurece y abrillanta), G rodera pulida, B polvo de cuneta. Se muestrea por posición del mundo, no se repite. Sin el campo el sombreador es el mismo de antes (Central Park y Brooklyn no cambian). `fabrica` la copia a su tamaño.

- mandos: colisión: manda el formato de `fabrica` (rejilla de pisos Int16 descrita en el propio `colision.json`); los mandos leen ese y no usan `alturas.bin`.
- mandos: los mandos se montan con `import {crearMandos} from '.../src/mandos/index.js'` después de `await motor.cargar()`; ver la cabecera de ese fichero.
- materiales: `sombra` es `null` en agua, vidrio y briznas (no proyectan). `index.js` también exporta `crearHierba({geometrias, material, centro}) -> {grupo, actualizar(camara)}` y usa `comunes.centro`; sus texturas propias van en `src/materiales/tex/` (se rehacen con `preparar.py`) y en `mundo.texturas` tienen que estar las capas `a`, `a_n`, `a_r` y `b` de cada ficha de suelo.
- fabrica: (1) las mallas van cuantizadas con la escala en el nodo del GLB: hay que aplicar `matrixWorld`, también antes de la matriz de cada instancia. (2) `lotes[].caja` en ejes del juego relativa a `centro`, igual para todos los niveles de un grupo; `desde_m`/`hasta_m` se miden del ojo a la caja. (3) `mallas[].caja`/`radio` en ejes del juego locales; `distancia_max` (opcional) es hasta dónde se pinta. (4) las cuatro `mata_*` van en `mallas` sin `instancias`. (5) `alturas.origen` en coordenadas absolutas del juego (nodo [i, j] en origen + [i, j] * paso) y cotas z absolutas. (6) texturas: `alfa`, y `corte` en los recortes; BC5 trae solo X e Y de la normal. (7) `zona.json`: `vistas` [{nombre, titulo, pos [x, y, z del ojo], mira [x, y, z], fov vertical, fov_h}], `inicio`, `recorridos`, `solidos` y `fabrica` (ajustes de la conversión).
- motor: `servidor.mjs` sirve además `/src/` y `/vendor/`; `comunes` añade `centro`, `uSombraRes` y `reflejoAgua(p, n, rugosidad)`; el fundido entre niveles lo inyecta el motor en cualquier material; sin `luz.json` en `datos_min/` se usa la de `datos/`; sin gráfica (navegador de pruebas) el motor se aligera solo (`?ligero=0|1`); solo refleja el agua plana de más de 30 x 30 m.
- luz: las rejillas son `cerca` (2 x 2 x 1,5 m) y `zona` (8 x 8 x 4 m); el centro se toma de `mundo.json`/`zona.json` (si cambia, `python fabrica/luz/hornear.py --componer`). El horneado abre en el terreno los mismos `fabrica.recortes` de `web/zona.json` (si cambian, `hornear.py --todo`). Se repite con `cielo.py` y `hornear.py` de `fabrica/luz/` (zona en su `zona.json`) y se comprueba con `verificar.py`.

## Medido con la gráfica de verdad (24/12, 14:20, sesión principal, Chrome del usuario)

<!-- la interfaz de los móviles está al final, en «Cambios» -->


Ventana de 2048 x 927 puntos con DPR 1,25 y el resto de la máquina al 90 % de CPU con otros trabajos (la memoria es compartida: algo de esto se irá solo). La escala interna estaba ya en su mínimo, 0,6.

| vista | fps | GPU ms | CPU ms | llamadas | triángulos |
|---|---|---|---|---|---|
| fuente_terraza | 35,9 | 21,5 | 28,8 | 475 | 1,30 M |
| fuente_cerca | 31,9 | 19,6 | | 472 | 1,28 M |
| arcada | 34,4 | 18,4 | | 593 | 1,79 M |
| orilla_bow | 30,6 | 23,8 | | 470 | 1,32 M |
| mall | 31,4 | 19,8 | | 442 | 1,17 M |

Texturas 380 MB, mallas 102 MB. **La GPU va al doble del tope de 12 ms con solo un millón de píxeles: el gasto está en el píxel** (lecturas de textura y cuentas por fragmento), no en los triángulos. Por dónde empezar:

- `sombraSol`: 12 + 5 lecturas en todos los píxeles. Leer 4 primero y seguir solo si no coinciden (casi todo está entero al sol o entero en sombra).
- `irradiancia` se llama dos veces por píxel (difusa y dentro de `reflejo`), cada una hasta 9 lecturas de textura 3D, y se suma el cubo. En lo rugoso (más de 0,6) el reflejo sale igual de bien de la irradiancia ya leída, sin cubo ni segunda lectura.
- Las normales y la rugosidad de lo que está a más de 60 u 80 m no se ven: se pueden saltar con una rama por distancia.
- Hojas: mucho sobrepintado con MSAA 4x. Mirar si compensa pintar primero su profundidad.

**Defectos a la vista:** la arcada sale casi negra y la orilla del lago en sombra también (en las fotos de la época las sombras tienen detalle: falta luz de rebote o exposición); algunos árboles de nivel medio enseñan hojas enormes.

- 24/12, 14:50, sesión principal: nuevo tipo de material `cristalera` (`src/materiales/cristalera.js`): ventanas de edificio con cortinas y cuarto falso, para San Francisco. `index.js` solo lleva tres líneas más.
- **24/12, 14:54, sesión principal: la luz horneada a las 14:48 está mezclada.** `hornear.py --todo` se lanzó con otro Blender del horneado anterior todavía vivo (parar la orden mata a `hornear.py`, no a su Blender), y ese siguió escribiendo bloques
  (`cerca_01`, `cerca_02`, `zona_00` a `zona_03` y `zona_validas`) con el terreno sin los cortes nuevos; el nuevo se los saltó por existir. Antes de dar la luz por buena: comprobar que no queda ningún `blender.exe` con `blender_luz.py`, y repetir
  `hornear.py --todo` entero.
- **24/12, 15:05, sesión principal: el motor pinta distinto; volver a leer `src/motor/*.js` y `src/materiales/*.js` antes de tocarlos.** Medido con la gráfica alternando configuraciones (mínimo de diez): The Mall a resolución entera, de 34 a 20 ms; al 0,75, 15 ms;
  al 0,6, 12 ms, con la máquina cargada. Lo que ha cambiado:
  - **Fuera el MSAA 4x** (era la mitad del gasto): una muestra por píxel que tiembla en cada fotograma y se suma a las anteriores (`TEMPORAL` en `post.js`), que además sube de la resolución de la escena a la de salida. `alphaToCoverage` ya no
    existe: hojas y rejas se recortan con `trama()`. `pintar()` suma 16 fotogramas; en el navegador sin gráfica, uno solo y sin trama. Lo que se mueva por su cuenta (coches, tranvías) dejará algo de estela hasta que lleve su propio movimiento.
  - **Sondas en dos texturas de 32 bits** (media en RGB9E5 y dirección en RGBA8) en vez de tres lecturas de 64; el fichero horneado no cambia. `luz.json` admite `marco` (rejillas en ejes de calle con cuesta), para San Francisco.
  - `sombraSol` tantea con cuatro lecturas y solo sigue en la penumbra. Lo rugoso (más de 0,62) refleja la irradiancia ya leída, sin cubo. Hojas y briznas leen la luz indirecta en el vértice.
  - Los niveles de detalle que empiezan a 55 m o más usan la variante `lejos` del material: sin normal ni rugosidad.
  - Calidad normal: 0,8 de la resolución de salida y 12 ms de tope.
- **Queda por ganar, en geometría:** más de un millón de triángulos para medio millón de píxeles (cada triángulo pequeño sombrea como mínimo cuatro píxeles). Los que más pesan en The Mall: `ed_lejos` 214.000, `ed_piezas` 123.000, `suelo_roca` 70.000. Y
  las **hojas enormes** salen del nivel 1 de los árboles (desde 22 m): una hoja suelta agrandada hasta 40 cm. Se arregla con tarjetas de ramita (muchas hojas por tarjeta) o quitando hojas del nivel 0 y agrandando las que quedan un 25 % como mucho.
- 24/12, 15:06, montaje: horneado limpio `hornear.py --todo` en marcha (sin otros Blender de luz vivos): no lanzar otro a la vez. Hechos ya y conservados en el código actual: recortes exactos del terreno bajo la plaza (zona.json), `fabrica.celdas`, adaptación del ojo en la arcada (`adaptar` en motor.js), reflejo repartido en tres fotogramas y `?ligero=0|1|2`.
- **24/12, 15:12. El usuario ha visto el previo en el navegador: «me gusta que funcione en navegador... haz todos así pero sube la calidad, debe ser más realista».** Los tres juegos (San Francisco, Central Park y el parque de Brooklyn) van con este motor. El
  realismo pesa ahora tanto como el gasto: texturas nítidas a un metro, sombras con detalle, vidrios que reflejan lo que tienen enfrente, hojas a su tamaño, suciedad y desgaste. Se compara siempre con una foto real del mismo sitio.
- mandos: **plano de lugares** (`src/mandos/mapa.js`). Si existe `web/mandos/lugares.json`, la tecla M abre un plano a pantalla completa (sin pintar el mundo) con iconos por tipo, lista con buscador y filtros, ficha con placa y fotos y botón «Ir allí»; si no existe, el plano de siempre (el navegador apunta un 404 de ese fichero). Formato: `{"titulo", "subtitulo", "plano": {"f", y "x0","y0","x1","y1" o "marco": {origen, cos, sen, ancho_m, alto_m}}, "rotulos": [{"n", "p", "clase": "zona|agua|calle", "min", "max" (px por metro)}], "lugares": [...]}`; `plano` y `rotulos` son opcionales (valen los de `mandos.json`); `plano.f` y las fotos de `lugares.json` son rutas relativas a `web/mandos/`. Cada lugar: `id, nombre, original, tipo (estatua|monumento|fuente|puente|edificio|paisaje|lago|jardin|juego|placa), pos [x, y], llegada {pos, mira [x, y, cota]}, ano, autor, resumen, placa {texto, traduccion, foto} o null, fotos [{f, pie, ano, autor, licencia, url}], fuentes []`. Trasladar es `mandos.irA({pos, mira})` (asíncrona): si el motor tiene `prepararZona(pos)` la espera con cartel; si además tiene `hayZona([x, y]) -> bool`, el botón se apaga donde diga que no (sin zonas, donde no hay suelo en la colisión). Si la colisión cambia por zonas, `prepararZona` tiene que dejar al día la que usan los mandos (`mandos.colision`). Central Park: `python -X utf8 tools/lugares_web.py` junta `datos/lugares/*.json`, copia las fotos con miniaturas y dibuja el plano.
- **móviles: interfaz para lo que anda por su cuenta** (`src/motor/moviles.js`, en `motor.moviles`; lo usará `caminantes.js`). Todo en el mundo de three (Y arriba, relativo a `centro`).
  - `motor.moviles.pintor(p)` registra quien pinta: `{vista: Object3D|null, sombra: Object3D|null, velocidad: Object3D|null, actualizar(dt, camara, frustum, caja), obstaculos(): [[x, y, z, radio]]}`. `vista` lleva los materiales de siempre (`LUZ_GLSL` + `comunes`: sombra de los edificios y sondas salen solas por posición); `sombra`, las mismas mallas con material de solo profundidad (se pinta en el mapa propio de lo móvil, cuyo trozo de mundo es `caja`, un `THREE.Box3`); `velocidad`, las mismas mallas con el material de abajo, o el suavizado temporal deja estela. Los tres objetos llevan `frustumCulled = false` en sus mallas. Los coches y tranvías frenan ante `obstaculos()`.
  - `motor.moviles.materialVelocidad({uniforms, cuerpo, side})`: `cuerpo` es GLSL 3 de vértice que declara sus atributos y uniformes y define `void posiciones(out vec4 ahora, out vec4 antes)` (posición del vértice en el mundo en este fotograma y en el anterior). El motor pone las matrices de las dos cámaras. Para texturas de paso horneado: leer el fotograma de ahora y el de antes.
  - datos: si el proyecto tiene `datos/trafico.json` (y/o `trafico_coches.json`: `{marco: {origen, u}, cruces: [{s, x, y, z}], tranvias: [...], coches: [{malla, vel_max, s_inicio, p}], quitar: [prefijos de "pieza/malla" que dejan de ponerse quietos]}`), `fabrica.mjs` escribe `mundo.moviles = {marco, cruces, tranvias, coches, pasajeros}` y mete sus mallas en `mundo.mallas` sin `instancias`. Los pasajeros salen de `salida/gente/pasajeros.json` = `{malla_del_tranvía: [[malla, x, y, z, giro_grados, escala]]}` en ejes locales del coche (x delante, y izquierda, z arriba desde el suelo); sus mallas, en una pieza con `instancias.json` (`mallas`) y `materiales.json`. Sin esos ficheros no cambia nada.
  - `motor.medidas()` añade `ms_moviles` (hilo principal), `llamadas_moviles` (vista + sombra + movimiento), `triangulos_moviles` y `vehiculos`.
  - **cambios mínimos en lo de la sesión principal** (`luz.glsl.js`): `comunes` añade `uSombraMov`, `uMatMov`, `uMovM`, `uHayMov`, y `sombraSol` toma el mínimo con `sombraMovil()`. Es un muestreador más en cada material (el del suelo queda en 15 de 16). `escena.js`: `prepararMundo` devuelve además `primitivas`. `post.js`: `velocidad(textura)` y el alfa de la historia marca lo móvil.
  - sonido: `src/motor/sonido_calle.js`, `new SonidoCalle(motor, sitios, callado)`; lo engancha el `index.html` del juego.
  - `motor.moviles.cruces = [{s, x, y, z}]` y `motor.moviles.semaforo(i)` -> `'calle'` (pasa California), `'transversal'` o `'ambar'`/`'rojo'`; `motor.moviles.libre(x, z, radio)` -> ningún vehículo ahí.
