# California Street entre Powell y Stockton (s 293 a 440), tal como estaba en 1980

Inventario: `datos/inventario/powell_stockton.json`. Fotos: `referencia/powell_stockton/` (créditos en `indice.json`).

Cómo leer cada dato: **[época]** visto en una fuente de la época (1967 o c. 1981); **[moderna]** visto en una foto de 2016 o 2025 de un edificio anterior a 1980; **[supuesto]** deducido o estimado.
Los colores en hexadecimal están tomados a ojo de las fotos: son orientativos. Anchos, fondos y alturas salen de `lista_base.json` (LiDAR); el número de vanos, salvo que se diga lo contrario, está sin contar con fiabilidad.

## La foto que manda

`HAER_CA-12-4_vista_este_California_c1981.jpg` (dominio público). Vista desde cerca de Mason hacia el este. Se ven la garita, el solar y el garaje del 875, la medianera del 851, el 845 con escaleras de incendios,
el 655 Stockton, el rótulo «COGSWELL COLLEGE Est. 1887» (600 Stockton, tramo vecino) y, a la izquierda, la cornisa de ladrillo del University Club. Ampliarla antes de modelar.

## Pendiente

73 m de altitud en Powell, 68,6 en s=330, 62,9 en s=365, 57 en s=400 y 52 en s=440. Todo baja hacia el este, del orden del 14 %. Portales, zócalos y ventanas se escalonan.

## Cruce de Powell

### Garita de señales (esquina sureste)
- **En 1980 no era la de hoy en color.** La de hoy (verde, desde la restauración de 2019-2020; verde y blanco desde 1988) no sirve. De 1967 a 1988 fue **granate y tostado** (streetcar.org; Puta 1967) [época].
- Planta octogonal [época]. Paños bajos de tablas verticales granate `#5a1a22`, montantes y marcos crema-tostado `#c2ad77`, zócalo negro.
- Banda de ventanas apaisadas a media altura, con marco oscuro; encima, otro paño de tablas granate.
- Tejado piramidal facetado muy saliente, de cobre (puesto en 1967), ya pardo oscuro en 1980 `#5d4a42`, con remate de tres o cuatro bolas claras y ménsulas con pomos bajo el alero.
- En un paño, emblema enroscado claro. En la cara que mira a California arriba (c. 1981), letrero negro de tres líneas «CABLE CAR / SIGNAL / ONLY».
- Semáforo de dos focos adosado; tres palancas o pernos salientes en un canto.
- Parachoques y barandilla negra de carril de acero alrededor de la base por el lado de la calzada.
- Medidas [supuesto, comparando con la señal STOP de la foto de 1967]: 2,2 m de ancho, 3,3 m al alero, 4,8 m al remate.

### Señales y postes
- c. 1981 [época]: poste alto con brazo y luminaria rectangular, placa blanca «POWELL» con letras negras, semáforo de cabezas negras, disco de giro prohibido con placa de texto; al sur, «NO LEFT TURN» y otro semáforo.
- 1967 [época]: un poste junto a la garita con «NO LEFT TURN» (cuadrada, blanca), «STOP» (octógono rojo) y «CABLE CARS EXCEPTED». No se ve el STOP en la foto de c. 1981: no está probado que siguiera.
- streetcar.org dice que los semáforos completos se pusieron en 1982-1984, pero en 1967 y c. 1981 ya se ven cabezas de semáforo. Poner las que se ven en las fotos.
- Las placas verdes de calle, las banderolas de las farolas, las bandas rojas del pavimento y los bolardos amarillos de 2016-2025 son modernos: **no ponerlos**.

### Raíles y ranuras
Dos vías por calle; cada vía tiene dos carriles y **una ranura central**. Ancho de vía 1,067 m (3 pies y 6 pulgadas; dato general del sistema, no comprobado aquí con fuente). Separación entre ejes de las dos vías 3,1 m [supuesto].
En el cruce las ranuras de California y de Powell forman una cuadrícula con chapas y tapas. La del inventario es esquemática: medir sobre `Cable_car_58` y `Cable_car_52`, sabiendo que las vías se rehicieron en 1982-1984.

## Acera sur

