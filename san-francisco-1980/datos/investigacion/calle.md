# La calle: California Street de Taylor a Kearny en 1980

Inventario: `datos/inventario/calle.json` (406 objetos). Posiciones en (s, t) convertidas con `geo.de_calle`. Los edificios no son de este tramo.

## Cómo leer las pruebas

- **[1981]** visto en fuente de 1981 (HAER). **[74]** foto de 1974. **[82]** foto de junio de 1982. **[hoy]** dato o foto actual. **[sup]** supuesto.

## Fuentes principales (las que hay que abrir antes de modelar)

| Fichero o enlace | Qué enseña |
|---|---|
| `referencia/calle/HAER_CA-12-4_California_hacia_el_este_1981_mini.jpg` (original de 4005x5000: `https://tile.loc.gov/storage-services/master/pnp/habshaer/ca/ca1200/ca1237/photos/016237pu.tif`) | **La foto clave**, septiembre de 1981, desde la acera norte junto al Fairmont mirando al este: calzada, pintura, vías, farolas, plátanos jóvenes, toldo de Canlis, rótulo Fairmont/Tonga, torre de señales, placa POWELL, NO LEFT TURN, coches y gente |
| `referencia/calle/HAER_CA-12_plano_hoja_2_1981.jpg` | Recorrido de vías y cables, puntos de «let go», cambios de vía |
| `..._hoja_3_1981.jpg` | Barras de depresión, curvas |
| `..._hoja_4_1981.jpg` | Sección de la vía (yugo California 1877, adoquín entre raíl y ranura) y perfiles de raíl |
| `..._hoja_5_1981.jpg`, `..._hoja_6_1981.jpg`, `..._hoja_8_1981.jpg` | Barra de depresión, curvas, mordaza y palanca |
| `referencia/stockton_grant/1982-07_Californie_USA_-_Rie_Dannenburg_Streets_of_San_Francisco.jpg` | Color: Grant con California, placa GRANT, semáforo, farola de dragón, acera, bordillo rojo, imbornal, expendedores, parquímetro |
| `referencia/calle/California_and_Polk_1974.jpg` | Color (fuera del tramo): farola cobra, placa con número de manzana, doble línea amarilla, parquímetro |
| https://www.sfmta.com/node/17101 (con derechos, solo mirar) | 26-07-1974: los coches de California de frente, torre de señales, Old St. Mary's, farolas, University Club |
| `referencia/calle/HAER_CA-12-3_Hyde_tranvia_farola_1981.jpg` | Calle Hyde (no California): farola cobra y vía de 1981 |

## 1. Vía del cable car (antes de la reconstrucción de 1982-84)

- Dos vías. Ancho **1,067 m** (3 ft 6 in) [1981 y OSM]. En el plano, 1,067 m entre raíles y ranura a 0,533 m de cada uno.
- **Separación entre ejes de vía: 3,1 m** (ejes en t = ±1,55). [hoy, medido en las vías de Powell de OSM; las de California en OSM salen desplazadas 1 m hacia el norte]. Sin prueba de 1980.
- Sección desde fuera hacia la ranura (hoja 4, tipo California 1877, el que dice que sigue al oeste de Kearny): asfalto sobre hormigón, raíl de garganta, **tres hiladas de adoquín de granito**, raíl de ranura, ranura. El museo del cable car confirma que antes de 1982 había piedra a nivel entre raíles y ranura y después solo hormigón.
  - Ojo: en la foto de 1981 el pavimento entre raíles se ve liso y oscuro; el adoquín puede estar cubierto de asfalto o ser poco visible. Modelar adoquín muy enrasado, gris #6f6b65, con juntas rellenas.
- Ranura: unos 2 cm (no medida en ninguna fuente). Labios de acero brillante; interior negro.
- Raíl: cabeza pulida #9a9da0, costados oxidados #5a463a.
- Yugos cada 1,2-1,5 m (bajo tierra, no se ven). Poleas portadoras cada 4,57 m con su tapa [museo].
- **Barras de depresión** [1981, hoja 3]: en el tramo hay pares (una por vía) pasado Powell (s≈370), antes de Stockton (s≈408), antes de Grant (s≈557) y antes de Kearny (s≈691). El esquema está a escala aproximada: ±20 m. Tapa larga de chapa.
- **Desvíos**: ninguno entre Taylor y Kearny [1981, hoja 2]. Los cambios de vía de California están en los extremos de la línea y al oeste de Hyde.
- **Cruce de Powell**: las vías de Powell cruzan California (s 291,4 y 294,5). Cruz de raíles y ranuras, placas de acero y marcas «let go». El dibujo marca además un «let go» en la vía norte al este de Mason: el cable de California llega de la sala de máquinas por debajo de Mason.
- Sonido y detalle que se nota: la ranura zumba con el cable en marcha (15 km/h).

