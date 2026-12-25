"""Oleaje del estrecho en bucle: pendientes de una superficie de verdad, no ruido que se desliza.

    python tools/olas.py      -> datos/unreal/mar_a.bin (64 m, olas de 0,8 a 32 m, bucle de 8 s), mar_b.bin (7,5 m, de 4,5 cm a 0,8 m,
                                 bucle de 2,67 s) y mar.json

Espectro de Elfouhaily et al. (1997) para viento flojo del suroeste (5,5 m/s) con 8 km de agua por delante; cada onda corre a la velocidad que
le toca (gravedad y tensión superficial) y las crestas se afilan con el desplazamiento horizontal de Gerstner. Cada .bin son 64 capas de
512 x 512 BGRA8 con la pendiente de la normal (-dh/dx, -dh/dy) partida por «tope»; el eje y va hacia el sur, como en Unreal.
mar.json lleva la pendiente cuadrática media de cada mapa y qué parte queda en cada nivel de detalle: lo que no cabe en un píxel pasa a
ensanchar el reflejo en vez de aplanar el agua lejana.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import fft

SAL = Path("D:/dev/verrazano-1980/datos/unreal")
G, TENSION = 9.81, 7.4e-5
VIENTO, AGUAS = 5.5, 8000.0
RUMBO = np.arctan2(-0.70, 0.72)                                   # hacia el nordeste (x este, y sur)
MAPAS = {"a": dict(metros=64.0, corta=0.8, larga=32.0, bucle=8.0, tope=0.8, afila=1.0, semilla=1980),
         "b": dict(metros=7.5, corta=0.045, larga=0.8, bucle=8.0 / 3, tope=1.0, afila=0.9, semilla=27)}
LADO, CAPAS = 512, 64


def espectro(k):
    """Elfouhaily: densidad de energía S(k) en m3 y reparto de direcciones delta(k)."""
    km, cm = 370.0, 0.23
    c = np.sqrt(G / k * (1 + (k / km) ** 2))
    k0 = G / VIENTO ** 2
    edad = 0.84 * np.tanh((k0 * AGUAS / 2.2e4) ** 0.4) ** -0.75
    kp = k0 * edad ** 2
    cp = VIENTO / edad
    roce = np.sqrt(0.00144) * VIENTO
    gama = 1.7 if edad < 1 else 1.7 + 6 * np.log10(edad)
    s = 0.08 * (1 + 4 * edad ** -3)
    raiz = np.sqrt(k / kp)
    pico = np.exp(-1.25 * (kp / k) ** 2) * gama ** np.exp(-(raiz - 1) ** 2 / (2 * s ** 2))
    largas = 0.5 * 6e-3 * np.sqrt(edad) * cp / c * pico * np.exp(-edad / np.sqrt(10) * (raiz - 1))
    am = 1e-2 * (1 + (1 if roce < cm else 3) * np.log(roce / cm))
    cortas = 0.5 * am * cm / c * pico * np.exp(-0.25 * (k / km - 1) ** 2)
    delta = np.tanh(np.log(2) / 4 + 4 * (c / cp) ** 2.5 + 0.13 * roce / cm * (cm / c) ** 2.5)
    return (largas + cortas) / k ** 3, delta


def pendiente_media(desde, hasta):
    k = np.geomspace(desde, hasta, 4000)
    return float(np.trapezoid(k ** 2 * espectro(k)[0], k))


def capas(metros, corta, larga, bucle, tope, afila, semilla):
    rng = np.random.default_rng(semilla)
    k1 = np.fft.fftfreq(LADO, metros / LADO) * 2 * np.pi
    kx, ky = np.meshgrid(k1, k1)
    k = np.hypot(kx, ky)
    k[0, 0] = 1
    s, delta = espectro(k)
    fi = np.arctan2(ky, kx) - RUMBO
    psi = s / (2 * np.pi * k) * (1 + delta * np.cos(2 * fi)) * (1 + 0.92 * np.tanh(4 * np.cos(fi)))
    psi *= (k >= 2 * np.pi / larga) * (k < 2 * np.pi / corta)
    dk = 2 * np.pi / metros
    a = (rng.standard_normal((LADO, LADO)) + 1j * rng.standard_normal((LADO, LADO))) * np.sqrt(psi) * dk
    a[0, 0] = 0
    w = np.sqrt(G * k + TENSION * k ** 3)
    w = np.maximum(np.round(w * bucle / (2 * np.pi)), 1) * 2 * np.pi / bucle
    fila, col = np.mgrid[0:LADO, 0:LADO].astype(np.float32)
    paso = metros / LADO
    salida, alto = [], []
    for i in range(CAPAS):
        at = a * np.exp(-1j * w * bucle * i / CAPAS)

        def campo(m):
            return (fft.ifft2(m * at, workers=4).real * LADO * LADO).astype(np.float32)

        alto.append(campo(1.0).std())
        hx, hy = campo(1j * kx), campo(1j * ky)
        dx, dy = campo(1j * kx / k) * afila, campo(1j * ky / k) * afila
        jxx, jyy, jxy = 1 - campo(kx * kx / k) * afila, 1 - campo(ky * ky / k) * afila, -campo(kx * ky / k) * afila
        det = np.maximum(jxx * jyy - jxy * jxy, 0.3)
        sx, sy = (jyy * hx - jxy * hy) / det, (jxx * hy - jxy * hx) / det
        # de qué punto sin desplazar viene cada punto de la rejilla
        u, v = col.copy(), fila.copy()
        for _ in range(6):
            ex, ey = (cv2.remap(d, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for d in (dx, dy))
            u, v = col - ex / paso, fila - ey / paso
        salida.append(np.stack([cv2.remap(q, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for q in (sx, sy)]))
    return np.array(salida), float(np.mean(alto))


def queda(p):
    """Parte de la pendiente cuadrática que sobrevive en cada nivel de detalle."""
    r = []
    while True:
        r.append(float((p ** 2).sum(1).mean()))
        if p.shape[-1] == 1:
            return [round(x / r[0], 4) for x in r]
        p = (p[..., ::2, ::2] + p[..., 1::2, ::2] + p[..., ::2, 1::2] + p[..., 1::2, 1::2]) / 4


if __name__ == "__main__":
    sal = Path(sys.argv[1]) if len(sys.argv) > 1 else SAL
    info = {"lado": LADO, "capas": CAPAS, "resto": round(pendiente_media(2 * np.pi / MAPAS["b"]["corta"], 6000), 5)}
    for n, m in MAPAS.items():
        p, alto = capas(**m)
        media = float((p ** 2).sum(1).mean())
        fuera = float((np.abs(p) > m["tope"]).mean())
        b = np.full((CAPAS, LADO, LADO, 4), 255, np.uint8)
        b[..., 2] = np.clip(-p[:, 0] / m["tope"] * 127.5 + 127.5, 0, 255).round()
        b[..., 1] = np.clip(-p[:, 1] / m["tope"] * 127.5 + 127.5, 0, 255).round()
        b.tofile(sal / f"mar_{n}.bin")
        info[n] = {**{c: m[c] for c in ("metros", "bucle", "tope")}, "media": round(media, 5), "alto": round(alto, 4), "queda": queda(p)}
        print(n, "pendiente cuadrática", round(media, 5), "esperada", round(pendiente_media(2 * np.pi / m["larga"], 2 * np.pi / m["corta"]), 5),
              "altura típica", round(alto, 3), "m | fuera de tope", round(fuera * 100, 4), "%")
    (sal / "mar.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print("más finas que el mapa:", info["resto"])
