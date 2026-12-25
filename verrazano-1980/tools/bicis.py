"""Marcas de bicicleta en el suelo: el dibujo en cuadriláteros planos y su colocación a lo largo de un carril.

La bicicleta sale de la señal verde BIKE ROUTE fotografiada en Nueva York en abril de 1980 (MCNY, «Bicycle Advocacy in New York City»),
vuelta hacia la derecha, y se coloca como la que se fotografió pintada en este paseo en 1999: de perfil, atravesada en el carril, con una
flecha a cada lado (la de bajada a la izquierda, la de subida a la derecha). Los huecos de los aros son los puentes de la plantilla.

    from bicis import simbolo, colocar
    q = colocar(simbolo(1.5), p, d)      # (k, 4, 2) en metros: p = centro; d = sentido en que se lee

Ejecutado como guion, dibuja una prueba en renders/bicis_prueba.png."""
import math

import numpy as np

GROSOR = 27.0                      # trazo, en unidades del dibujo (576 = largo de la bicicleta)
RUEDA_1, RUEDA_2, RADIO = np.array([190.0, 248.0]), np.array([566.0, 246.0]), 100.0
PEDAL = np.array([383.0, 275.0])


def _trazo(a, b, g=GROSOR, corta_a=0.0, corta_b=0.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    ln = float(np.hypot(*d))
    d = d / ln
    a, b = a + d * corta_a, b - d * corta_b
    n = np.array([-d[1], d[0]]) * g / 2
    return [a - n, b - n, b + n, a + n]


def _arco(c, r, g, a0, a1, paso=12.0):
    k = max(1, int(math.ceil(abs(a1 - a0) / paso)))
    t = np.radians(np.linspace(a0, a1, k + 1))
    f, h = r + g / 2, r - g / 2
    out = []
    for i in range(k):
        e = lambda j, q: c + q * np.array([math.cos(t[j]), math.sin(t[j])])
        out.append([e(i, h), e(i, f), e(i + 1, f), e(i + 1, h)])
    return out


def _bicicleta():
    q = []
    for c, giro in ((RUEDA_1, 28.0), (RUEDA_2, 62.0)):                   # aros en cuatro trozos
        for k in range(4):
            q += _arco(c, RADIO - GROSOR / 2, GROSOR, giro + 90 * k + 8, giro + 90 * (k + 1) - 8)
        q += _arco(c, 7.0, 14.0, 0, 360, 60.0)                           # buje
    q.append(_trazo((330, 40), (262, 40)))                               # manillar
    q.append(_trazo((262, 40), (250, 72), corta_a=-6))
    q.append(_trazo((253, 96), RUEDA_1, corta_b=20))                     # dirección y horquilla
    q.append(_trazo((262, 117), (470, 117), corta_a=12, corta_b=8))      # barra superior
    q.append(_trazo((252, 140), PEDAL, corta_a=22, corta_b=26))          # barra diagonal
    q.append(_trazo((478, 92), PEDAL, corta_b=26))                       # tubo del sillín
    q.append(_trazo(PEDAL, RUEDA_2, corta_a=26, corta_b=20))             # vaina
    q.append(_trazo((482, 128), RUEDA_2, corta_a=10, corta_b=20))        # tirante
    q.append(_trazo((424, 74), (534, 74), GROSOR + 2))                   # sillín
    q += _arco(PEDAL, 9.0, 18.0, 0, 360, 45.0)                           # plato
    q.append(_trazo(PEDAL, (376, 214), 18, corta_a=20))                  # bielas y pedales
    q.append(_trazo(PEDAL, (391, 336), 18, corta_a=20))
    q.append(_trazo((350, 214), (402, 214), 18))
    q.append(_trazo((365, 336), (417, 336), 18))
    q = np.array(q, float)
    q[..., 0] = -(q[..., 0] - 378.0) / 576.0                             # mira a la derecha; largo = 1
    q[..., 1] = -(q[..., 1] - 187.0) / 576.0
    return q


def _flecha(largo, ancho):
    """Flecha hacia +y centrada en el origen."""
    p, a, f = largo * 0.44, ancho / 2, ancho * 0.17
    y0, y1, y2 = -largo / 2, largo / 2 - p, largo / 2
    cola = [(-f, y0), (f, y0), (f, y1 - 0.02 * largo), (-f, y1 - 0.02 * largo)]
    punta_d, punta_i = [(0, y1), (a, y1), (a * 0.5, (y1 + y2) / 2), (0, y2)], [(0, y1), (0, y2), (-a * 0.5, (y1 + y2) / 2), (-a, y1)]
    return np.array([cola, punta_d, punta_i], float)


def simbolo(largo=1.5, estira=1.3, flechas=True):
    """Cuadriláteros en metros: x = de través, y = a lo largo. estira: alargado para verlo de lejos, como toda marca vial."""
    b = _bicicleta() * largo
    b[..., 1] *= estira
    if not flechas:
        return b
    f = _flecha(largo * 0.62, largo * 0.30)
    lado = largo * 0.76
    baja = -f + np.array([-lado, 0.0])
    sube = f + np.array([lado, 0.0])
    return np.concatenate([b, baja, sube])


def colocar(q, p, d):
    """Lleva el dibujo al punto p, legible para quien avanza en el sentido d."""
    d = np.asarray(d, float) / np.hypot(*d)
    der = np.array([d[1], -d[0]])
    return np.asarray(p, float) + q[..., :1] * der + q[..., 1:] * d


if __name__ == "__main__":
    from pathlib import Path

    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1500, 760), (74, 78, 74))
    dr = ImageDraw.Draw(im)
    for q, cx, esc in ((simbolo(1.5), 480, 300), (simbolo(1.15, 1.3), 1180, 210)):
        for c in q:
            dr.polygon([(cx + x * esc, 380 - y * esc) for x, y in c], fill=(225, 222, 210))
    sal = Path(__file__).resolve().parent.parent / "renders/bicis_prueba.png"
    im.save(sal)
    print(sal, len(simbolo()), "cuadriláteros; ancho", np.ptp(simbolo()[..., 0]).round(2), "alto", np.ptp(simbolo()[..., 1]).round(2))
