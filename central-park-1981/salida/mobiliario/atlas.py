"""Reparto de los atlas del mobiliario (lo comparten texturas.py y gen.py): nombre -> (x, y, ancho, alto) en píxeles de 2048."""
M = {"verde": (0, 0, 1024, 256), "verde_desc": (1024, 0, 1024, 256), "madera_osc": (0, 256, 1024, 256),
     "liston": (1024, 256, 1024, 256), "hormigon": (0, 512, 512, 512), "granito": (512, 512, 512, 512),
     "hierro": (1024, 512, 512, 512), "galv": (1536, 512, 512, 512)}
for _i, _n in enumerate(["negro", "rojo", "amarillo", "blanco", "azul", "granate", "cuero", "crin"]):
    M[_n] = (_i * 256, 1024, 256, 256)
for _i, _n in enumerate(["alum", "bidon", "oxido", "globo", "papel", "naranja", "kraft", "verde_p"]):
    M[_n] = (_i * 256, 1280, 256, 256)
M["sombrilla"] = (0, 1536, 1024, 256)
M["prensa"] = (1024, 1536, 1024, 512)

R = {"ogg": (0, 0, 768, 512), "parks": (0, 512, 768, 256), "parrillas": (0, 768, 768, 256), "pond": (768, 0, 1280, 1024),
     "obras": (0, 1536, 768, 384), "bici": (768, 1536, 512, 384)}
CALLES = ["CENTRAL PARK SO", "5 AV", "W 59 ST", "E 59 ST", "CENTRAL PARK W", "W 72 ST", "E 72 ST", "W 81 ST", "E 79 ST",
          "W 65 ST"]
for _i, _n in enumerate(CALLES):
    R[_n] = ((_i % 4) * 512, 1024 + (_i // 4) * 128, 512, 128)

# calcas (con alfa): 8 pintadas y 8 restos en el suelo
K = {f"tag{_i}": ((_i % 4) * 512, (_i // 4) * 384, 512, 384) for _i in range(12)}
for _i, _n in enumerate(["periodico", "papel_bola", "lata", "vaso", "hojas0", "hojas1", "anillas", "colillas"]):
    K[_n] = ((_i % 4) * 512, 1152 + (_i // 4) * 448, 448, 448)


def uv(celda, atlas=M, margen=4):
    x, y, w, h = atlas[celda]
    return ((x + margen) / 2048, 1 - (y + h - margen) / 2048, (x + w - margen) / 2048, 1 - (y + margen) / 2048)
