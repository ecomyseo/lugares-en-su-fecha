"""Panorámicas hechas dentro del juego para los reflejos de carrocerías, lunas y ventanas -> datos/unreal/calle.hdr y campo.hdr.

    python tools/entorno.py            con el juego abierto en modo vivo (python tools/vivo.py abrir)
    python tools/entorno.py --solo-convertir

calle: el centro de una calle de casas, girada a ejes de calle (x hacia una acera, y a lo largo, z arriba).
campo: un sitio despejado, en ejes del mundo. Las lee tools/hlsl_vidrio.py; formato y sentido, los mismos que cielo.hdr."""
import json
import math
import sys
import time

import cv2
import numpy as np

import geo
import vivo

LADO = 768
DAT = geo.RAIZ / "datos" / "unreal"
# nombre: posición (m), altura del ojo, dirección de la calle (m, norte arriba) o None
SITIOS = {"calle": ("95 ST", 1.7), "campo": ((-268.0, 96.0), 1.6)}


def medio_de_calle(nombre):
    """Centro del tramo más largo de la calle y su dirección."""
    mejor = None
    for p, g in geo.capa("ejes"):
        if p.get("rw_type") != "1" or p.get("full_street_name") != nombre:
            continue
        for l in geo.lineas(g):
            l = np.asarray(l, float)
            L = float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum())
            if np.abs(l).max() < 640 and (mejor is None or L > mejor[0]):
                mejor = (L, (l[0] + l[-1]) / 2, (l[-1] - l[0]) / np.linalg.norm(l[-1] - l[0]))
    return mejor[1], mejor[2]


def capturar():
    pasos = []
    for n, (sitio, h) in SITIOS.items():
        x, y = medio_de_calle(sitio)[0] if isinstance(sitio, str) else sitio
        pasos += [{"tipo": "camara", "pos": [float(x), float(y)], "base": "terreno", "altura": h, "mira": [float(x) + 10, float(y), 20.0], "fov": 75, "s": 3.0, "foto": "ent_" + n},
                  {"tipo": "entorno", "lado": LADO, "nombre": n, "s": 1.0}]
        (vivo.SAL / f"{n}.bin").unlink(missing_ok=True)
    antes = len(vivo.lineas())
    tmp = vivo.SAL / "orden.tmp"
    tmp.write_text(json.dumps({"pasos": pasos}), encoding="utf-8")
    tmp.replace(vivo.SAL / "orden.json")
    vivo.esperar(lambda: all((vivo.SAL / f"{n}.bin").exists() for n in SITIOS), 120)
    time.sleep(1.5)
    print(*[x[:200] for x in vivo.lineas()[antes:] if "entorno" in x], sep="\n")


def base(giro, cabeceo):
    """Ejes delante, derecha y arriba de una cámara de Unreal."""
    a, b = math.radians(giro), math.radians(cabeceo)
    F = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
    R = np.array([-math.sin(a), math.cos(a), 0.0])
    U = np.array([-math.cos(a) * math.sin(b), -math.sin(a) * math.sin(b), math.cos(b)])
    return F, R, U


CARAS = [base(0, 0), base(90, 0), base(180, 0), base(270, 0), base(0, 90), base(0, -90)]


def panorama(n, alto=1024):
    d = np.frombuffer((vivo.SAL / f"{n}.bin").read_bytes(), np.float16).reshape(6, LADO, LADO, 4)[..., :3].astype(np.float32)
    d = np.nan_to_num(np.clip(d, 0, 6e4))
    v, u = np.meshgrid((np.arange(alto) + 0.5) / alto, (np.arange(alto * 2) + 0.5) / (alto * 2), indexing="ij")
    az, el = (u - 0.5) * 2 * np.pi, (0.5 - v) * np.pi
    D = np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], -1)      # como cielo.hdr: az = atan2(X, -Y)
    sitio = SITIOS[n][0]
    if isinstance(sitio, str):                                      # de ejes de calle a ejes del mundo de Unreal (y al sur)
        t = medio_de_calle(sitio)[1] * [1, -1]
        a = np.array([-t[1], t[0]])
        D = np.stack([D[..., 0] * a[0] + D[..., 1] * t[0], D[..., 0] * a[1] + D[..., 1] * t[1], D[..., 2]], -1)
    f = np.stack([D @ c[0] for c in CARAS], -1)
    cual = f.argmax(-1)
    im = np.zeros(D.shape, np.float32)
    for k, (F, R, U) in enumerate(CARAS):
        m = cual == k
        z = np.where(m, D @ F, 1.0)
        x, y = ((D @ R) / z + 1) / 2 * LADO - 0.5, (1 - (D @ U) / z) / 2 * LADO - 0.5
        im[m] = cv2.remap(d[k], x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[m]
    return im


def main():
    if "--solo-convertir" not in sys.argv:
        capturar()
    vista = []
    for n in SITIOS:
        im = panorama(n)
        cv2.imwrite(str(DAT / f"{n}.hdr"), im[..., ::-1])
        g = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        print(n, im.shape, "luminancia media %.3f, cielo %.3f, suelo %.3f, máxima %.1f" % (g.mean(), g[:200].mean(), g[-300:].mean(), g.max()))
        t = im / max(float(np.percentile(g, 85)), 1e-6) * 0.6
        t = np.clip(t / (1 + t * 0.35), 0, 1) ** (1 / 2.2)
        vista.append((t[..., ::-1] * 255).astype(np.uint8))
    cv2.imwrite(str(geo.RAIZ / "renders" / "entorno.jpg"), np.vstack(vista), [1, 88])


if __name__ == "__main__":
    main()
