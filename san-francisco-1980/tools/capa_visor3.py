"""python tools/capa_visor3.py : JavaScript que guarda en window._IN los contornos municipales de hoy de los dos parques (jardines, caminos, fuentes, casetas)
y define _ins(dx, dy) para dibujarlos encima de la foto aérea con el desplazamiento medido. Solo salen datos nuestros; no se lee nada de la foto."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import geo

COLOR = {"Landscaped Areas": "#0f0", "Hardscaped Areas": "#fff", "Fountain": "#0ff", "Children's Play Area": "#fa0"}
sal = []
for p, g in geo.capa("instalaciones"):
    if "Polygon" not in g["type"]:
        continue
    for poli in geo.anillos(g):
        for a in poli:
            c = a.mean(0)
            if not (-300 < c[0] < -220 and -40 < c[1] < 70 or 310 < c[0] < 435 and -60 < c[1] < 60) or abs(geo.area(a)) < (6 if c[0] < 0 else 30):
                continue
            q = cv2.approxPolyDP(np.round(a * 10).astype(np.float32).reshape(-1, 1, 2), 5, True).reshape(-1, 2).astype(int)
            sal.append([COLOR.get(p.get("facility_name"), "#f0f"), q.ravel().tolist()])
print("window._IN=" + json.dumps(sal, separators=(",", ":")) + ";window._ins=(dx,dy)=>{if(window._bi)_bi.remove();window._bi=L.layerGroup().addTo(map);_IN.forEach(([c,v])=>{const r=[];"
      "for(let i=0;i<v.length;i+=2)r.push(_ll(v[i]/10+dx,v[i+1]/10+dy));r.push(r[0]);L.polyline(r,{color:c,weight:.8,interactive:false}).addTo(_bi)});return _IN.length};_IN.length+' contornos'")
print(len(sal), "contornos", file=sys.stderr)
