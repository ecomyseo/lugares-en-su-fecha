"""Catálogo de Objaverse (modelos de Sketchfab con licencia Creative Commons) para buscar piezas de la época.

    python tools/objaverse.py bajar                          índice completo -> D:/dev/verrazano-1980_dl/objaverse/indice.jsonl.gz
    python tools/objaverse.py buscar "palabra palabra|otra"  lista lo que casa en nombre, etiquetas o descripción
    python tools/objaverse.py traer uid [uid...]             baja los .glb y la ficha con autor y licencia

Solo se usan licencias que permiten adaptar (CC0, BY, BY-SA, BY-NC, BY-NC-SA); el juego no es comercial y acredita a cada autor."""
import gzip
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

DL = Path("D:/dev/verrazano-1980_dl/objaverse")
BASE = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"
CAB = {"User-Agent": "Mozilla/5.0"}
VALEN = {"by", "cc0", "by-sa", "by-nc", "by-nc-sa"}


def pide(ruta, intentos=5):
    for i in range(intentos):
        try:
            r = requests.get(BASE + ruta, headers=CAB, timeout=120)
            if r.status_code == 200:
                return r.content
        except requests.RequestException:
            pass
        time.sleep(2 + 3 * i)
    raise RuntimeError("no baja " + ruta)


def resumen(uid, d):
    fotos = (d.get("thumbnails") or {}).get("images") or []
    foto = min(fotos, key=lambda f: abs(f.get("width", 0) - 640))["url"] if fotos else ""
    return {"u": uid, "n": d.get("name") or "", "l": d.get("license") or "", "c": d.get("faceCount") or 0, "g": d.get("likeCount") or 0, "v": d.get("viewCount") or 0,
            "a": (d.get("user") or {}).get("displayName") or (d.get("user") or {}).get("username") or "", "e": [t.get("name", "") for t in d.get("tags") or []],
            "k": [t.get("name", "") for t in d.get("categories") or []], "d": (d.get("description") or "")[:400], "f": foto, "w": d.get("viewerUrl") or ""}


def bajar():
    DL.mkdir(parents=True, exist_ok=True)
    partes = DL / "partes"
    partes.mkdir(exist_ok=True)

    def una(i):
        sal = partes / f"{i:03d}.jsonl"
        if sal.exists():
            return
        datos = json.loads(gzip.decompress(pide(f"metadata/000-{i:03d}.json.gz")))
        tmp = sal.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            for u, d in datos.items():
                f.write(json.dumps(resumen(u, d), ensure_ascii=False) + "\n")
        tmp.replace(sal)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(una, range(160)))
    if not (DL / "rutas.json.gz").exists():
        (DL / "rutas.json.gz").write_bytes(pide("object-paths.json.gz"))
    with gzip.open(DL / "indice.jsonl.gz", "wt", encoding="utf-8", compresslevel=3) as f:
        for p in sorted(partes.glob("*.jsonl")):
            f.write(p.read_text(encoding="utf-8"))
    print("índice hecho", (DL / "indice.jsonl.gz").stat().st_size // 10**6, "MB")


def todos(palabras=None):
    """Fichas del índice; con palabras, solo las líneas que contienen alguna (mucho más rápido que leerlas todas)."""
    criba = re.compile("|".join(re.escape(x) for x in palabras), re.I) if palabras else None
    with gzip.open(DL / "indice.jsonl.gz", "rt", encoding="utf-8") as f:
        for linea in f:
            if criba is None or criba.search(linea):
                yield json.loads(linea)


def buscar(consulta, tope=60, donde="nel"):
    """Grupos separados por |; dentro de un grupo, todas las palabras."""
    grupos = [[re.compile(r"\b" + p, re.I) for p in g.split()] for g in consulta.split("|")]
    out = []
    for d in todos([g.split()[0] for g in consulta.split("|")]):
        if d["l"] not in VALEN:
            continue
        texto = d["n"] + " " + " ".join(d["e"]) + (" " + d["d"] if "d" in donde else "")
        if any(all(p.search(texto) for p in g) for g in grupos):
            out.append(d)
    out.sort(key=lambda d: -d["g"])
    return out[:tope]


def traer(uids):
    """uid completo o su principio."""
    fichas = {}
    with open(DL / "indice.tsv", encoding="utf-8") as f:
        for linea in f:
            if linea.startswith(tuple(uids)):
                c = linea.rstrip("\n").split("\t")
                fichas[c[0]] = {"u": c[0], "l": c[3], "n": c[4], "a": c[5]}
    rutas = json.loads(gzip.decompress((DL / "rutas.json.gz").read_bytes()))
    (DL / "glb").mkdir(exist_ok=True)

    def uno(u):
        sal = DL / "glb" / f"{u}.glb"
        if not sal.exists():
            sal.write_bytes(pide(rutas[u]))
        sal.with_suffix(".json").write_text(json.dumps(fichas[u], ensure_ascii=False, indent=1), encoding="utf-8")
        return f"{u} {sal.stat().st_size // 1000} kB | {fichas[u]['n']} | {fichas[u]['a']} | {fichas[u]['l']}"

    with ThreadPoolExecutor(6) as ex:
        for x in ex.map(uno, fichas):
            print(x)


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if sys.argv[1] == "bajar":
        bajar()
    elif sys.argv[1] == "buscar":
        for d in buscar(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60):
            print(d["u"], d["g"], f"{d['c'] // 1000}k", d["l"], "|", d["n"][:70], "|", d["a"][:24])
    elif sys.argv[1] == "traer":
        traer(sys.argv[2:])
