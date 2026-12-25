"""Hoja con las vistas de blender/ver_glb.py: python tools/objaverse_hoja.py salida.jpg lista.txt|uid...   (dos vistas por modelo, ocho por fila de cuatro)"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DL = Path("D:/dev/verrazano-1980_dl/objaverse")
sal, resto = sys.argv[1], sys.argv[2:]
if len(resto) == 1 and Path(resto[0]).exists():
    resto = re.findall(r"([0-9a-f]{32})\.glb", Path(resto[0]).read_text())
fichas = sorted({p for u in resto for p in (DL / "fichas").glob(f"{u}*.json")})
W, H, C = 480, 293, 4
im = Image.new("RGB", (W * C, (H + 18) * ((len(fichas) * 2 + C - 1) // C)))
d = ImageDraw.Draw(im)
f = ImageFont.truetype("arial.ttf", 14)
k = 0
for p in fichas:
    q = json.loads(p.read_text(encoding="utf-8"))
    g = DL / "glb" / f"{p.stem}.json"
    g = json.loads(g.read_text(encoding="utf-8")) if g.exists() else {}
    for i in (0, 1):
        x, y = k % C * W, k // C * (H + 18)
        k += 1
        j = p.with_name(f"{p.stem}_{i}.jpg")
        if j.exists():
            im.paste(Image.open(j).resize((W, H)), (x, y))
        d.text((x + 4, y + H + 1), f"{p.stem[:6]} {q['tri'] // 1000}k {g.get('l', '')} {g.get('n', '')[:42]}", font=f, fill=(255, 255, 255))
im.save(sal, quality=86)
print(sal, im.size)
