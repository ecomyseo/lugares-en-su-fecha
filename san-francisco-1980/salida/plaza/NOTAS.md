# Pieza «plaza»: St. Mary's Square y las casas de Grant

Se rehace entera con `python -X utf8 salida/plaza/gen.py` y se comprueba con `salida/plaza/comprobar.py`.
La ficha recoge lo que se ha construido; lo no probado está en `datos/dudas/plaza.json`.

Cotas: losa a 30,0 m (30,92 en el cuadrante sureste, donde apoyan los coches); 562 Grant sobre la acera a 29,55; 675 California a 28,5.

## Ficha de fachadas

### 562-574 Grant (SG-012), cara de California (7,6 m)
- Fuente: foto de Jon Porter del 3-08-1979 (`referencia/usuario/54705032815`).
- Planta baja de 4,8 m: ventana cuadrada hundida (1,25 x 1,6), local en la esquina (bajo el toldo de «carteles»), paño de lamas granate #4a2029 y pilastra ancha de esquina.
- Dos pisos (suelos de balcón a 5,14 y 9,04 m) con 3 ventanas altas de arco rebajado (0,86 x 2,85 y 2,6), hundidas 30 cm.
- Balcones de hierro negro #17181a de 4,8 m con volutas, escala recta entre ambos y ménsulas.
- Imposta doble a 4,3 y 4,8 m, imposta a 8,55, cornisa a 12,45, peto hasta 13,75.
- Estuco gris pardo #948975 muy manchado; molduras #8b8270; carpintería oscura #3b332c.

### 562 Grant, cara de Grant (18 m)
- No se ve en ninguna foto de época. Mismo orden que la de California: 4 locales, dos grupos de 3 ventanas de arco por piso, sin balcones.

### 675 California (SG-014), norte (8,4 m)
- Misma foto. De oeste (Grant) a este: paño macizo azul oscuro #222c40 de 3,1 m hasta 11,65 m (casa con la muesca de la huella y con el láser, 40,2 m en el frente); muro cortina de 5,3 m en 4 bahías.
- Muro cortina: montantes de aluminio #b2b6b6, tres plantas, antepechos negros y blancos, zócalo de azulejo negro #17191b, remate inclinado de 8,55 m (Quincy) a 9,6 m (lado Grant), puerta de aluminio.
### 675, costado de Quincy (17,75 m)
- 5,3 m de muro cortina con la escalera tras el vidrio; el resto, obra pintada con 4 ventanas correderas por piso (supuesto).

### 675, cuerpo sur (SG-013)
- Sin foto. Estuco #9b8f7b a Grant (local y 2 ventanas por piso), ladrillo pintado #a89d89 a Quincy, peto a 11,6 m.

## La plaza
- Losa en damero claro de 2,3 m (#c6bca6 y #b4aa94) con juntas lisas, hasta s ≈ 650.
- Al este, el aparcamiento al aire libre de las aéreas de 1981 y 1982 (AP-S1 de `datos/observado1981.json`): asfalto, dos filas de plazas pintadas (los coches los pone «vehiculos») y bordillo de 14 cm. El damero hasta s 671 era la ampliación posterior.
- Arriates, jardineras y paseos según la aérea de 1956 (`datos/revision/plaza_1956.json`); `arriates.py` los suaviza, los recorta a la losa y escribe `arriates.json` (id, clase, `poligono_st`, `z_tierra`; `z_puntos` da la cota de cada vértice donde la losa sube al oeste y al sureste). Césped: B, C, D, F. Tierra con cubresuelos: A, H, J, K. Jardineras: G, I, I2. Bordillo de 20 cm (50 en las jardineras).
- Bancos pegados al borde de los arriates, de espaldas a ellos; 7 farolas negras estriadas sobre el pavimento.
- Escalera de California en chaflán desde la esquina de Quincy: eje curvo de 16,4 m, 4,8 m de ancho, 17 peldaños de 15,5 x 36 cm en tres tramos (6, 6 y 5), tres pasamanos. La mejilla del nordeste es el pretil del muro de California, que entra en curva; la del suroeste es baja y en pendiente.
- Entrada de Pine con Quincy: rampa entre muretes. Barandillas en Quincy y Pine.
- Muro del garaje a California: estuco crema #d8cdb4, paño de ladrillo #9c5a45 con ventanas de cuadrícula, boca de coches en s 637 (fotos de 2016).
- Muro de Pine liso #b5a58c con su boca; cara este con huecos de ventilación; solar de aparcamiento a la cota 20 (láser de 2010).
- Estatua de Sun Yat-sen: 6,71 m, pedestal de granito rosa #b87b6d de 2,15 m en tres cuerpos, medallón «DR. SUN YAT SEN 1866-1925», faldón de acero remachado, mangas, botonadura, manos y cabeza de granito; mira al este.
- Memorial de 1951: placa de bronce (1,32 x 1,0) con águila y leyenda, sobre dos pies. Los nombres van en trazos.
- Tres sombrillas en la terraza que construye «kearny» (33,97 y 36,46 m).

## Lo que no es de esta pieza
Árboles (vegetación), poste de las bocinas y papeleras (mobiliario), todos los letreros y toldos (carteles), cuerpo bajo del International Building (kearny), aceras de California (suelo).
La acera de Pine de s 610 a 708 (t -95 a -99,8) la hace esta pieza, porque cae dentro de su polígono de `datos/terrenos.json`.
