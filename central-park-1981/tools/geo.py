"""Sistema de medidas común a todas las piezas. Todo en metros.

Origen: 40.7746 N, 73.9714 O (centro de la zona, junto a Bethesda Terrace). x = este, y = norte (UTM 18N, EPSG:26918),
z = altitud real sobre el nivel del mar (NAVD88); el agua está en z = 0.
Zona jugable: rectángulo de 2 km2 girado con la cuadrícula de Manhattan (de la calle 59 a la 85, de Central Park West a la 5.ª Avenida).
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

Image.MAX_IMAGE_PIXELS = None
LAT, LON = 40.7746, -73.9714
LARGO, ANCHO = 2150.0, 930.0              # m, 2,0 km2
GIRO = math.radians(28.9)                 # rumbo de las avenidas de Manhattan desde el norte, en sentido horario
DL = Path("D:/dev/central-park-1981_dl")
RAIZ = Path("D:/dev/central-park-1981")
_utm = Transformer.from_crs("EPSG:4326", "EPSG:26918", always_xy=True)
_inv = Transformer.from_crs("EPSG:26918", "EPSG:4326", always_xy=True)
_pies = Transformer.from_crs("EPSG:2263", "EPSG:26918", always_xy=True)
OX, OY = _utm.transform(LON, LAT)
PIE = 0.3048


def a_local(lon, lat):
    """Grados (número o vector) -> metros locales."""
    x, y = _utm.transform(lon, lat)
    return np.asarray(x) - OX, np.asarray(y) - OY


def a_grados(x, y):
    return _inv.transform(np.asarray(x) + OX, np.asarray(y) + OY)


def de_pies(x, y):
    """Coordenadas del plano estatal de Nueva York en pies (x, y de los censos de árboles) -> metros locales."""
    a, b = _pies.transform(x, y)
    return np.asarray(a) - OX, np.asarray(b) - OY


def anillos(geom):
    """GeoJSON Polygon o MultiPolygon en grados -> lista de polígonos [exterior, hueco, ...] en metros locales (N,2)."""
    partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    out = []
    for p in partes:
        poli = []
        for an in p:
            a = np.asarray(an, float)
            x, y = a_local(a[:, 0], a[:, 1])
            poli.append(np.column_stack([x, y]))
        out.append(poli)
    return out


def lineas(geom):
    partes = geom["coordinates"] if geom["type"].startswith("Multi") else [geom["coordinates"]]
    out = []
    for p in partes:
        a = np.asarray(p, float)
        x, y = a_local(a[:, 0], a[:, 1])
        out.append(np.column_stack([x, y]))
    return out


def capa(nombre):
    """Entidades de una capa GeoJSON bajada: lista de (propiedades, geometría)."""
    d = json.loads((DL / f"{nombre}.geojson").read_text(encoding="utf-8"))["features"]
    return [(f["properties"], f["geometry"]) for f in d if f["geometry"]]


class Terreno:
    """Altura del suelo (3DEP, 1 m por celda, ±1.300 m). Los tableros de puentes no están: es el suelo desnudo."""

    def __init__(self, nombre="terreno", margen=1300.0):
        self.a = np.asarray(Image.open(DL / f"{nombre}.tif"), dtype=np.float32)
        self.a = np.where(np.abs(self.a) > 1000, 0, self.a)  # los huecos vienen con valores enormes de los dos signos
        self.m, self.n = margen, self.a.shape[0]

    def __call__(self, x, y):
        from scipy.ndimage import map_coordinates
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        c = (x + self.m) / (2 * self.m) * self.n - 0.5
        f = (self.m - y) / (2 * self.m) * self.n - 0.5
        return map_coordinates(self.a, [f, c], order=1, mode="nearest")


class Foto:
    """Ortofoto web (foto1951, foto1996, foto2001, foto2006) con conversión metros locales <-> píxel."""
    R = 6378137.0

    def __init__(self, nombre="foto1996"):
        self.im = Image.open(DL / f"{nombre}.png")
        self.j = json.loads((DL / f"{nombre}.json").read_text())

    def pixel(self, x, y):
        lon, lat = a_grados(x, y)
        mx = np.radians(lon) * self.R
        my = np.arcsinh(np.tan(np.radians(lat))) * self.R
        return (mx - self.j["mx0"]) / self.j["mpp"], (self.j["my1"] - my) / self.j["mpp"]

    def local(self, px, py):
        mx = np.asarray(px, float) * self.j["mpp"] + self.j["mx0"]
        my = self.j["my1"] - np.asarray(py, float) * self.j["mpp"]
        return a_local(np.degrees(mx / self.R), np.degrees(np.arctan(np.sinh(my / self.R))))

    def recorte(self, x0, y0, x1, y1, px=1200):
        """Imagen del rectángulo en metros locales, norte arriba, remuestreada a `px` de ancho."""
        alto = max(1, int(px * (y1 - y0) / (x1 - x0)))
        esq = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
        q = [float(v) for e in esq for v in (lambda p: (p[0], p[1]))(self.pixel(*e))]
        return self.im.transform((px, alto), Image.QUAD, q, Image.BICUBIC)
