# Pieza «mobiliario» (importable, 23/12/2026)

Orden para repetir: `gente_bajar.py`, `texturas.py`, `blender -b -t 2 -P gen.py`, `-P caballo.py`, `-P gente.py`, `colocar.py`
(llama a `gente_colocar.py`), `comprobar.py`. Hojas de control: `hoja.py`, `vista.py` (calle con suelo por tipos), `render.py`.

## Hecho
- 87 mallas, unas 10.200 instancias: 2.500 bancos, 1.170 farolas, vallas (Sheep Meadow entero), barandillas, papeleras, fuentes,
  semáforos, bocas, buzones, cabinas, rótulos, 20 señales de ruta ciclista, 7 coches de caballos con caballo, carritos,
  sombrillas, 220 pintadas en la tapia y los muros, papeles, latas y hojas.
- Gente: 29 figuras (Microsoft Rocketbox, MIT) en postura con sus animaciones; unas 310 colocadas.
- Semáforo, buzón, cabina y boca de riego copiados de Verrazano 1980 (ranuras `mob_calle_*`).
- `comprobar.py`: quedan 6 avisos menores (pies a 10 cm del suelo en 3 sentados, un tramo de valla hundido, un banco en bordillo,
  un tramo de barandilla a 9 cm).

## Sin fuente (todo va como `"seguro": false`)
- El sitio exacto de casi todo sale de las sendas y puntos de OSM (de hoy) y del suelo de 1981.
- La señal de ruta ciclista es la municipal de abril de 1980 redibujada; que estuviera en el parque no está comprobado.
- Rótulo «FALL1980» de Operation Green Grass: la foto F026 deja ver «FALL198…»; el 1980 es por la reapertura de septiembre de 1980.
- Fuentes de beber, sombrillas (vistas en 1982), quioscos, casetas, vallas de nieve, aros del Mall, bicicletas aparcadas.
- Los avatares son de hacia 2005-2020: ropa lisa sin aparatos, pero el calzado deportivo y algún corte son modernos.
- Cartel de The Pond: recorte de la foto F025 (mirar su licencia en `referencia/indice.json`).

## Flojo o falta
- Rótulo de 5.ª Av. con la 59 (no hay cruce en OSM). Sin pintadas en rocas. Sin gente sentada en el césped ni en escalinatas.
- Coches de caballos angulosos, sin arreos; cochero sin chistera (usa figura sentada de calle).
- No se ha comprobado con árboles y edificios en el mismo render; se mira en Unreal.
