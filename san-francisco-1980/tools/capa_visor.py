"""Escribe el JavaScript que pinta los datos oficiales encima de un visor Leaflet (solo en pantalla, para comprobar el encaje).

    python -X utf8 tools/capa_visor.py [s0 s1]        -> imprime el guion (coordenadas en decímetros locales)
"""
import json
import sys

import cv2
import numpy as np

import geo

s0, s1 = (float(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (-140, 780)
# de metros locales a grados, con una transformación afín (error de centímetros en esta zona)
g = np.array([(x, y) for x in np.linspace(-600, 600, 9) for y in np.linspace(-300, 300, 9)])
lon, lat = geo.a_grados(g[:, 0], g[:, 1])
A = np.column_stack([np.ones(len(g)), g])
la, lo = (np.linalg.lstsq(A, v, rcond=None)[0] for v in (lat, lon))
error = np.abs(A @ la - lat).max() * 111000
polis = []
for p, geom in geo.capa("edificios"):
    for poli in geo.anillos(geom):
        a = poli[0]
        s, t = geo.a_calle(a[:, 0], a[:, 1])
        if s.max() < s0 or s.min() > s1 or np.abs(t).min() > 60 or abs(geo.area(a)) < 60:
            continue
        q = cv2.approxPolyDP(np.round(a * 10).astype(np.float32).reshape(-1, 1, 2), 9, True).reshape(-1, 2).astype(int)
        polis.append(q.ravel().tolist())
ejes = [[int(round(v * 10)) for v in np.ravel(np.column_stack(geo.de_calle([a, b], [0, 0])))] for a, b in ((-20, 730),)]
for s in (0, 146.5, 293.3, 365.2, 440.6, 581.5, 606.8, 717):
    ejes.append([int(round(v * 10)) for v in np.ravel(np.column_stack(geo.de_calle([s, s], [-60, 60])))])
js = ("window._A=[" + ",".join(f"{v:.10g}" for v in (*la, *lo)) + "];window._ll=(x,y)=>[_A[0]+_A[1]*x+_A[2]*y,_A[3]+_A[4]*x+_A[5]*y];"
      "window._xy=(la,lo)=>{const p=la-_A[0],q=lo-_A[3],d=_A[1]*_A[5]-_A[2]*_A[4];return [(p*_A[5]-q*_A[2])/d,(q*_A[1]-p*_A[4])/d]};"
      "const E=" + json.dumps(polis, separators=(",", ":")) + ",J=" + json.dumps(ejes, separators=(",", ":")) + ";"
      "const pts=v=>{const r=[];for(let i=0;i<v.length;i+=2)r.push(_ll(v[i]/10,v[i+1]/10));return r};"
      "if(window._b)_b.remove();window._b=L.layerGroup().addTo(map);"
      "E.forEach(v=>L.polygon(pts(v),{color:'#0ff',weight:1,fill:false,interactive:false}).addTo(_b));"
      "J.forEach(v=>L.polyline(pts(v),{color:'#ff0',weight:1,interactive:false}).addTo(_b));E.length+' edificios'")
print(js)
print(len(js), "caracteres; error de la afín", round(float(error), 3), "m", file=sys.stderr)