## 2. Los tranvías de la línea de California

- **Flota**: 12 coches, números 49 a 60 [museo]. De dos cabinas (se conducen por los dos extremos, sin plataforma giratoria). Máximo habitual en servicio, 7 (dato actual).
- **Medidas** [museo]: largo 9,22 m (30 ft 3 in), ancho 2,44 m, alto 3,10 m, peso 7,6 t, 34 sentados, 68 en total.
- **Forma**: dos secciones abiertas iguales en los extremos, con bancos longitudinales hacia fuera, barras verticales blancas y estribos de madera a ambos lados; cabina central cerrada con ventanas altas de madera (5 o 6 por lado) y puertas; techo con linternón elevado de extremos curvos y campana; frente de cada extremo con **tres ventanas** (marcos crema), testero granate con las cintas, faro redondo en el centro y número encima del faro; quitapiedras/faldón claro bajo el bastidor [74, 1981].
- **Color** (1957-1982): granate #5e1f24, marcos y cintas crema #e6dabb, techo gris oscuro #55565a, detalles canela #a77b4a, herrajes negros. **Sin el azul claro** de la franja baja, que se añadió en 1982-84 [streetcar.org, museo].
  - El color exacto no sale de ninguna foto en color de 1980 mirada: hexadecimales estimados.
- **Rótulos** [74, leídos]: en cada testero, dos cintas cruzadas en aspa: «Van Ness Ave., California» arriba y «& Market Streets» abajo; el número (49, 56) entre ambas. En el letrero alto lateral, «Municipal Railway of San Francisco» [streetcar.org, desde 1952].
- **Publicidad**: en 1974 hay un panel rectangular claro en el costado de la cabina central; texto ilegible. No se ha probado qué anunciaban en 1980: ponerlo sin marcas reales o dudoso. El coche con anuncio redondo de la foto HAER de Hyde es de la línea Powell, no de California.
- **Tripulación**: maquinista de la mordaza (gripman) en el extremo delantero, con palanca larga en el centro, y cobrador en el trasero. Uniforme marrón de la época «Sunset» de Muni (1975 en adelante) [SFMTA]; que los de cable lo llevaran en 1980 es supuesto. Viajeros colgados de los estribos agarrados a las barras [1981].
- Nota: en 1974 el 56 salió adornado con flores; no copiar el adorno.

## 3. Farolas

No se ha encontrado inventario municipal de farolas de 1980. Todo sale de fotos.

