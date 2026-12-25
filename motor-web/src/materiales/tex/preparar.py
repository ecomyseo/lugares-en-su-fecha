"""Texturas propias de los materiales, sacadas de los datos del juego (solo lectura). Repetible: python preparar.py"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
AQUI = Path(__file__).resolve().parent
JUEGO = Path("D:/dev/central-park-1981")
DATOS = JUEGO / "datos/unreal"
CX, CY, LADO = 45, -50, 1024          # recorte de 1.024 m alrededor de la terraza

# ruidos y grietas del suelo; hojas caídas
Image.open(DATOS / "grietas.png").convert("RGBA").resize((1024, 1024), Image.LANCZOS).save(AQUI / "ruidos.png")
Image.open(DATOS / "base/hojas.png").convert("RGBA").resize((1024, 1024), Image.LANCZOS).save(AQUI / "hojas.png")

# densidad de arbolado (canal r de zona.png: 1 m por píxel, norte arriba)
z = Image.open(DATOS / "zona.png")
z = z.resize((2600, 2600), Image.BILINEAR)          # viene a 1,27 m por píxel
x0, f0 = CX + 1300 - LADO // 2, 1300 - CY - LADO // 2
z.getchannel(0).crop((x0, f0, x0 + LADO, f0 + LADO)).save(AQUI / "arbolado.png")

# césped de cerca: cota (cm, int16) y densidad (u8) del mismo recorte
b = (JUEGO / "unreal/Content/Datos/cesped.bin").read_bytes()
n, medio = struct.unpack_from("<if", b)
cota = np.frombuffer(b, "<i2", n * n, 8).reshape(n, n)
dens = np.frombuffer(b, "u1", n * n, 8 + n * n * 2).reshape(n, n)
assert n == 2600 and medio == 1300, (n, medio)
c = cota[f0:f0 + LADO, x0:x0 + LADO]
d = dens[f0:f0 + LADO, x0:x0 + LADO]
(AQUI / "hierba.bin").write_bytes(struct.pack("<iii", LADO, x0 - 1300, 1300 - f0) + c.tobytes() + d.tobytes())

# rizos del agua: pendientes (R = dx, G = dz) de una suma de ondas con número de onda entero, así la baldosa casa sola
rng = np.random.default_rng(1981)
N = 512
u = np.arange(N) / N
X, Y = np.meshgrid(u, u)
sx, sy = np.zeros((N, N)), np.zeros((N, N))
for _ in range(90):
    k = rng.uniform(3, 28)
    a = rng.uniform(0, 2 * np.pi)
    kx, ky = round(k * np.cos(a)), round(k * np.sin(a))
    m = np.hypot(kx, ky)
    if m == 0:
        continue
    s = np.cos(2 * np.pi * (kx * X + ky * Y) + rng.uniform(0, 6.3)) * m ** -0.6
    sx += s * kx / m
    sy += s * ky / m
tope = max(abs(sx).max(), abs(sy).max())
olas = np.stack([sx / tope * 127 + 128, sy / tope * 127 + 128, np.full((N, N), 255)], -1)
Image.fromarray(olas.astype(np.uint8), "RGB").save(AQUI / "olas.png")

for f in sorted(AQUI.glob("*.*")):
    print(f.name, f.stat().st_size)
print("cota en el lago (x 40, y 60):", c[(1300 - 60) - f0, (1300 + 40) - x0] / 100, "densidad", d[(1300 - 60) - f0, (1300 + 40) - x0])
