> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# Mobiliario

`python -X utf8 salida/mobiliario/gen.py` (usa las huellas de vehículos). Comprobación: `salida/vehiculos/comprobar.py`.

## Qué hay
98 farolas de brazo curvo (8 en la glorieta de Sam Houston), 27 postes altos rectos en el aparcamiento grande, 253 tramos de verja en Hermann Drive, 18 farolas de paseo, 56 bancos, 20 mesas de merendero, 47 papeleras, 80 postes de madera, 4 señales de stop y 4 rótulos de calle.

Nada se pone sobre hormigón o senda de `datos/suelo/tipos.npz`: se aparta al borde.

## Prueba
Solo de la existencia, no del sitio (`datos/investigacion/fotos.json`): farolas altas (Cite 1983), farolas de brazo curvo junto a Sam Houston (archivo Henry), papeleras verdes (vídeos) y marrones en el lago. Una búsqueda web no dio nada sobre mobiliario anterior a 1995.

## Supuestos
- Verja: la tela metálica está documentada (Turner, *Cite*, 1983); altura y final por el este, supuestos.
- Todas las posiciones. Ninguna farola sale de su sombra: a 1 m por píxel no se distinguen en la ortofoto.
- El diseño de bancos, mesas, farolas de paseo, postes y rótulos (verde con letra blanca) y qué cruces tienen stop.
- El zoo conserva sus propios bancos y papeleras; aquí solo se añaden en su plaza de entrada.
