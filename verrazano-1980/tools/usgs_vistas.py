"""Baja las vistas públicas (dominio público, USGS) de los fotogramas de 1976, 1984 y 1985 que cubren la zona.

El original en alta exige iniciar sesión en EarthExplorer; aquí solo se baja la vista previa abierta.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

SAL = Path("D:/dev/verrazano-1980_dl/usgs")
SAL.mkdir(parents=True, exist_ok=True)
F = {"1976_19": "aerial/5SRD/5SRD06031/5SRD06031_047", "1976_64": "aerial/5SRD/5SRD06031/5SRD06031_112",
     "1985_bn": "nhap/5KGY/5KGY05021/5KGY05021_120", "1985_ir": "nhap/5FWT/5FWT10011/5FWT10011_184",
     "1984_bn": "nhap/8KBL/8KBL03011/8KBL03011_029"}


def una(p):
    k, v = p
    out = []
    for base in ("browse", "thumbnail"):
        r = requests.get(f"https://ims.cr.usgs.gov/{base}/aircraft/phoenix/{v}.jpg", timeout=40,
                         headers={"User-Agent": "Mozilla/5.0 (map research)"})
        out.append(f"{k} {base} {r.status_code} {r.headers.get('content-type')} {len(r.content)}")
        if r.status_code == 200 and "image" in r.headers.get("content-type", ""):
            (SAL / f"{k}_{base}.jpg").write_bytes(r.content)
    return "\n".join(out)


with ThreadPoolExecutor(5) as ex:
    print("\n".join(ex.map(una, F.items())))