### 770 Powell y 875 California: qué había en 1980
- **Esquina:** un solar de aparcamiento en superficie (770 Powell, unas 20 plazas) [documento de 2015 y foto c. 1981]. El edificio de viviendas que hubo se derribó a finales de los sesenta (streetcar.org).
- **875:** un **garaje de dos plantas**, con las 100 plazas que la moción 6241 obligaba a dedicar al hotel Stanford Court. Derribado hacia 2018; el edificio actual (Crescent, 2020, Robert A. M. Stern) **no se pone**.
- Aspecto c. 1981 [época]: volumen bajo y liso, casi blanco `#d8d6cf`, con la coronación inclinada siguiendo la calle, unos huecos pequeños y verticales en la cara oeste y un gran letrero de aparcamiento («HERE'S...»).
  En la cubierta hay un borde o pretil oscuro, como un seto recortado o una barandilla tupida: no se distingue.
- Huella: s 316,6 a 338,5; t -53,4 a -11,7. LiDAR: mediana 5,3 m (el máximo de 17 m será vegetación).
- No se ha visto su fachada a California de frente: entradas, rampas y rótulos, sin documentar.

### 851 California (1910; el catastro lo da como hotel)
16,1 m de mediana (21,8 máx.), 4 plantas, 22 m de frente, fondo hasta t -45. En 1980 se ve su **medianera oeste lisa y blanca** sobre el garaje, con una ventana pequeña [época, identificación por posición: supuesta].
La fachada a California no está documentada: hay que conseguir una foto antes de darla por buena. Provisional: estuco claro `#d9d5ca`, ventanas verticales, cornisa sencilla, todo marcado como supuesto.

### 845 California (1931)
- 26,9 m (32,6 máx.), 8 plantas, 24 m de frente, 21 de fondo. Apartamentos. Arquitecto no encontrado.
- [moderna, `Cable_car_52`] Art déco: estuco gris muy claro `#cbc9c3`, pilastras verticales finas y continuas, ventanas de guillotina en parejas, paños hundidos gris medio `#8f9092`, frisos ornamentales en abanico entre la planta baja alta y la siguiente,
  basamento de dos plantas separado por una imposta.
- [época, c. 1981] Bastidores de **escaleras de incendios** de hierro en dos columnas, cuerpo saliente con paneles decorados y coronación con crestería. La identificación del edificio de la foto como 845 es deducida por posición.

### 655 Stockton (1915)
- 12,6 m (16,2 máx.), 3 plantas sobre semisótano, 31,5 m de frente a California. Apartamentos.
- [moderna] Muro gris carbón `#3c3f42`, carpintería y cornisa en blanco o gris claro, ventanas en series de tres y cuatro, frisos ornamentales, cornisa volada con dentículos, escalera metálica en cubierta.
- [época] En c. 1981 se intuye con aleros o toldillos horizontales y tono claro. **El color de 1980 no está probado y probablemente no era el gris actual.**

### Detrás
750 Powell (2 plantas), 720-730 Powell (4 plantas, pared clara con escalera de incendios), 645 Stockton (10 plantas blancas con coronación ornamentada).

## Acera norte

### University Club, 800 Powell (1908-1909; Bliss & Faville; club privado)
- 19,1 m (21,7 máx.). 19,8 m a California y 37 m a Powell. Arquitectura renacentista italiana (resolución de protección de 2026).
- Ladrillo rojo oscuro `#7a3b34`, con esquinas e hiladas en ladrillo dorado `#b98f55`.
- Planta baja almohadillada; imposta de terracota; **dos plantas de ventanas de medio punto** con arquivoltas de ladrillo resaltado; pequeños rombos de cerámica entre los arcos; las de la planta alta, en parte ciegas o con estor rosado.
- Gran alero de madera y terracota sobre ménsulas y dentículos `#8a6a45`, muy volado. Cubierta plana con varias chimeneas de ladrillo en grupos de tres.
- Entrada monumental rehundida con marco de terracota en Powell, con un emblema de águila encima [moderna].
- Vanos [moderna, `Cable_car_58`]: en la cara de Powell unos 8 huecos por planta; en la de California se ven 3 junto a la esquina y hay más fuera de cuadro (estimado, 5).
- Banderas de colores en mástiles inclinados sobre la entrada de Powell: vistas en 2025, **no probadas en 1980**.
- Junto a California, seto bajo y bordillo de granito [moderna].

### Miles Street y 105 Miles (1929)
Miles Street sale al norte en s 320,7, entre el club y el 105. El 105 Miles tiene 10,5 m (16 máx.), 2 plantas, 17 m de frente. **No se ha visto ninguna foto suya identificable.** Construirlo como volumen sobrio y marcarlo.

### 842-860 California (1907)
- 11,2 m (13,7 máx.) en el cuerpo alto; el cuerpo oeste baja a 6,6 m de mediana. Viviendas.
- [moderna, `kartaview_2404959` y `4413122`] Reina Ana: miradores poligonales de dos plantas, cada uno con su tejadillo facetado de pizarra gris `#4a4a4e`; hastiales con perfil curvo arriba; balcones y escaleras de hierro negro;
  farol junto al portal y número «84x»; zócalo de sillares en punta de diamante en dos grises `#4e4f53` y `#7b7c80`. Muro rosa `#c9aaa6` y blanco `#e8e6e1`, carpintería negra.
- Los hastiales también se adivinan en otras vistas antiguas de la calle, pero **los colores de 1980 no están probados**.

### 840 California (1908)
14,8 m (16,8 máx.), 4 plantas, 19 m de frente. [moderna, `kartaview_2404973`] Estuco claro `#d5d3cc`, miradores, **gran cornisa volada con ménsulas**, ventanas verticales de guillotina, portal en arco oscuro. Vanos sin contar.

### Pratt Place (s 389,8)
Callejón al norte entre el 840 y el 814 (placa visible en `Cable_car_52`).

### 814 California (1913)
15,2 m (19 máx.), 3 plantas. Claro, con cornisa de ménsulas. La atribución de la segunda cornisa de `kartaview_2404973` a este número es deducida.

### 707 Stockton (1923; 6 plantas, 46 apartamentos)
21,7 m (24,9 máx.), 19 m a California y 24 de fondo. [moderna] Estuco gris claro `#b9b8b4`; cuatro plantas de ventanas rectangulares regulares; última planta en banda verdiazul oscura `#4b5960` con grandes **coronas circulares blancas** entre los huecos;
cornisa muy volada con ménsulas. Arquitecto no encontrado.

### Detrás
- 120 Joice (1979): ya existía; sin foto.
- 901-945 Sacramento: el catastro lo da terminado en 1982, así que en 1980-1981 estaba en obra, con grúa (dato del encargo, **sin foto que lo pruebe**).

## Joice, Miles y el túnel de Stockton

- Joice Street (s 365) sale a los dos lados de California; Miles (s 321) y Pratt (s 390), al norte. **No se ha encontrado foto de sus muros, barandillas ni escalones**: no se han puesto en el inventario.
- **En California no hay boca de túnel ni puente a la vista.** El túnel de Stockton va por debajo de la calle Stockton, con las bocas en Bush (sur) y Sacramento (norte) (Wikipedia, «Stockton Street Tunnel»).
  California cruza Stockton como un cruce normal, por encima del túnel. Una foto de KartaView tomada en s 438 a nivel inferior confirma que el túnel pasa bajo ese punto.
  No poner barandillas ni escaleras de puente en este cruce. En 1984 se añadieron al túnel barandillas y luces nuevas: tampoco son de 1980.

## Árboles
Solo están probados en la foto de c. 1981 el árbol tras la garita y uno en la acera sur hacia el 851-845. Los 17 alcorques del arbolado municipal están como «dudoso»: los grandes ficus y plátanos de 2016-2025 **no deben aparecer con ese porte**.

## Ambiente de la época
Coches aparcados en batería de fila a lo largo del bordillo, berlinas y rancheras de los setenta, un Pontiac Firebird cruzando Powell, taxi con luminoso, cable cars con pasajeros colgados [época, HAER].
En California los cable cars eran de dos cabeceras, granate y crema, con «Van Ness Ave., California & Market Streets».

## DUDAS
1. Fachada a California del 851: sin ninguna imagen.
2. 105 Miles Street: aspecto desconocido.
3. Fachada a California del garaje 875 (puertas, rampa, rótulos) y qué es el borde oscuro de su cubierta.
4. Color de 1980 de 842-860, 840, 814, 707, 845 y 655: copiado de fotos modernas.
5. Identificación en la foto de c. 1981 de qué medianera es la del 851 y qué fachada con escaleras es la del 845.
6. Si la foto HAER es de 1981 exactamente (Commons solo dice «posterior a 1968»; el encargo y los edificios visibles apuntan a c. 1981).
7. Arbolado de 1980: casi todo sin probar.
8. Grúa y estado de la obra de 901-945 Sacramento.
9. Muros, barandillas y escalones de Joice, Miles y Pratt.
10. Hidrantes, buzones, parquímetros, papeleras y tapas de registro de 1980: no vistos; no se han inventado.
11. Banderas del University Club en 1980.
12. Medidas de la garita y posición exacta de postes, señales y raíles (conviene ajustarlas sobre la foto aérea de 1981).

## Fuentes consultadas
- HAER CA-12-4 (c. 1981), Roger Puta (1967), Commons (2025) y KartaView (2016): ver `indice.json`.
- [streetcar.org, la garita](https://www.streetcar.org/?p=32903)
- [Estudio de sombras de 875 California (2015)](https://default.sfplanning.org/publications_reports/Shadow_Analysis_Example02.pdf)
- [Acta de Planificación, 12-9-2013, moción 6241](https://commissions.sfplanning.org/cpcpackets/20130912_cal.min.pdf)
- [Resolución de protección del University Club (2026)](https://media.api.sf.gov/documents/r0247-26.pdf)
- [Historia del University Club](https://www.uclubsf.org/history)
- [Stockton Street Tunnel](https://en.wikipedia.org/wiki/Stockton_Street_Tunnel)
