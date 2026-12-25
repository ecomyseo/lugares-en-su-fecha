"""Compila con dxc los nodos HLSL de materiales_hlsl.py antes de abrir Unreal (allí tarda minutos). Uso: python tools/probar_hlsl.py"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import hlsl_vidrio as VI
import materiales_hlsl as H

DXC = Path("C:/Program Files (x86)/Windows Kits/10/bin/10.0.26100.0/x64/dxc.exe")
F1, F2, F3, F4, T, TC, TA = "float", "float2", "float3", "float4", "tex", "cubo", "capas"
CLASE = {T: "Texture2D", TC: "TextureCube", TA: "Texture2DArray"}
NODOS = {
    "OCLUSION": (F1, dict(Zo=T, p=F3, n=F3, minimo=F1), {}),
    "VARIACION": (F3, dict(Gr=T, p=F3, cuanto=F1), {}),
    "SUELO": (F3, dict(uv=F2, p=F3, Aa=T, An=T, Ar=T, Ba=T, Bn=T, Br=T, Gr=T, Zo=T, Ho=T, Hn=T, ea=F1, eb=F1, me=F1, grietas=F1, hojas=F1,
                       hojarasca=F1, macro=F1, losas=F1, fuerza=F1, pinta=F1, marea=F1, sombra=F3, cara=F3), dict(Normal=F3, Rug=F1)),
    "DETALLE": (F3, dict(uv=F2, p=F3, n=F3, Aa=T, Ba=T, Gr=T, Ta=T, Tn=T, roce=F1), dict(Normal=F3, Rug=F1)),
    "DETALLE_CERCA": (F1, dict(p=F3, n=F3, De=T, Dn=T, metros=F1, fuerza=F1), dict(Normal=F3)),
    "SOMBRA": (F1, dict(p=F3, ojo=F3, Mapa=T, Centro=F4, Derecha=F4, Arriba=F4, Rayo=F4, Medidas=F4, Paso=F4), {}),
    "HIERBA": (F3, dict(p=F3, v=F4, Gr=T, Zo=T), {}),
    "HIERBA_MUEVE": (F3, dict(p=F3, ojo=F3, v=F4, t=F1, limite=F1), {}),
    "AGUA": (F3, dict(p=F3, v=F3, t=F1, Oa=TA, Ob=TA, Gr=T, Ci=TC, haciaSol=F3, luzSol=F3, fondo=F3, fuerza=F1), {}),
    "FINO_GROSOR": (F3, dict(p=F3, ojo=F3, n=F3, fov=F2, tam=F2, radio=F1), {}),
    "HILO_GROSOR": (F3, dict(p=F3, ojo=F3, n=F3, fov=F2, tam=F2, radio=F1), {}),
    "HILO": (F1, dict(p=F3, ojo=F3, fov=F2, tam=F2, radio=F1, n=F3, base=F3, Ci=TC, haciaSol=F3, luzSol=F3), dict(Luz=F3)),
    "VELO": (F1, dict(n=F3, a=F1, base=F3, Ci=TC, haciaSol=F3, luzSol=F3), dict(Luz=F3)),
    "HOJA_CANTO": (F1, dict(p=F3, v=F3, a=F1, pixel=F2), {}),
    "RECORTE": (F1, dict(a=F1, pixel=F2), {}),
    "CONTACTO": (F1, dict(p=F3, ojo=F3, uv=F2, escena=F1, prof=F1, fuerza=F1), {}),
    "COCHE": (F3, dict(p=F3, n=F3, v=F3, eje=F3, l=F3, tex=F4, dato=F3, color=F3, tono=F3, conTono=F1, atlas=F1, metalFijo=F1, rugFija=F1, mate=F1, suerte=F1,
                       placa=F1, uv=F2, Ci=TC, Cp=TC, Zo=T, Gr=T, Ma=T), dict(Reflejo=F3, Metal=F1, Rug=F1, Ao=F1)),
    "CRISTAL": (F1, dict(p=F3, n=F3, v=F3, eje=F3, l=F3, suerte=F1, Ci=TC, Cp=TC, Zo=T, Gr=T), dict(Reflejo=F3)),
    "RUEDA": (F3, dict(l=F3, cubo=F3, giro=F1), {}),
    "LUNA": (F3, dict(p=F3, n=F3, v=F3, ojo=F3, eje=F3, l=F3, d=F3, cab=F4, medio=F1, suerte=F1, Ci=TC, Cp=TC, Zo=T), dict(Reflejo=F3)),
    "VENTANA": (F3, dict(p=F3, n=F3, v=F3, uv=F2, base=F3, rug=F1, Ci=TC, Cp=TC, Zo=T), dict(Reflejo=F3, Brillo=F1, Rug=F1)),
}
CABEZA = """
struct Vista { uint StateFrameIndexMod8; };
static const Vista ResolvedView = { 3 };
float4 UnpackNormalMap(float4 t) { float2 n = t.rg * 2 - 1; return float4(n, sqrt(saturate(1 - dot(n, n))), 1); }
"""
mal = 0
with tempfile.TemporaryDirectory() as d:
    for nombre, (sal, ent, otras) in NODOS.items():
        texturas = [k for k, v in ent.items() if v in CLASE]
        decl = "".join(f"{CLASE[ent[k]]} g_{k} : register(t{i}); SamplerState g_{k}S : register(s{i});\n" for i, k in enumerate(texturas))
        params = ", ".join([f"{CLASE[v]} {k}, SamplerState {k}Sampler" if v in CLASE else f"{v} {k}" for k, v in ent.items()]
                           + [f"inout {v} {k}" for k, v in otras.items()])
        num = [(k, v) for k, v in ent.items() if v not in CLASE]
        pasa = ", ".join([f"g_{k}, g_{k}S" if v in CLASE else f"i.{k}_" for k, v in ent.items()] + [f"o_{k}" for k in otras])
        campos = " ".join(f"{v} {k}_ : TEXCOORD{i};" for i, (k, v) in enumerate(num))
        locales = " ".join(f"{v} o_{k} = 0;" for k, v in otras.items())
        suma = " + ".join([f"(float4)0 + o_{k}{'.xyzx' if v == F3 else ''}" for k, v in otras.items()] or ["0"])
        fin = {"float": "r.xxxx", "float2": "r.xyxy", "float3": "r.xyzx"}[sal]
        f = Path(d) / f"{nombre}.hlsl"
        f.write_text(f"{CABEZA}{decl}\n{sal} Nodo({params}) {{\n{(getattr(H, nombre, None) or getattr(VI, nombre)).strip()}\n}}\nstruct E {{ {campos} }};\n"
                     f"float4 main(E i) : SV_Target {{ {locales} {sal} r = Nodo({pasa}); return {fin} + {suma}; }}\n", encoding="utf-8")
        r = subprocess.run([str(DXC), "-T", "ps_6_0", "-E", "main", str(f), "-Fc", str(Path(d) / "s.txt")], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        texto = (r.stdout + r.stderr).strip()
        # el juego usa SM5, que Unreal compila con fxc: es más estricto que dxc
        r5 = subprocess.run([str(DXC.with_name("fxc.exe")), "/nologo", "/T", "ps_5_0", "/E", "main", "/O1", str(f), "/Fc", str(Path(d) / "s5.txt")],
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r5.returncode:
            r, texto = r5, "fxc: " + (r5.stdout + r5.stderr).strip()
        if r.returncode:
            mal += 1
            print(f"{nombre}: ERROR\n{texto[:1500]}")
        else:
            asm = (Path(d) / "s.txt").read_text(encoding="utf-8", errors="ignore")
            n5 = re.search(r"Approximately (\d+) instruction", (Path(d) / "s5.txt").read_text(encoding="utf-8", errors="ignore"))
            print(f"{nombre}: bien, {asm.count('sample')} lecturas, {n5.group(1) if n5 else '¿?'} instrucciones SM5", ("| " + texto[:300]) if texto else "")
sys.exit(mal)
