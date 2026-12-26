"""Render desde la cámara de cada foto y montaje foto | render en referencia/hanover/.

    python -X utf8 salida/hanover/comparar.py [nombre ...]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, "D:/dev/boston-1981/tools")
from cota import cota  # noqa: E402

R = Path("D:/dev/boston-1981")
F = Path("D:/dev/fotos-epoca/boston-1981")
D = R / "referencia/hanover"
D.mkdir(parents=True, exist_ok=True)


def p(p0, p1, a, c):
    """Punto a lo largo (a) y hacia fuera (c) de una fachada p0 -> p1."""
    u = np.subtract(p1, p0) / np.hypot(*np.subtract(p1, p0))
    return np.add(p0, u * a) + np.array([u[1], -u[0]]) * c


GOT = ((30.0, -526.0), (13.1, -546.4))
B325 = ((59.2, -489.1), (52.4, -497.9))
B267 = ((-3.2, -568.3), (-11.7, -580.3))
# nombre: (foto, recorte, ancho, alto, punto de vista, altura de ojos, punto mirado, altura mirada, fov)
VISTAS = {
    "287_295": ("aproximado-1980/1980_hanover_street_boston_fb49d2628.jpg", (62, 262, 1732, 1384), 960, 644,
                p(*GOT, 35.0, 13.5), 1.7, p(*GOT, 14.0, 0), 6.0, 76),
    "279_285": ("1975/1975_hanover_street_at_richmond_street_boston_north_end_3b596z809.jpg", (48, 24, 1228, 1760), 640, 940,
                p((12.7, -547.0), (4.8, -557.1), 20.0, 17.0), 1.7, p((12.7, -547.0), (4.8, -557.1), 6.5, 0), 9.6, 66),
    "325_331": ("1975/1975_hanover_street_at_prince_street_boston_cf95qz95v.jpg", (30, 28, 1950, 1310), 960, 640,
                p(*B325, 9.5, 13.0), 2.2, p(*B325, 3.0, 0), 3.9, 52),
    "261_275": ("aproximado-1980/1980_hanover_street_boston_8w331099m.jpg", (55, 258, 1730, 1382), 960, 644,
                p(*B267, -4.0, 12.0), 1.9, p(*B267, 15.0, 0), 5.0, 70),
}
PS = (-46.4, -629.8), (-49.5, -633.7)
CR = (-27.3, -601.6), (-34.6, -612.2)
CA = (-67.7, -656.6), (-53.1, -667.2)
BK = (-32.1, -575.8), (-12.6, -550.7)
VISTAS.update({
    "239_251": ("1975/1975_245_hanover_st_boston_2z113d17d.jpg", (30, 20, 1220, 1780), 640, 946, p(*CR, 0.0, 17.0), 1.7, p(*CR, 5.2, 0), 8.0, 60),
    "225": ("1975/1975_225_hanover_street_boston_wm11f7797.jpg", (20, 20, 1200, 1780), 640, 954, p(*PS, 2.6, 17.0), 1.7, p(*PS, 2.6, 0), 9.4, 62),
    "211_221": ("1975/1975_mother_anna_s_italian_restaurant_211_hanover_street_bos_1c18kx93h.jpg", (25, 25, 1775, 1205), 960, 647, p(*CA, 9.0, 24.0), 1.7, p(*CA, 7.0, 0), 5.5, 58),
    "240_262": ("aproximado-1980/1980_hanover_street_boston_mw233x59t.jpg", (70, 264, 1722, 1372), 960, 644, p(*BK, 24.0, 18.0), 1.8, p(*BK, 15.0, 0), 6.0, 70),
})
VISTAS.update({
    "aerea_cross": ("1975/1975_cross_street_hanover_st_area_from_the_custom_house_towe_8k71v381f.jpg", (25, 20, 1775, 1200), 960, 647, (-190.0, -860.0), 75.0, (-45.0, -625.0), 6.0, 34),
    "supuestas": ("1975/1975_hanover_salem_street_area_from_the_custom_house_tower_b_rb693z96f.jpg", (25, 20, 1775, 1200), 960, 647, (110.0, -640.0), 70.0, (35.0, -475.0), 10.0, 55),
})
VISTAS.update({
    "salutation": ("1975/1975_view_down_salutation_street_from_hanover_street_north_7p88k361t.jpg", (20, 20, 1180, 1780), 640, 971, (149.0, -247.0), 1.7, (164.0, -249.0), 7.5, 66),
    "fleet_norte": ("aproximado-1980/1980_hanover_street_boston_fb49d2628.jpg", (62, 262, 1732, 1384), 960, 644, (93.0, -428.0), 1.7, (140.0, -330.0), 7.0, 72),
})
PIEZAS = "hanover,barrio/bloque_"


def vista(nombre):
    foto, rec, an, al, ojo, h, mira, hm, fov = VISTAS[nombre]
    sal = D / f"{nombre}_render.jpg"
    z0 = float(cota(*mira)) if np.isfinite(cota(*mira)) else 6.0
    z = float(cota(*ojo))
    subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "2", "--factory-startup", "-P", str(R / "blender/ver.py"), "--", str(sal), "--piezas", "hanover", "--mundo", "--suelo",
                    f"--desde={ojo[0]:.2f},{ojo[1]:.2f},{z + h:.2f}", f"--hacia={mira[0]:.2f},{mira[1]:.2f},{z0 + hm:.2f}", "--fov", str(fov), "--ancho", str(an), "--alto", str(al), "--muestras", "12", "--luz", "4"],
                   stdout=(D / "render.log").open("w"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False)
    a = Image.open(F / foto).convert("RGB").crop(rec).resize((an, al))
    b = Image.open(sal).convert("RGB").resize((an, al))
    W = Image.new("RGB", (an * 2 + 8, al), "white")
    W.paste(a, (0, 0))
    W.paste(b, (an + 8, 0))
    W.save(D / f"{nombre}_lado.jpg", quality=88)
    sal.unlink()


for n in (sys.argv[1:] or VISTAS):
    vista(n)
