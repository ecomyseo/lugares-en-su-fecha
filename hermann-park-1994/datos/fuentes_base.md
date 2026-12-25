# Fuentes de la base geográfica

Descargado el 24/12/2026 con User-Agent «map-research/1.0».

| Fichero | Qué es | Fecha del dato | Procedencia | Licencia |
|---|---|---|---|---|
| `base/orto_1995.*`, `orto_1995_gris.png` | Ortofoto infrarrojo color, 1 m (DOQQ `top-1996-cir-1m_2995212`) | **23/01/1995** | TxGIO (antes TNRIS), ImageServer `TOP/TOP96_BW_CIR_1m`, programa Texas Orthoimagery (USGS) | CC0 1.0 (colección «Texas TOP Imagery» del catálogo de TxGIO) |
| `base/orto_1983.*` | Ortofoto NHAP infrarrojo color | **17/02/1983** | TxGIO, ImageServer `NHAP/NHAP81_CIR_75cm` | CC0 1.0 («Texas NHAP Imagery») |
| `base/terreno.tif`, `superficie_2001.tif`, `originales/lidar2001/*.laz` | Lidar HCFCD de Harris County (proyecto TSARP) | 07/10 a 05/11/**2001** | NOAA Digital Coast, conjunto 102, `noaa-nos-coastal-lidar-pds.s3.amazonaws.com/laz/geoid18/102/` | Datos públicos de NOAA (metadatos del conjunto en la misma carpeta) |
| `base/originales/topo/bellaire_1982.pdf`, `bellaire_1995.pdf` | Mapa topográfico USGS 1:24.000, hoja Bellaire | ediciones 1982 y 1995 (la de 1995 puede recoger revisiones posteriores a enero: no comprobado) | USGS, The National Map (`prd-tnm.s3.amazonaws.com`) | Dominio público |
| `base/osm_hoy.json`, `vectores_hoy_local.json` | Calles, edificios, agua, caminos, vías | **HOY** (2026) | OpenStreetMap, Overpass API | ODbL 1.0, «© colaboradores de OpenStreetMap» |

## Notas

- La descarga directa de los ZIP de `data.geographic.texas.gov` respondió 403, así que las ortofotos se pidieron al ImageServer oficial de TxGIO (remuestreo cúbico a la proyección local). No se usó ninguna vía alternativa sobre los ZIP.
- El vuelo de 19/01/1995 (`top-1996-cir-1m_2995221`) cubre la hoja Park Place, al este de -95,375, fuera del recorte.
- No se consultó Google ni historicaerials.com.

## Reconstrucción

`python tools/lidar2001.py` y después `python tools/base.py` (Python 3.12 con numpy, scipy, Pillow, pyproj, laspy y lazrs). `tools/tnris.py` lista los recursos de TxGIO por cuadrícula. `osm_hoy.json` es la descarga de Overpass de la caja 29.705,-95.402,29.727,-95.376.
