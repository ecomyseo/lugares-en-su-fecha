"""Ajustes documentados después de regenerar los árboles y el suelo de Houston.

Se conservan los árboles de la orilla y las marcas de liquidámbares. El suelo a
25 cm permite corregir lo que no vio la rejilla de 1 m del generador. La bandera
de Z7-04 es una convención del juego, el green sí se distingue en la aérea.
"""
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True

def aparcamiento(raiz,leer,cota,suelo,libre,troncos):
    """Centros leídos en la aérea de febrero de 1983 y comprobados sobre el asfalto real del juego."""
    sys.path.insert(0,str(raiz/"salida/vehiculos"))
    import coches
    import obstaculos as ob
    ficha=leer("salida/vehiculos/instancias.json")
    huellas=leer("salida/vehiculos/huellas.json")
    inst=ficha["instancias"]
    colores=ficha["colores"]
    tonos={}
    for n,L in inst.items():
        anteriores=[e for e in huellas if e["malla"]==n]
        for q,p,rgb in zip(L,anteriores,colores[n],strict=True):
            if math.dist(q[:2],[p["x"],p["y"]])>.001:
                raise ValueError(f"El orden de vehículos de {n} no coincide con sus huellas")
            tonos[p["color"]]=rgb
    plazas=leer("datos/revision/parcelas/ajustes_houston_1981.json")["plazas"]
    existentes=[e for e in huellas if e["zona"]=="Z8a-04"]
    if existentes:
        if len(existentes)!=len(plazas):
            raise ValueError("Aparcamiento Z8a-04 parcialmente montado")
        return ficha,huellas
    for x,y,giro,n,color in plazas:
        d=coches.M[n]
        p=ob.rect(x,y,giro,d["L"]+.15,d["W"]+.22)
        if not (suelo(x,y)=="asfalto" and libre(x,y) and troncos.query((x,y))[0]>3.5):
            raise ValueError(f"Revisar el firme o los obstáculos de Z8a-04 en {x}, {y}")
        if any(ob.se_pisan(p,np.array(e["poli"])) for e in huellas if math.dist((x,y),(e["x"],e["y"]))<10):
            raise ValueError(f"Dos coches de Z8a-04 se pisan en {x}, {y}")
        inst[n].append([x,y,round(cota(x,y),4),giro,1.])
        colores[n].append(tonos[color])
        huellas.append(dict(zona="Z8a-04",tipo=n,color=color,x=x,y=y,giro=giro,ortofoto=[x,y],poli=p.round(3).tolist(),malla=n))
    return ficha,huellas

