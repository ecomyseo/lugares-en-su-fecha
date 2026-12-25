"""Atlas de rótulos del zoo (salida/zoo/tex/rotulos.png) y su tabla de recortes (gen/rotulos.json). Tipografía y colores: supuestos."""
import json

from PIL import Image, ImageDraw, ImageFont

Z = "D:/dev/hermann-park-1994/salida/zoo"
W, H = 1024, 1024
im = Image.new("RGB", (W, H), "#2f4a36")
d = ImageDraw.Draw(im)
FILAS = [  # nombre, texto, alto en px, fondo, tinta
    ("zoo", "HOUSTON ZOOLOGICAL GARDENS", 88, "#2f4a36", "#efe6c8"),
    ("kipp", "HERBERT A & ELIZABETH N. KIPP\nMEMORIAL AQUARIUM", 96, "#8a5a42", "#f1ead8"),
    ("taquillas", "TICKETS", 72, "#2f4a36", "#efe6c8"),
    ("precios", "ADMISSION\nADULTS $2.50   SENIORS (65+) $2.00\nCHILDREN 3-12 $.50   UNDER 3 FREE\nOPEN DAILY 10 AM - 6 PM", 136, "#efe6c8", "#23301f"),
    ("tienda", "GIFT SHOP", 72, "#6d3b2c", "#f1ead8"),
    ("primates", "WORTHAM WORLD OF PRIMATES", 80, "#4a3a27", "#efe6c8"),
    ("aves", "TROPICAL BIRD HOUSE", 72, "#2f4a36", "#efe6c8"),
    ("reptiles", "Reptiles", 72, "#5c3a2c", "#efe9da"),        # letras sueltas sobre ladrillo (película de 1981)
    ("mamiferos", "SMALL MAMMAL WORLD", 72, "#2f4a36", "#efe6c8"),
    ("brown", "GEORGE R. BROWN EDUCATION CENTER", 64, "#2d5a40", "#ffffff"),
    ("elefantes", "McNAIR ASIAN ELEPHANT HABITAT", 64, "#4a3a27", "#efe6c8"),
    ("obra", "CHEETAHS COMING SOON", 72, "#e8b32a", "#1c1c1c"),
    ("infantil", "CHILDREN'S ZOO", 64, "#9c2f26", "#fff4d8"),
]
tabla, y = {}, 0
for n, t, alto, fondo, tinta in FILAS:
    lineas = t.count("\n") + 1
    tam = int(alto * .72 / lineas)
    while True:
        f = ImageFont.truetype("C:/Windows/Fonts/arial.ttf" if n == "reptiles" else "C:/Windows/Fonts/georgiab.ttf", tam)
        x0, y0, x1, y1 = d.multiline_textbbox((0, 0), t, font=f, align="center", spacing=4)
        if x1 - x0 < W - 60 and y1 - y0 < alto - 14:
            break
        tam -= 2
    an = int(x1 - x0) + 48
    d.rectangle([0, y, an - 1, y + alto - 1], fill=fondo)
    if n != "reptiles":
        d.rectangle([4, y + 4, an - 5, y + alto - 5], outline=tinta, width=2)
    d.multiline_text(((an - (x1 - x0)) / 2 - x0, y + (alto - (y1 - y0)) / 2 - y0), t, font=f, fill=tinta, align="center", spacing=4)
    tabla[n] = [0, y, an, alto]
    y += alto
assert y <= H, y
im.save(Z + "/tex/rotulos.png")
json.dump(tabla, open(Z + "/gen/rotulos.json", "w"))
print("alto usado", y)
