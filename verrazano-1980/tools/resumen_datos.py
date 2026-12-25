"""Qué hay en cada capa bajada: recuento, campos y reparto de los que deciden la época (año de construcción, tipo)."""
import collections
import json
from pathlib import Path

D = Path("D:/dev/verrazano-1980_dl")
for f in sorted(D.glob("*.geojson")):
    d = json.loads(f.read_text(encoding="utf-8"))["features"]
    tipos = collections.Counter((x["geometry"] or {}).get("type") for x in d)
    print(f"\n{f.stem}: {len(d)} {dict(tipos)}")
    if d:
        print("  ", {k: str(v)[:22] for k, v in list(d[0]["properties"].items())[:18]})
e = json.loads((D / "edificios.geojson").read_text(encoding="utf-8"))["features"]
campo = next(k for k in e[0]["properties"] if "yr" in k.lower() or "year" in k.lower())
a = [int(float(x["properties"].get(campo) or 0)) for x in e]
print("\nedificios por década", sorted(collections.Counter((v // 10 * 10) for v in a).items()))
print("posteriores a 1980:", sum(v > 1980 for v in a), "sin fecha:", sum(v == 0 for v in a))
p = json.loads((D / "pluto.json").read_text(encoding="utf-8"))
print("\nPLUTO", len(p), sorted(p[0])[:90])
print(collections.Counter(x.get("bldgclass", "?")[0] for x in p).most_common(20))
print("lotes con edificio posterior a 1980:", sum(int(float(x.get("yearbuilt", 0) or 0)) > 1980 for x in p))
for n in ("arboles1995", "arboles2015"):
    t = json.loads((D / f"{n}.json").read_text(encoding="utf-8"))
    print("\n", n, len(t), {k: str(v)[:20] for k, v in list(t[0].items())[:30]})