def ajustes(raiz,previas=None):
    sys.path.insert(0,str(raiz / "tools"))
    from cota import cota
    def leer(n):
        f=previas/n if previas and (previas/n).exists() else raiz/n
        return json.loads(f.read_text(encoding="utf-8"))
    with np.load(raiz/"datos/suelo/tipos.npz") as ds:
        t, nombres = ds["t"], ds["nombres"].tolist()
        x0,y1,paso = float(ds["x0"]),float(ds["y1"]),float(ds["res"])
    def suelo(x,y):
        i,j = math.floor((y1-y)/paso),math.floor((x-x0)/paso)
        return nombres[t[i,j]] if 0<=i<t.shape[0] and 0<=j<t.shape[1] else None
    def dentro(x,y,predicado,radio):
        return all(predicado(suelo(x+u,y+v)) for u in (-radio,0,radio) for v in (-radio,0,radio))
    def candidatos(x,y,radio):
        k=math.ceil(radio/paso)
        for _,u,v in sorted((i*i+j*j,i,j) for i in range(-k,k+1) for j in range(-k,k+1) if i*i+j*j <= k*k):
            yield round(x+paso*u,2),round(y+paso*v,2)

    entorno = leer("salida/entorno/instancias.json")
    banderas = entorno["instancias"]["golf_bandera"]
    if not any(math.dist(q[:2],(292,-868))<12 for q in banderas):
        if suelo(292,-868)!="green":
            raise ValueError("No se encuentra el green Z7-04 en el plano")
        banderas.append([292.,-868.,round(cota(292,-868),4),20.,1.])
    for q in banderas:
        if q[:2]!=[229.,-1070.] or suelo(*q[:2])=="green":
            continue
        # Buscar solo dentro de la misma parcela, lejos del borde del búnker.
        pol = next(e["poligono_local"] for e in leer("datos/inventario.json")["elementos"] if e["id"]=="golf_green_12")
        p = np.array(pol,np.float32)
        x,y = next((x,y) for x,y in candidatos(*q[:2],12) if cv2.pointPolygonTest(p,(x,y),True)>1 and dentro(x,y,lambda n:n=="green",1))
        q[:3]=[x,y,round(cota(x,y),4)]
    if not all(suelo(*q[:2])=="green" for q in banderas):
        raise ValueError("Revisar las banderas del golf sobre el nuevo firme")

    arboles=leer("salida/arboles/instancias.json")
    taxones=leer("salida/arboles/especies.json")
    por_xy = {(f["modelo"],f["x"],f["y"]):f for f in taxones}
    registro=leer("datos/revision/arboles_apartados.json")
    prohibidos={(e["arbol"],e["x"],e["y"]):e["edificio"] for e in leer("datos/revision/arboles_que_estorban.json")["edificios"]}
    lg=np.array(leer("salida/lago/orilla.json")["contorno_lago"],np.float32)[:,:2].copy()
    marcas=cKDTree([(a["x"],a["y"]) for a in leer("datos/liquidambar.json")["marcas"]])
    inst=arboles["instancias"]
    puntos=leer("datos/arboles_diferencias_1981.json")["puntos"]
    plaza={(x,y) for x,y,r in puntos["Z4-01"] if (x,y)!=(26,-618)}
    troncos=cKDTree([q[:2] for n,L in inst.items() if not n.startswith(("mata","seto")) for q in L])
    via=cKDTree(np.array(leer("salida/tren/recorrido.json")["puntos"])[:,:2])
    movidos=[]
    huellas=[]
    for pieza in ("vehiculos","mobiliario","gente"):
        huellas.extend(np.array(q["poli"],np.float32) for q in leer("salida/"+pieza+"/huellas.json"))
    centros=cKDTree([p.mean(0) for p in huellas])
    def libre(x,y):
        return (via.query((x,y))[0]>2.5 and all(cv2.pointPolygonTest(huellas[j],(x,y),True)<-.65 for j in centros.query_ball_point((x,y),10)))
    def vegetal(n):
        return n in ("cesped","pradera","bosque")
    for n,L in inst.items():
        if n.startswith(("mata","seto")):
            continue
        for q in L[:]:
            x,y=q[:2]
            obra=prohibidos.get((n,x,y))
            if (x,y) in plaza and suelo(x,y)=="plaza":
                continue
            if not obra and suelo(x,y) not in ("asfalto","edificio","agua","canal","senda","hormigon","plaza","green","arena"):
                continue
            if cv2.pointPolygonTest(lg,(x,y),True)>-28 or marcas.query((x,y))[0]<2:
                continue
            ficha=por_xy.get((n,round(x,1),round(y,1)))
            if not ficha:
                raise ValueError(f"Tronco sin ficha de especie en {n}, {x}, {y}")
            dato={"malla":n,"x":x,"y":y,"por":obra or suelo(x,y)}
            if obra:
                L.remove(q)
                taxones.remove(ficha)
                registro["quitados"].append(dato)
                continue
            def cabe(u,v):
                return (dentro(u,v,vegetal,.35) and libre(u,v)
                        and len(troncos.query_ball_point((u,v),1.5))<=int(math.dist((u,v),(x,y))<=1.5)
                        and all(math.dist((u,v),p)>1.5 for p in movidos))
            sitio=next(((u,v) for u,v in candidatos(x,y,3) if cabe(u,v)),None)
            if sitio is None:
                raise ValueError(f"Sin suelo libre cerca de {n} en {x}, {y}")
            u,v=sitio
            movidos.append(sitio)
            q[:3]=[u,v,round(cota(u,v)-.04,2)]
            ficha.update(x=round(u,1),y=round(v,1))
            registro["apartados"].append(dato|{"a":[u,v]})
    meta=leer("salida/arboles/_trabajo/meta.json")
    for zona in ("Z3-09","Z4-01"):
        for i,(x,y,r) in enumerate(puntos[zona]):
            if (x,y) not in plaza and (x,y)!=(-367,-435):
                continue
            if troncos.query((x,y))[0]<=r or not libre(x,y):
                continue
            if not (vegetal(suelo(x,y)) or ((x,y) in plaza and suelo(x,y)=="plaza")):
                continue
            n=("vivo_a","vivo_b","vivo_c")[i%3]
            e=round(r/meta[n]["radio"],3)
            inst[n].append([x,y,round(cota(x,y)-.04,2),(i*137)%360,e])
            taxones.append(dict(x=x,y=y,alto_m=round(meta[n]["alto"]*e,1),especie="Sin determinar",modelo=n,
                               prueba=zona+" en la aérea de 1983. Porte aproximado, especie sin confirmar."))
    vehiculos,huellas_coches=aparcamiento(raiz,leer,cota,suelo,libre,troncos)
    return {"salida/vehiculos/instancias.json":vehiculos,"salida/vehiculos/huellas.json":huellas_coches,
            "salida/arboles/instancias.json":arboles,"salida/arboles/especies.json":taxones,
            "datos/revision/arboles_apartados.json":registro,"salida/entorno/instancias.json":entorno}

def serializar(n,datos):
    return json.dumps(datos,ensure_ascii=False,indent=1 if n.startswith("salida/entorno/") else None).encode("utf-8")

if __name__=="__main__":
    for n,datos in ajustes(R).items():
        f=R/n
        antes=f.read_bytes()
        nuevo=serializar(n,datos)
        if b"\r\n" in antes:
            nuevo=nuevo.replace(b"\n",b"\r\n")
        if antes!=nuevo:
            temporal=f.with_suffix(".ajuste.tmp")
            temporal.write_bytes(nuevo)
            temporal.replace(f)
            print(n,len(antes),"->",len(nuevo),"bytes")
