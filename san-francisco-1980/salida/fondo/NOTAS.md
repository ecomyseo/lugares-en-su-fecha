# Pieza «fondo»

Se rehace con `python -X utf8 salida/fondo/gen.py` y se comprueba con `python -X utf8 salida/fondo/comprobar.py`.

## Qué hay

- `fondo_RE-*`: los 89 edificios sin foto de la banda, con huella oficial, cubierta y casetones del láser de 2010 (`tejados.npz`) y fachada según año, plantas y uso. Tres niveles.
- `fondo_RO-103` y `fondo_RO-104`: rótulos «GW» y «MUTUAL BENEFIT LIFE», en lo alto de sus torres.
- `fondo_ciudad_*`: edificios a la vista desde California (visibilidad por rayos sobre las huellas y el relieve), sin los posteriores a 1980.
- `fondo_torre_*`: One California, GW, Transamerica, Bank of California, Embarcadero Center, Spear y Southern Pacific. `fondo_coit`: Coit Tower.
- `fondo_puente`, `fondo_bahia`, `fondo_colinas`: tramo oeste del puente, agua, Yerba Buena y colinas del este.
- `fondo_suelo`, `fondo_suelo_lejos`: suelo de fuera de la banda (s -140..800, t -104..108). `fondo_coches_*`: coches lejanos.

Kearny (555 California, Hartford, International Building, Pacific Mutual) es de la pieza `kearny`: aquí no está, ni en nivel lejano.

## Fuentes

- Huellas y alturas: data.sfgov.org (`ynuv-fyni`); años: tasación municipal (`wv5m-vpq2`, año 2007), en `anos.json`.
- Relieve: USGS 3DEP (`datos/base/terreno*.npz` y `este.npz`). Pilas del puente: OpenStreetMap, © colaboradores de OpenStreetMap, ODbL (`puente_osm.json`).
- Referencias miradas: HAER CA-12-4 (1981, dominio público), foto de Jon Porter de 1979 y foto de sfinfilm.com (hacia 1965). Ninguna se usa como textura.
- Texturas: todas dibujadas en `tex.py`. No se usan las comunes `c_*`.

Lo no probado está en `datos/dudas/fondo.json`.
