"""python -X utf8 _osm.py <regex sobre 'k=v ...'>  : elementos de OSM en metros locales. huellas.py usa huella()."""
import json
import re
import sys

import numpy as np

sys.path.insert(0, r"D:/dev/central-park-1981/tools")
import geo  # noqa: E402

D = json.load(open(r"D:/dev/central-park-1981_dl/osm.json", encoding="utf-8"))
NOD = D["nodos"]


def local(ll):
    a = np.array(ll, float)
    x, y = geo.a_local(a[:, 0], a[:, 1])
    return np.column_stack([np.atleast_1d(x), np.atleast_1d(y)])


def elementos(patron):
    pat = re.compile(patron, re.I)
    for e in D["vias"] + D["puntos"]:
        s = " ".join(f"{k}={v}" for k, v in e["tags"].items())
        if not pat.search(s):
            continue
        if "lon" in e:
            yield e["id"], s, local([(e["lon"], e["lat"])])
        else:
            ids = e.get("nodos") or []
            ll = [NOD[str(i)] for i in ids if str(i) in NOD]
            if ll:
                yield e["id"], s, local(ll)


if __name__ == "__main__":
    for i, s, p in elementos(sys.argv[1]):
        c = p.mean(0)
        print(i, s[:90], "|", len(p), "c=(%.0f,%.0f) %.0fx%.0f" % (c[0], c[1], *np.ptp(p, axis=0)))