| Manzana | Modelo visto | Prueba |
|---|---|---|
| Mason-Powell, acera norte (Fairmont) | Poste oscuro, **brazo recto ascendente y luminaria plana rectangular** | [1981] seguro |
| Mason-Powell, acera sur | Poste oscuro, brazo curvo y cabeza «cobra» con lente colgante | [1981] se ve una |
| Cruce de Powell y bajada a Stockton | Brazo y luminaria plana | [1981] |
| Nob Hill en general, 1974 | Davit con cabeza cobra o plana | [74] |
| Grant-Kearny | Cobra con brazo curvo | [74, foto de Old St. Mary's] |
| Grant Avenue | **Faroles de dragón** de 1925 (verde turquesa, base crema y granate, pagoda roja) | [82] seguro en la esquina noroeste |
| Powell | Mismos postes davit en el cruce | [1981] |
| Mason y Taylor | **Sin prueba** | no puestas |

- Altura estimada 8,5-9 m; color verde-gris muy oscuro (en 1974 Polk y Hyde se ven también postes claros).
- Separación: **no medida**. En el inventario hay 35 objetos de farola; solo 6 están vistos (seguro = true). Los demás van repartidos cada 45-55 m y marcados `dudoso`.
- Además, cables aéreos de servicio cruzan la calle abajo (cerca de Front, fuera del tramo) [74]; en este tramo no se ven.

## 4. Semáforos, señales, placas y mobiliario

- **Semáforos**: poste oscuro, tres lentes con viseras, cabeza y poste casi negros, caja peatonal debajo (texto WALK / DON'T WALK; «DON'T WALK» legible en 1974 junto a Front). Probados en Powell [1981] y Grant [82]. En los demás cruces, 4 por cruce como supuesto. OSM marca semáforo en todos.
- En 1974 había una señal STOP visible hacia Powell; en 1981 hay semáforos. No poner STOP en Powell.
- **Placas** [74, 82, 1981]: chapa **blanca** con mayúsculas **negras** espaciadas (POWELL, GRANT, POLK), unos 60x15 cm, con una plaquita superior del número de manzana y flecha (1500 en Polk). En Chinatown, placa añadida debajo con caracteres chinos (都板街 en Grant).
- **Torre de señales** (esquina sureste de Powell): octogonal, verde casi negro #1f3a2c, tejado piramidal, ventanas en redondo, baranda, letrero «CABLE CAR SIGNAL ONLY», número 52 [1981].
- **Señales**: «NO LEFT TURN» con símbolo en Powell [1981]; rombo de peatones pasado Powell; placa de aparcamiento con «P.M.» junto al Fairmont; cartel de garaje «PARK HERE» tras la torre.
- **Parquímetros**: mecánicos, una cabeza redondeada gris plata sobre poste de tubo [74, 82]. 75 posiciones municipales de hoy, de Taylor a Kearny: ninguno entre Taylor y Mason ni frente al Fairmont (coincide con la foto de 1981); grupos en s 160-245, 450-565 y 595-700.
- **Buzones**: USPS azul oscuro; tres posiciones de hoy.
- **Cabinas de teléfono**: ninguna vista. No se ponen.
- **Expendedores de periódicos**: cajas sobre patas blancas o claras; en la esquina noroeste de Powell con una cubierta redondeada [74], y en la noroeste de Grant [82]. Camión de reparto del «Examiner» en 1974.
- **Papeleras**: ninguna identificada en fotos de época. No se ponen.
- **Bocas de incendio**: en la esquina noroeste de Powell hay una **blanca/clara** [74]. SF tiene dos redes: la normal (hidrante blanco bajo) y la de alta presión (hidrante más grande, con tapas de color según depósito, marcadas HPFS). **No se ha podido probar qué color de tapa corresponde a Nob Hill** (foundsf devolvió 403). Cisternas: bajo los cruces de Mason y de Grant [OSM]; su anillo de ladrillo en 1980 sin probar.
- **Sirenas**: hoy hay una en Grant-Quincy (s≈612, acera sur). Que existiera en 1980 no está probado; las sirenas de defensa civil son de los años cuarenta y cincuenta y sonaban los martes a mediodía.
- **Armarios eléctricos**: ninguno visto.
- **Paradas de Muni**: no se ha visto el rótulo de parada de cable car de 1980. No inventar el modelo actual (señal marrón): es posterior o no está probado.
- **Autobuses**: no se ha probado ninguna línea de autobús circulando por California en este tramo en 1980. El 1-California pasó a trolebús por Sacramento en enero de 1982 [fuente secundaria]. Cruzan por Stockton (30, 45) [sup].

## 5. Aceras y calzada

- **Calzada**: ancha, bordillos en t = -9,3 y +9,3 (de Taylor a Powell) y t = -9,2 / +8,2 a +8,5 (de Powell abajo) [hoy, `bordillos.geojson`].
- Asfalto gris oscuro #4b4a48 sobre losas: se marcan **juntas transversales** regulares y parches, con bandas más oscuras de aceite en el centro de cada carril [1981].
- **Pintura** [1981, 74]: por sentido, una línea discontinua blanca (2 m / 4 m) y una línea continua blanca junto a la vía; entre las dos vías, líneas anchas claras (amarillas dobles en la foto en color de 1974). Pasos de peatones: **dos líneas blancas**, sin cebra. Flecha blanca en Powell.
- **Aceras**: hormigón gris #9c9a94 en paños cuadrados (unos 1,2 m), unos 3 m de ancho. En la acera norte del Fairmont: alcorques con plátanos entutorados, poste bajo oscuro y muro de jardín inclinado con albardilla clara (lo detalla el tramo del edificio).
- **Bordillos**: hormigón o granito gris (**material sin probar**), 15 cm. Pintado de **rojo** en las esquinas de Grant [82]; las tapas de los parquímetros son amarillas (carga) o grises [hoy].
- **Imbornales**: rejilla de fundición junto al bordillo en las esquinas [82].
- **Tapas de registro**: redondas de hierro (una visible en el cruce de Polk, 1974). No se han localizado una a una en el tramo: repartir pocas y no contarlas como reales.
- **Pendiente** (altitud del eje, m): s 0 = 88,3; 130 = 87,4; 220 = 80,1; 315 = 71; 400 = 57,2; 470 = 48,8; 560 = 32,5; 620 = 25,8; 700 = 15,7. Entre Mason y Grant baja mucho; las aceras cortan en rellano en cada cruce.

## 6. Árboles de la calle

El censo (`arboles_calle.geojson`) **no trae ninguna fecha de plantación** para estos árboles; solo especie y diámetro de hoy (que puede estar atrasado). El veredicto, uno a uno, está en cada objeto `CA-ARB-*` con su motivo. 94 del censo más 2 vistos en 1974:

- **Sí (20)**: la hilera de plátanos jóvenes ante el Fairmont, s 172-285 norte (134624, 134623, 134622, 134621, 134620, 104097, 110803, 134619, 134618, 134617, 110799, 110798, 110796) [1981]; esquina noreste de Powell (135312, 135311) [74, 1981]; ante Old St. Mary's y 650-660 California (143439, 143438, 143426, 143425, 143424) [74, el grupo, no el ejemplar].
- **No (28)**: alcorques vacíos (54805, 121003); troncos finos (999 California 96006-96011, magnolias 143461-143469, 135310, 135306, etc.) y los ficus de 600 California (143420-143423).
- **Dudosos (48)**: el resto, entre ellos los plátanos gruesos de 1000 California (35-50 pulgadas, casi seguro ya estaban, más pequeños), los de 1055 (25 pulgadas) y los ficus de 843-901 (hay masa de árbol en 1981 ante el Stanford Court, sin casar ejemplares).
- **Había y puede que ya no estén**: los dos anotados de 1974 (esquina noroeste de Powell y ante la casa parroquial). No se ha podido demostrar ninguna pérdida concreta.
- Aspecto en 1980 de los plátanos del Fairmont: 5-6 m, tronco de 8-12 cm con tutor, copa pequeña.

## 7. Vehículos y gente

- **Coches** [1981, 74]: turismos estadounidenses grandes de los setenta (sedanes, familiares con baca), Chevrolet Camaro/Pontiac Firebird, furgoneta Dodge, camioneta, algún Volkswagen Escarabajo; importados pequeños (Datsun, matrícula en la foto de Hyde). Aparcados en cordón llenando el bordillo norte.
- **Matrículas** de California: azules con letras amarillas, o negras con amarillo las antiguas [74].
- **Taxis**: Yellow Cab amarillo con cartel «YELLOW» en el techo [74]; en 1981 se ve uno con luminoso triangular. Otras compañías de la época (DeSoto, Veterans, Luxor, City): **colores de 1980 no encontrados**.
- **Policía**: blanco y negro [sup]. **Bomberos**: rojo [sup]. No puestos en el inventario.
- **Autobuses Muni**: librea «Sunset» (1975-1995): blanco con franjas naranja y amarilla y logotipo «gusano»; trolebuses Flyer E800 (1975-77) [SFMTA, streetcar.org].
- **Gente** [1981, 74, 82]: viajeros en los estribos, pantalones acampanados, chaquetas oscuras, camisas de cuadros, cazadoras deportivas con franjas, bolsas de compra; turistas esperando en las esquinas.

## Qué ha cambiado desde 1980

- Vía reconstruida entera en 1982-84 (hormigón en lugar de adoquín) [museo].
- Coches: rehechos en 1982-84 y franja azul claro añadida [streetcar.org].
- Farolas: no se puede comparar sin inventario; no copiar las de hoy.
- Árboles: muchos del censo son posteriores.
- Líneas de autobús: reorganizadas en 1980-82.

## DUDAS

1. Color del adoquín y cuánto se veía entre raíles en 1980.
2. Ancho de la ranura y posición transversal exacta de las vías.
3. Farolas: separación, número y modelo manzana a manzana; Mason y Taylor sin ninguna prueba; por qué conviven cabezas planas y cobra.
4. Publicidad y número de los coches en servicio en 1980; color exacto.
5. Rótulo de parada de cable car de 1980.
6. Colores de las tapas de los hidrantes de alta presión; ubicación de 1980 de hidrantes, buzones, cisternas y sirena.
7. Colores de los taxis que no son Yellow; policía y bomberos.
8. Cabinas, papeleras, armarios eléctricos, tapas de registro: no vistos.
9. Material del bordillo y despiece exacto de la acera.
10. Árboles: sin fecha de plantación; los dudosos se resolverían mirando la foto aérea de 1981 (solo puede la sesión principal).
11. No se han mirado fotos a pie de 1980 exacto: lo más cercano es septiembre de 1981.
12. Las posiciones finas de señales, rótulos y farolas se han estimado a ojo sobre la foto de 1981; la presencia está probada, los metros no.
