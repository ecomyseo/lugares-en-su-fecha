# Vehículos

Todo se rehace con `python -X utf8 gen.py` (antes, `blender -b -t 3 -P extraer.py` si cambian los coches). Comprobación: `verificar.py`; renders: `probar.py`, `calle.py`, `hoja.py`.

## Qué hay

- **Tranvía de California** (`tranvia.py`, coches 49, 57 y 60): dos plataformas abiertas, cabina central, bancos de listones, estribos, mordaza y freno en los dos extremos, campana, linternón, bogies, faro, salvavidas.
  Frontis, cartelas en cinta, colores, marcos, marquesina granate y bolas rojas, según la foto del coche 51 del 3-08-1979 (`referencia/usuario/54705032815_cd8632e91f_o.jpg`). El letrero alto lateral sale de la diapositiva de 1974 (RO-015).
  Sin la franja azul claro, que es posterior a 1982.
  - 49: anuncio de Jack Daniel's (RO-098, de 1964). 57: cartel de Macy's en el techo (RO-027, 1971-75). 60: Dewar's (RO-029, 1974). Los tres anuncios son `dudoso` para 1980.
- **Tranvía de Powell** (11 Powell-Mason y 506 Powell-Hyde): un extremo abierto, cabina cerrada y plataforma trasera; verde y ocre (postal de los setenta), tablillas y letreros de ruta. El 11 lleva el Dewar's (RO-038).
- **Coches**: 15 modelos de Central Park con matrículas azules con letra amarilla y negras con letra amarilla (inventadas). Taxi Yellow Cab (berlina amarilla con piloto y letrero) y furgón del Examiner (RO-035).
  El Corolla de Central Park se ha quitado: al reducirlo de 138.000 triángulos se rompían las ruedas.
- Aparcados con las ruedas delanteras giradas 20 grados (cuesta arriba, hacia fuera; cuesta abajo, contra el bordillo) y cada rueda apoyada en `tools/cota.py`. Semilla 1980. Se dejan libres cruces, callejones, vados,
  hidrantes, paradas, toldos y marquesinas.

## Versión 3

- Los niveles 1 y 2 de los tranvías se construyen aparte (`Malla.nivel`): sin biseles y con menos lados; en el último no hay cristales. Antes se quitaban triángulos sueltos y quedaban agujeros.
- Powell circula por la derecha: el que sube al norte, por la vía del este.
- Acera norte de Grant a Kearny: ocho vehículos fijos según las fotos de 1979 (z4-025, z4-033).
- Circulan además un furgón blanco, un cupé azul, un Escarabajo, un Datsun familiar y el taxi granate 79 (foto de 1983); reparto en `tools/trafico_coches.py`.
- Pintura con polvo en los bajos, distinto en cada coche.
- Las ruedas no giran: el motor mueve cada vehículo como una sola malla.

## Versión 4

- Los solares y la cubierta del 1045 ya no se asientan con `tools/cota.py` (es el terreno): `suelo_real.py` lee la cara de arriba de `plaza/losa`, `plaza/solar`, `masonic/garaje1045` y `suelo/*`. En la versión 3 los coches de PZ-135 flotaban hasta 11,7 m y 16 de los 19 de la cubierta quedaban en el aire. Si esas piezas cambian, repetir `gen.py`.
- 240 coches aparcados (antes 201): PZ-135 pasa de 9 a 31 y AP-S1 de 23 a 32.
- Frontis de California: añadidos los dobleces en diagonal de las cintas y las puntas enrolladas.

## Pendientes y memoria

Los aparcados van ya inclinados y fundidos en mallas de hasta ocho coches en coordenadas del mundo (`aparcados_*`, una instancia en el origen): funciona con el motor tal como está y con las tres capas de detalle.
La alternativa (campo `matrices` con instancias 4x4) ahorraría memoria de malla, pero el motor no admite hoy color por instancia, así que cada color seguiría siendo otra malla. Si la medida en la gráfica pide menos memoria, ese es el cambio.

## Para quien monta

- `instancias.json` trae, además, `moviles` (los que circulan, sin aparcar: dos tranvías de California, dos de Powell y cuatro coches) y `objetos` (id del inventario -> malla).
  **`fabrica.mjs` hoy no lee `moviles`**: hasta que el motor los mueva no se ven.
- `datos/trafico.json`: recorridos sobre raíl o carril, velocidad máxima (15 km/h los tranvías), paradas y campana en metros de recorrido.
- `tranvia_49_parado` está en s = 305 sobre la vía norte (CA-VEH-002); al circular los tranvías hay que quitarlo o hacerlo móvil, o el de sentido oeste lo atraviesa. Nadie evita choques entre Powell y California en el cruce.
- Si `suelo` cambia la cota, repetir `gen.py`.
