"""Hoja de contactos con la foto de ficha de varios modelos de Objaverse: python tools/objaverse_fotos.py salida.jpg uid [uid...]   (o -  y la lista por la entrada)"""
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

DL = Path("D:/dev/verrazano-1980_dl/objaverse")
sal, uids = sys.argv[1], sys.argv[2:]
if uids == ["-"]:
    uids = [x.split()[0] for x in sys.stdin if re.match(r"[0-9a-f]{32}", x)]
criba = re.compile("|".join(uids))
fichas = {}
for p in sorted((DL / "partes").glob("*.jsonl")):
    texto = p.read_text(encoding="utf-8")
    if criba.search(texto):
        for linea in texto.splitlines():
            if criba.search(linea[:60]):
                d = json.loads(linea)
                fichas[d["u"]] = d


def foto(u):
    d = fichas.get(u)
    try:
        r = requests.get(d["f"], headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        return Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception as e:
        print(u, "sin foto:", e)
        return Image.new("RGB", (640, 360), (60, 0, 0))


with ThreadPoolExecutor(8) as ex:
    fotos = list(ex.map(foto, uids))
W, H, C = 400, 225, 5
hoja = Image.new("RGB", (W * C, (H + 20) * ((len(uids) + C - 1) // C)), (20, 20, 20))
d = ImageDraw.Draw(hoja)
f = ImageFont.truetype("arial.ttf", 13)
for i, (u, im) in enumerate(zip(uids, fotos)):
    im.thumbnail((W, H))
    x, y = i % C * W, i // C * (H + 20)
    hoja.paste(im, (x + (W - im.width) // 2, y))
    q = fichas.get(u, {})
    d.text((x + 4, y + H + 2), f"{u[:6]} {q.get('c', 0) // 1000}k {q.get('l')} {q.get('n', '')[:42]}", font=f, fill=(255, 255, 255))
hoja.save(sal, quality=88)
print(sal, hoja.size)
