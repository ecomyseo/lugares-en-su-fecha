"""Foto aérea (NAIP) y vista cenital del modelo con el mismo encuadre, lado a lado.

Uso: python -I lamina_cenital.py <naip.tif> <plaza_cenital.png> <salida.png>
El encuadre es el de la cámara «cenital» de escena.py: x de -90 a 90, y de -95 a 90.
"""
import sys

from PIL import Image

Image.MAX_IMAGE_PIXELS = None
tif, render, salida = sys.argv[1:4]
orto = Image.open(tif).convert("RGB")
ppm = orto.width / 400.0
foto = orto.crop((int(110 * ppm), int(110 * ppm), int(290 * ppm), int(295 * ppm))).resize((1260, 1295), Image.BICUBIC)
modelo = Image.open(render).convert("RGB").resize((1260, 1295))
hoja = Image.new("RGB", (2530, 1295), (0, 0, 0))
hoja.paste(foto, (0, 0))
hoja.paste(modelo, (1270, 0))
hoja.save(salida)
print(salida)
