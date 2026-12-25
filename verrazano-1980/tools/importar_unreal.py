"""Importa las piezas de salida/<pieza>/ y monta el nivel /Game/Verrazano/Mapa.

    python tools/importar_unreal.py [--todo] [--solo=suelo,puente]      (abre Unreal en modo comando y ejecuta este mismo fichero)

Incremental: solo se reimportan las mallas y texturas cuya huella ha cambiado (--todo lo rehace todo).
Las piezas apuntadas en datos/unreal/congeladas.json se colocan con las mallas y texturas que ya están dentro, aunque en salida/ haya otras.
El registro queda en renders/importar.log y el resumen en renders/importar.txt.
"""
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

RAIZ = Path("D:/dev/verrazano-1980")
PROYECTO = RAIZ / "unreal" / "Verrazano1980.uproject"
MOTOR = Path("D:/Epic Games/UE_5.8")

try:
    import unreal
except ImportError:                      # ---------- desde Python del sistema: lanzar el comando
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")       # con la salida a un fichero, una letra rara del registro cortaba el guion al final
    (RAIZ / "renders").mkdir(exist_ok=True)
    registro = RAIZ / "renders" / "importar.log"
    raras = [a for a in sys.argv[1:] if a != "--todo" and not a.startswith("--solo=")]
    if raras:
        sys.exit(f"opción desconocida: {' '.join(raras)}\n\n{__doc__}")
    solo = next((a[7:] for a in sys.argv if a.startswith("--solo=")), "")
    entorno = dict(os.environ, VERRAZANO_TODO="1" if "--todo" in sys.argv else "", VERRAZANO_SOLO=solo)
    # el mapa anterior se aparta antes de abrir el motor (borrarlo desde dentro, con todo cargado, a veces no lo quita) y vuelve si algo falla
    mapa, previo = PROYECTO.parent / "Content/Verrazano/Mapa.umap", RAIZ / "renders" / "Mapa_anterior.umap"
    if mapa.exists():
        try:
            os.replace(mapa, previo)
        except PermissionError:
            sys.exit("el mapa está en uso: cierra el juego (python tools/vivo.py cerrar) y repite")
    with open(registro, "w", encoding="utf-8") as f:
        r = subprocess.run([str(MOTOR / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(PROYECTO), "-run=pythonscript",
                            f"-script={Path(__file__).resolve().as_posix()}", "-unattended", "-nosplash", "-stdout",
                            "-FullStdOutLogOutput"], stdin=subprocess.DEVNULL, stdout=f, stderr=f, env=entorno,
                           creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)            # que el equipo siga respondiendo
    lineas = registro.read_text(encoding="utf-8", errors="ignore").splitlines()
    hecho = any("VERRAZANO MAPA GUARDADO" in x for x in lineas) and mapa.exists()
    if not hecho and previo.exists():
        os.replace(previo, mapa)
        print("la carga ha fallado: se ha repuesto el mapa anterior")
    for x in lineas:
        if "VERRAZANO" in x or "LogPython: Error" in x or "Failed to compile Material" in x:
            print(x[x.find("Log"):][:300])
    print(f"salida del motor: {r.returncode} | mapa {'guardado' if hecho else 'NO guardado'} | registro {registro}")
    sys.exit(0 if hecho else 1)

# ====================================================================== dentro de Unreal
sys.path.insert(0, str(RAIZ / "tools"))
import importlib

import hlsl_vidrio as VIDRIO
import materiales_hlsl as HLSL

importlib.reload(HLSL)
importlib.reload(VIDRIO)
VERSION = "4"                            # cambiarla obliga a rehacer mallas y texturas
_YO = (RAIZ / "tools" / "importar_unreal.py").read_text(encoding="utf-8")
# los materiales maestros se rehacen solos cuando cambia su código
VERSION_MAT = hashlib.sha1((_YO[_YO.index("def maestros"):_YO.index("INSTANCIAS_MAT =")] + Path(HLSL.__file__).read_text(encoding="utf-8")
                            + Path(VIDRIO.__file__).read_text(encoding="utf-8")
                            + _YO[_YO.index("def material("):_YO.index("def unir(")]).encode()).hexdigest()[:12]
SALIDA = RAIZ / "salida"
DATOS = RAIZ / "datos" / "unreal"
JUEGO = "/Game/Verrazano"
# luz: unidades relativas a la foto del cielo (1 = luminancia mediana). Sol directo a 17° de altura: unas 14 veces esa luminancia en lux.
LUZ = {"sol": 14.0, "temperatura": 5000.0, "cielo": 1.0, "rebote": (0.30, 0.27, 0.225), "exposicion": -1.35, "bruma": 0.0007}
SOL_COLOR = (1.20, 0.95, 0.70)           # el color que da Unreal a 5.000 K, para el destello del agua
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ASSETS = unreal.AssetToolsHelpers.get_asset_tools()
RESUMEN = []


def decir(*t):
    linea = " ".join(str(x) for x in t)
    RESUMEN.append(linea)
    unreal.log_warning("VERRAZANO " + linea)


def huella(*ficheros):
    h = hashlib.sha1(VERSION.encode())
    for f in ficheros:
        h.update(Path(f).read_bytes())
    return h.hexdigest()


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8-sig"))


REGISTRO = DATOS / "importado.json"


def preparar():
    python = shutil.which("python")
    if not python:
        decir("AVISO sin python del sistema: ejecuta antes tools/preparar_datos.py")
        return
    entorno = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
    r = subprocess.run([python, str(RAIZ / "tools" / "preparar_datos.py")], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=entorno)
    for x in (r.stdout + r.stderr).splitlines():
        decir("datos:", x)


# ------------------------------------------------------------------ texturas
def textura(fichero, carpeta, clase="color"):
    """clase: color (sRGB), dato (lineal), normal, hoja (color con recorte), capa (color con dato en el alfa), mascara, zona, interfaz."""
    fichero = Path(fichero)
    nombre = re.sub(r"\W", "_", fichero.stem) + ("_l" if clase == "dato" else "")
    ruta = f"{carpeta}/{nombre}"
    h = huella(fichero) + clase
    if REG.get(ruta) == h and EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = str(fichero), carpeta, nombre
    t.automated = t.replace_existing = True
    t.save = False
    ASSETS.import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if not isinstance(tex, unreal.Texture2D):
        decir("ERROR no se pudo importar la textura", fichero)
        return None
    if clase == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", True)       # Blender escribe normales de convención OpenGL
    elif clase == "dato":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", False)
    elif clase == "hoja":
        # que las copas no adelgacen al alejarse
        try:
            tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            tex.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, 0.4))
        except Exception as e:
            decir("AVISO cobertura de alfa:", e)
    elif clase == "mascara":                                      # cuatro datos independientes por píxel
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("srgb", False)
    elif clase == "zona":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("never_stream", True)
    elif clase == "interfaz":
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(tex)
    REG[ruta] = h
    return tex


def pila(nombre, carpeta):
    """Oleaje animado (tools/olas.py): 64 capas de 512 x 512 en una sola textura."""
    f = DATOS / f"{nombre}.bin"
    ruta = f"{carpeta}/{nombre}"
    h = huella(f) + "pila"
    if REG.get(ruta) == h and EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    m = leer(DATOS / "mar.json")
    tex = unreal.VHerramientas.pila(str(f), ruta, m["lado"], m["capas"])
    if not isinstance(tex, unreal.Texture2DArray):
        decir("ERROR no se pudo apilar", f)
        return None
    EAL.save_loaded_asset(tex)
    REG[ruta] = h
    return tex


def cubo(fichero, carpeta, lado=2048):
    """Foto panorámica .hdr como cubo de cielo."""
    fichero = Path(fichero)
    ruta = f"{carpeta}/{fichero.stem}"
    h = huella(fichero) + str(lado)
    if REG.get(ruta) == h and EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = str(fichero), carpeta, fichero.stem
    t.automated = t.replace_existing = True
    t.save = False
    ASSETS.import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if not isinstance(tex, unreal.TextureCube):
        decir("ERROR el cielo no se importó como cubo:", type(tex).__name__)
        return None
    tex.set_editor_property("max_texture_size", lado)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_HDR_COMPRESSED)
    tex.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(tex)
    REG[ruta] = h
    return tex


# ------------------------------------------------------------------ materiales maestros
def material(nombre, construir, **propiedades):
    ruta = f"{JUEGO}/Mat/{nombre}"
    if REG.get(ruta) == VERSION_MAT and EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    existe = EAL.does_asset_exist(ruta)
    m = EAL.load_asset(ruta) if existe else ASSETS.create_asset(nombre, f"{JUEGO}/Mat", unreal.Material, unreal.MaterialFactoryNew())
    if existe:
        MEL.delete_all_material_expressions(m)
    for k, v in propiedades.items():
        m.set_editor_property(k, v)

    def nodo(clase, **props):
        nodo.y += 130
        n = MEL.create_material_expression(m, clase, -900, nodo.y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n
    nodo.y = -600

    construir(nodo)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    REG[ruta] = VERSION_MAT
    return m


def unir(a, b, entrada, salida=""):
    if not MEL.connect_material_expressions(a, salida, b, entrada):
        decir("ERROR conexión de material", a.get_name(), salida, "->", b.get_name(), entrada)


def al_canal(n, propiedad, salida=""):
    if not MEL.connect_material_property(n, salida, getattr(unreal.MaterialProperty, propiedad)):
        decir("ERROR canal de material", n.get_name(), propiedad)


def por(nodo, a, b, sa="", sb=""):
    m = nodo(unreal.MaterialExpressionMultiply)
    unir(a, m, "A", sa)
    unir(b, m, "B", sb)
    return m


FL1, FL2, FL3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3))


def codigo(nodo, texto, salida, entradas, otras=()):
    """Nodo HLSL. entradas: [(nombre, nodo, salida)]; otras: salidas de más [(nombre, tipo)]."""
    lista = []
    for n, _, _ in entradas:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        lista.append(ci)
    extra = []
    for n, tipo in otras:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", tipo)
        extra.append(co)
    c = nodo(unreal.MaterialExpressionCustom, code=texto.strip(), output_type=salida, inputs=lista, additional_outputs=extra)
    for n, origen, s in entradas:
        unir(origen, c, n, s)
    return c


def maestros():
    propias = f"{JUEGO}/Tex"
    blanco = textura(DATOS / "blanco.png", propias)
    blanco_l = textura(DATOS / "blanco.png", propias, "dato")
    plana = textura(DATOS / "plana_n.png", propias, "normal")
    olas = pila("mar_a", propias), pila("mar_b", propias)
    zona = textura(DATOS / "zona.png", propias, "zona")
    ST = SALIDA / "suelo" / "tex"
    ruidos = textura(ST / "grietas.png", propias, "mascara")
    foto = cubo(DATOS / "cielo.hdr", propias)
    S = unreal.MaterialSamplerType
    T2D = unreal.MaterialExpressionTextureSampleParameter2D
    TOB = unreal.MaterialExpressionTextureObjectParameter
    V3 = unreal.MaterialExpressionVectorParameter
    ES = unreal.MaterialExpressionScalarParameter
    INT = unreal.MaterialExpressionStaticSwitchParameter
    LIN, COL, NOR = S.SAMPLERTYPE_LINEAR_COLOR, S.SAMPLERTYPE_COLOR, S.SAMPLERTYPE_NORMAL
    POS, CARA = unreal.MaterialExpressionWorldPosition, unreal.MaterialExpressionVertexNormalWS

    def objeto(nodo, nombre, tex, tipo):
        return nodo(TOB, parameter_name=nombre, texture=tex, sampler_type=tipo)

    def oclusion(nodo, minimo):
        return codigo(nodo, HLSL.OCLUSION, FL1, [("Zo", objeto(nodo, "Zona", zona, LIN), ""), ("p", nodo(POS), ""), ("n", nodo(CARA), ""),
                                                 ("minimo", nodo(ES, parameter_name="AmbienteMinimo", default_value=minimo), "")])

    def elegir(nodo, nombre, si, no, ssi="", sno=""):
        s = nodo(INT, parameter_name=nombre, default_value=False)
        unir(si, s, "True", ssi)
        unir(no, s, "False", sno)
        return s

    def superficie(tipo):
        def construir(nodo):
            tex = nodo(T2D, parameter_name="Textura", texture=blanco)
            color = nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1))
            base = por(nodo, tex, color, "RGB")
            uno = nodo(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(1, 1, 1, 1))
            if tipo in ("opaco", "hoja"):      # tono por instancia: carrocerías, copas
                tono = nodo(unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=0,
                            const_default_value=unreal.LinearColor(1, 1, 1, 1))
                cuanto = nodo(ES, parameter_name="Tono", default_value=0.0)
                mezcla = nodo(unreal.MaterialExpressionLinearInterpolate)
                unir(uno, mezcla, "A")
                unir(tono, mezcla, "B")
                unir(cuanto, mezcla, "Alpha")
                base = por(nodo, base, mezcla)
            if tipo in ("opaco", "recortado", "hoja"):
                vertice = nodo(unreal.MaterialExpressionVertexColor)
                base = por(nodo, base, elegir(nodo, "ColorVertice", vertice, uno))
                manchas = codigo(nodo, HLSL.VARIACION, FL3, [("Gr", objeto(nodo, "Ruidos", ruidos, LIN), ""), ("p", nodo(POS), ""),
                                                             ("cuanto", nodo(ES, parameter_name="Variacion", default_value=0.4), "")])
                base = por(nodo, base, elegir(nodo, "ConVariacion", manchas, uno))
            normal = nodo(T2D, parameter_name="Normal", texture=plana, sampler_type=NOR)
            if tipo == "opaco":                # grano fotográfico de cerca
                cerca = codigo(nodo, HLSL.DETALLE_CERCA, FL1, [
                    ("p", nodo(POS), ""), ("n", nodo(CARA), ""), ("De", objeto(nodo, "Detalle", blanco_l, LIN), ""),
                    ("Dn", objeto(nodo, "DetalleNormal", plana, NOR), ""), ("metros", nodo(ES, parameter_name="DetalleMetros", default_value=2.0), ""),
                    ("fuerza", nodo(ES, parameter_name="DetalleFuerza", default_value=0.8), "")], [("Normal", FL3)])
                base = por(nodo, base, elegir(nodo, "ConDetalle", cerca, nodo(unreal.MaterialExpressionConstant, r=1.0), "return"))
                suma = codigo(nodo, "return normalize(float3(a.xy + b.xy, a.z));", FL3, [("a", normal, "RGB"), ("b", cerca, "Normal")])
                al_canal(elegir(nodo, "ConDetalle", suma, normal, "", "RGB"), "MP_NORMAL")
            elif tipo in ("hoja", "recortado"):       # la cara de atrás conserva la normal de la malla: si se vuelve, media copa sale negra
                al_canal(por(nodo, normal, nodo(unreal.MaterialExpressionTwoSidedSign), "RGB"), "MP_NORMAL")
            else:
                al_canal(normal, "MP_NORMAL", "RGB")
            al_canal(base, "MP_BASE_COLOR")
            rt = nodo(T2D, parameter_name="TexturaRugosidad", texture=blanco_l, sampler_type=LIN)
            rug = nodo(ES, parameter_name="Rugosidad", default_value=0.8)
            al_canal(por(nodo, rt, rug, "R"), "MP_ROUGHNESS")
            al_canal(nodo(ES, parameter_name="Metal", default_value=0.0), "MP_METALLIC")
            if tipo != "emisivo":
                al_canal(oclusion(nodo, 0.22 if tipo == "hoja" else 0.32), "MP_AMBIENT_OCCLUSION")
            pixel = (nodo(unreal.MaterialExpressionScreenPosition), "PixelPosition") if tipo in ("hoja", "recortado") else None
            if tipo == "recortado":
                al_canal(codigo(nodo, HLSL.RECORTE, FL1, [("a", tex, "A"), ("pixel", *pixel)]), "MP_OPACITY_MASK")
            if tipo == "hoja":
                al_canal(codigo(nodo, HLSL.HOJA_CANTO, FL1, [("p", nodo(POS), ""), ("v", nodo(unreal.MaterialExpressionCameraVectorWS), ""),
                                                             ("a", tex, "A"), ("pixel", *pixel)]), "MP_OPACITY_MASK")
                al_canal(nodo(ES, parameter_name="Brillo", default_value=0.12), "MP_SPECULAR")
            if tipo == "fino":
                vista = unreal.MaterialExposedViewProperty
                comun = [("p", nodo(POS), ""), ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), ""),
                         ("fov", nodo(unreal.MaterialExpressionViewProperty, property=vista.MEVP_FIELD_OF_VIEW), ""),
                         ("tam", nodo(unreal.MaterialExpressionViewProperty, property=vista.MEVP_VIEW_SIZE), ""),
                         ("radio", nodo(ES, parameter_name="Radio", default_value=6.0), "")]
                al_canal(codigo(nodo, HLSL.FINO_GROSOR, FL3, comun + [("n", nodo(CARA), "")]), "MP_WORLD_POSITION_OFFSET")
            if tipo == "hoja":
                al_canal(por(nodo, base, nodo(ES, parameter_name="Transluz", default_value=0.8)), "MP_SUBSURFACE_COLOR")
            if tipo == "emisivo":
                al_canal(por(nodo, base, nodo(ES, parameter_name="Intensidad", default_value=1.5)), "MP_EMISSIVE_COLOR")
        return construir

    comunes = {"used_with_instanced_static_meshes": True}
    recorte = dict(comunes, blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, opacity_mask_clip_value=0.4,
                   dithered_lod_transition=True)
    m = {
        "opaco": material("M_Opaco", superficie("opaco"), **comunes),
        "vidrio": material("M_Vidrio", superficie("vidrio"), **comunes),
        "emisivo": material("M_Emisivo", superficie("emisivo"), **comunes),
        "recortado": material("M_Recortado", superficie("recortado"), **recorte),
        "hoja": material("M_Hoja", superficie("hoja"), shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, **recorte),
        "fino": material("M_Fino", superficie("fino"), **comunes),
    }

    alt_s, az_s = math.radians(leer(DATOS / "sol.json")["altura"]), math.radians(leer(DATOS / "sol.json")["azimut_cuadricula"])
    LUCES = (("haciaSol", unreal.LinearColor(math.sin(az_s) * math.cos(alt_s), -math.cos(az_s) * math.cos(alt_s), math.sin(alt_s), 0)),
             ("luzSol", unreal.LinearColor(*[LUZ["sol"] * x for x in SOL_COLOR], 0)))

    def hilo(nodo):
        vista = unreal.MaterialExposedViewProperty
        base = por(nodo, nodo(T2D, parameter_name="Textura", texture=blanco), nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1)), "RGB")
        comun = [("p", nodo(POS), ""), ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), ""),
                 ("fov", nodo(unreal.MaterialExpressionViewProperty, property=vista.MEVP_FIELD_OF_VIEW), ""),
                 ("tam", nodo(unreal.MaterialExpressionViewProperty, property=vista.MEVP_VIEW_SIZE), ""),
                 ("radio", nodo(ES, parameter_name="Radio", default_value=6.0), "")]
        al_canal(codigo(nodo, HLSL.HILO_GROSOR, FL3, comun + [("n", nodo(CARA), "")]), "MP_WORLD_POSITION_OFFSET")
        c = codigo(nodo, HLSL.HILO, FL1, comun + [("n", nodo(CARA), ""), ("base", base, ""), ("Ci", objeto(nodo, "Cielo", foto, LIN), "")]
                   + [(k, nodo(V3, parameter_name=k, default_value=x), "") for k, x in LUCES], [("Luz", FL3)])
        al_canal(c, "MP_OPACITY", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Luz")

    def velo(nodo):
        tex = nodo(T2D, parameter_name="Textura", texture=blanco)
        base = por(nodo, por(nodo, tex, nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1)), "RGB"),
                   nodo(unreal.MaterialExpressionVertexColor))
        c = codigo(nodo, HLSL.VELO, FL1, [("n", nodo(CARA), ""), ("a", tex, "A"), ("base", base, ""), ("Ci", objeto(nodo, "Cielo", foto, LIN), "")]
                   + [(k, nodo(V3, parameter_name=k, default_value=x), "") for k, x in LUCES], [("Luz", FL3)])
        al_canal(c, "MP_OPACITY", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Luz")

    transl = dict(comunes, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
                  cast_dynamic_shadow_as_masked=True)
    m["hilo"] = material("M_Hilo", hilo, **transl)
    m["velo"] = material("M_Velo", velo, two_sided=True, **transl)

    def contacto(nodo):
        al_canal(nodo(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 0, 1)), "MP_EMISSIVE_COLOR")
        al_canal(codigo(nodo, HLSL.CONTACTO, FL1, [
            ("p", nodo(POS), ""), ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), ""), ("uv", nodo(unreal.MaterialExpressionTextureCoordinate), ""),
            ("escena", nodo(unreal.MaterialExpressionSceneDepth), ""), ("prof", nodo(unreal.MaterialExpressionPixelDepth), ""),
            ("fuerza", nodo(ES, parameter_name="Fuerza", default_value=0.82), "")]), "MP_OPACITY")

    m["contacto"] = material("M_SombraContacto", contacto, shading_model=unreal.MaterialShadingModel.MSM_UNLIT,
                             blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, disable_depth_test=True, **comunes)

    # lo que brilla: refleja dos fotos panorámicas del propio juego (tools/entorno.py)
    vistas = [cubo(DATOS / f"{n}.hdr", propias, 1024) if (DATOS / f"{n}.hdr").exists() else None for n in ("calle", "campo")]
    if None in vistas:
        decir("AVISO faltan calle.hdr o campo.hdr: los cristales reflejan solo el cielo (tools/entorno.py)")
        vistas = [v or foto for v in vistas]
    DE, A_, PDE, PA = (unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform,
                       unreal.MaterialPositionTransformSource, unreal.MaterialPositionTransformSource)

    def gira(nodo, v, de, a, salida=""):
        n = nodo(unreal.MaterialExpressionTransform, transform_source_type=getattr(DE, "TRANSFORMSOURCE_" + de), transform_type=getattr(A_, "TRANSFORM_" + a))
        unir(v, n, "", salida)
        return n

    def en_instancia(nodo):
        n = nodo(unreal.MaterialExpressionTransformPosition, transform_source_type=PDE.TRANSFORMPOSSOURCE_WORLD, transform_type=PA.TRANSFORMPOSSOURCE_INSTANCE)
        unir(nodo(POS), n, "")
        return n

    def reflejos(nodo):
        return [("Ci", objeto(nodo, "Calle", vistas[0], LIN), ""), ("Cp", objeto(nodo, "Campo", vistas[1], LIN), ""), ("Zo", objeto(nodo, "Zona", zona, LIN), "")]

    def comun_vidrio(nodo, normal):
        return [("p", nodo(POS), ""), ("n", normal, ""), ("v", nodo(unreal.MaterialExpressionCameraVectorWS), "")]

    def adelante(nodo):
        return gira(nodo, nodo(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(1, 0, 0, 0)), "INSTANCE", "WORLD")

    placas_ny = textura(SALIDA / "vehiculos" / "tex" / "matriculas.png", propias)

    def cuatro(nodo, tex):
        n = nodo(unreal.MaterialExpressionAppendVector)
        unir(tex, n, "A", "RGB")
        unir(tex, n, "B", "A")
        return n

    def suerte(nodo):
        return ("suerte", nodo(unreal.MaterialExpressionPerInstanceRandom), "")

    def coche(nodo):
        al_canal(nodo(T2D, parameter_name="Normal", texture=plana, sampler_type=NOR), "MP_NORMAL", "RGB")
        esc = lambda n, v: nodo(ES, parameter_name=n, default_value=v)
        c = codigo(nodo, VIDRIO.COCHE, FL3, comun_vidrio(nodo, nodo(unreal.MaterialExpressionPixelNormalWS)) + [
            ("eje", adelante(nodo), ""), ("l", en_instancia(nodo), ""), ("tex", cuatro(nodo, nodo(T2D, parameter_name="Textura", texture=blanco)), ""),
            ("dato", nodo(T2D, parameter_name="TexturaRugosidad", texture=blanco_l, sampler_type=LIN), "RGB"),
            ("color", nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1)), ""),
            ("tono", nodo(unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=0, const_default_value=unreal.LinearColor(1, 1, 1, 1)), ""),
            ("conTono", esc("Tono", 0.0), ""), ("atlas", esc("Atlas", 0.0), ""), ("metalFijo", esc("Metal", 0.0), ""), ("rugFija", esc("Rugosidad", 0.25), ""),
            ("mate", esc("Mate", 1.2), ""), suerte(nodo),
            ("placa", codigo(nodo, "return uv.y;", FL1, [("uv", nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=2), "")]), ""),
            ("uv", nodo(unreal.MaterialExpressionTextureCoordinate), "")]
            + reflejos(nodo) + [("Gr", objeto(nodo, "Ruidos", ruidos, LIN), ""), ("Ma", objeto(nodo, "Matriculas", placas_ny, COL), "")],
            [("Reflejo", FL3), ("Metal", FL1), ("Rug", FL1), ("Ao", FL1)])
        al_canal(c, "MP_BASE_COLOR", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Reflejo")
        al_canal(c, "MP_METALLIC", "Metal")
        al_canal(c, "MP_ROUGHNESS", "Rug")
        al_canal(nodo(ES, parameter_name="Brillo", default_value=0.08), "MP_SPECULAR")      # solo el destello del sol; lo demás va en Reflejo
        al_canal(por(nodo, oclusion(nodo, 0.32), c, "", "Ao"), "MP_AMBIENT_OCCLUSION")
        # las ruedas giran con el recorrido (dato 3 de la instancia)
        cubo_ = nodo(unreal.MaterialExpressionAppendVector)
        unir(nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=1), cubo_, "A")
        unir(nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=2), cubo_, "B")
        r = codigo(nodo, VIDRIO.RUEDA, FL3, [("l", en_instancia(nodo), ""), ("cubo", cubo_, ""),
                                             ("giro", nodo(unreal.MaterialExpressionPerInstanceCustomData, data_index=3, const_default_value=0.0), "")])
        al_canal(gira(nodo, r, "INSTANCE", "WORLD"), "MP_WORLD_POSITION_OFFSET")

    def luna(nodo):
        entra = nodo(unreal.MaterialExpressionMultiply, const_b=-1.0)
        unir(nodo(unreal.MaterialExpressionCameraVectorWS), entra, "A")
        cab = nodo(unreal.MaterialExpressionAppendVector)
        unir(nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=1), cab, "A")
        unir(nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=2), cab, "B")
        medio = codigo(nodo, "return uv.x;", FL1, [("uv", nodo(unreal.MaterialExpressionTextureCoordinate, coordinate_index=3), "")])
        c = codigo(nodo, VIDRIO.LUNA, FL3, comun_vidrio(nodo, nodo(CARA)) + [
            ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), ""), ("eje", adelante(nodo), ""), ("l", en_instancia(nodo), ""),
            ("d", gira(nodo, entra, "WORLD", "INSTANCE"), ""), ("cab", cab, ""), ("medio", medio, ""), suerte(nodo)] + reflejos(nodo), [("Reflejo", FL3)])
        al_canal(c, "MP_BASE_COLOR", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Reflejo")
        al_canal(nodo(ES, parameter_name="Rugosidad", default_value=0.14), "MP_ROUGHNESS")
        al_canal(nodo(ES, parameter_name="Brillo", default_value=0.10), "MP_SPECULAR")
        al_canal(oclusion(nodo, 0.32), "MP_AMBIENT_OCCLUSION")

    def ventana(nodo):
        base = por(nodo, nodo(T2D, parameter_name="Textura", texture=blanco), nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1)), "RGB")
        rug = por(nodo, nodo(T2D, parameter_name="TexturaRugosidad", texture=blanco_l, sampler_type=LIN), nodo(ES, parameter_name="Rugosidad", default_value=1.0), "R")
        c = codigo(nodo, VIDRIO.VENTANA, FL3, comun_vidrio(nodo, nodo(CARA)) + [
            ("uv", nodo(unreal.MaterialExpressionTextureCoordinate), ""), ("base", base, ""), ("rug", rug, "")] + reflejos(nodo),
            [("Reflejo", FL3), ("Brillo", FL1), ("Rug", FL1)])
        al_canal(c, "MP_BASE_COLOR", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Reflejo")
        al_canal(c, "MP_SPECULAR", "Brillo")
        al_canal(c, "MP_ROUGHNESS", "Rug")
        al_canal(oclusion(nodo, 0.32), "MP_AMBIENT_OCCLUSION")

    def cristal(nodo):
        c = codigo(nodo, VIDRIO.CRISTAL, FL1, comun_vidrio(nodo, nodo(CARA)) + [("eje", adelante(nodo), ""), ("l", en_instancia(nodo), ""), suerte(nodo)]
                   + reflejos(nodo) + [("Gr", objeto(nodo, "Ruidos", ruidos, LIN), "")], [("Reflejo", FL3)])
        al_canal(c, "MP_OPACITY", "return")
        al_canal(c, "MP_EMISSIVE_COLOR", "Reflejo")

    m["cristal"] = material("M_Cristal", cristal, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ALPHA_COMPOSITE, **comunes)
    m["coche"] = material("M_Coche", coche, **comunes)
    m["luna"] = material("M_Luna", luna, **comunes)
    m["ventana"] = material("M_Ventana", ventana, **comunes)

    # suelo por capas de foto
    sol = leer(DATOS / "sol.json")
    az = math.radians(sol["azimut_cuadricula"])
    hacia_sol = unreal.LinearColor(math.sin(az), -math.cos(az), 0, 0)
    hojas_t, hojas_n = textura(ST / "hojas.png", propias, "capa"), textura(ST / "hojas_n.png", propias, "normal")
    pares = {}
    for capa in ("asf_a", "asf_b", "hor_a", "hor_b"):
        pares[capa] = (textura(ST / f"{capa}.png", propias), textura(ST / f"{capa}_n.png", propias, "normal"),
                       textura(ST / f"{capa}_r.png", propias, "dato"))

    def suelo(nodo):
        A, B = pares["asf_a"], pares["asf_b"]
        entradas = [("uv", nodo(unreal.MaterialExpressionTextureCoordinate), ""), ("p", nodo(POS), "")]
        for n, tx, tipo in (("Aa", A[0], COL), ("An", A[1], NOR), ("Ar", A[2], LIN), ("Ba", B[0], COL), ("Bn", B[1], NOR), ("Br", B[2], LIN),
                            ("Gr", ruidos, LIN), ("Zo", zona, LIN), ("Ho", hojas_t, COL), ("Hn", hojas_n, NOR)):
            entradas.append((n, objeto(nodo, n, tx, tipo), ""))
        for n, v in (("ea", 2.0), ("eb", 2.0), ("me", 0.4), ("grietas", 0.0), ("hojas", 1.0), ("hojarasca", 0.0), ("macro", 1.0), ("losas", 0.0),
                     ("fuerza", 1.0), ("pinta", 0.0), ("marea", 0.0)):
            entradas.append((n, nodo(ES, parameter_name=n, default_value=v), ""))
        entradas.append(("sombra", nodo(unreal.MaterialExpressionConstant3Vector, constant=hacia_sol), ""))
        entradas.append(("cara", nodo(CARA), ""))
        c = codigo(nodo, HLSL.SUELO, FL3, entradas, [("Normal", FL3), ("Rug", FL1)])
        color = nodo(V3, parameter_name="Color", default_value=unreal.LinearColor(1, 1, 1, 1))
        al_canal(por(nodo, por(nodo, c, color, "return"), nodo(unreal.MaterialExpressionVertexColor)), "MP_BASE_COLOR")
        al_canal(c, "MP_NORMAL", "Normal")
        al_canal(c, "MP_ROUGHNESS", "Rug")
        al_canal(nodo(ES, parameter_name="Brillo", default_value=0.35), "MP_SPECULAR")
        al_canal(oclusion(nodo, 0.30), "MP_AMBIENT_OCCLUSION")

    m["suelo"] = material("M_Suelo", suelo, **comunes)

    def detalle(nodo):
        entradas = [("uv", nodo(unreal.MaterialExpressionTextureCoordinate), ""), ("p", nodo(POS), ""), ("n", nodo(CARA), "")]
        ta, tn = textura(ST / "tapa.png", propias, "capa"), textura(ST / "tapa_n.png", propias, "normal")
        for n, tx, tipo in (("Aa", pares["asf_a"][0], COL), ("Ba", pares["hor_b"][0], COL), ("Gr", ruidos, LIN), ("Ta", ta, COL), ("Tn", tn, NOR)):
            entradas.append((n, objeto(nodo, n, tx, tipo), ""))
        entradas.append(("roce", nodo(ES, parameter_name="roce", default_value=0.9), ""))
        c = codigo(nodo, HLSL.DETALLE, FL3, entradas, [("Normal", FL3), ("Rug", FL1)])
        al_canal(por(nodo, c, nodo(unreal.MaterialExpressionVertexColor), "return"), "MP_BASE_COLOR")
        al_canal(c, "MP_NORMAL", "Normal")
        al_canal(c, "MP_ROUGHNESS", "Rug")
        al_canal(nodo(ES, parameter_name="Brillo", default_value=0.35), "MP_SPECULAR")
        al_canal(oclusion(nodo, 0.30), "MP_AMBIENT_OCCLUSION")

    m["suelo_detalle"] = material("M_Detalle", detalle, **comunes)

    def hierba(nodo):
        vertice = nodo(unreal.MaterialExpressionVertexColor)
        cuatro = nodo(unreal.MaterialExpressionAppendVector)
        unir(vertice, cuatro, "A", "")
        unir(vertice, cuatro, "B", "A")
        c = codigo(nodo, HLSL.HIERBA, FL3, [("p", nodo(POS), ""), ("v", cuatro, ""), ("Gr", objeto(nodo, "Gr", ruidos, LIN), ""),
                                             ("Zo", objeto(nodo, "Zo", zona, LIN), "")])
        al_canal(c, "MP_BASE_COLOR")
        al_canal(por(nodo, c, nodo(ES, parameter_name="Transluz", default_value=0.9)), "MP_SUBSURFACE_COLOR")
        al_canal(nodo(ES, parameter_name="Rugosidad", default_value=0.72), "MP_ROUGHNESS")
        al_canal(nodo(ES, parameter_name="Brillo", default_value=0.06), "MP_SPECULAR")
        al_canal(oclusion(nodo, 0.30), "MP_AMBIENT_OCCLUSION")
        # normal casi vertical: el césped recibe la luz como el suelo del que sale
        al_canal(codigo(nodo, "return normalize(float3(n.xy * 0.25, 1));", FL3, [("n", nodo(CARA), "")]), "MP_NORMAL")
        al_canal(codigo(nodo, HLSL.HIERBA_MUEVE, FL3, [
            ("p", nodo(POS), ""), ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), ""), ("v", cuatro, ""),
            ("t", nodo(unreal.MaterialExpressionTime), ""), ("limite", nodo(ES, parameter_name="Limite", default_value=2100.0), "")]),
            "MP_WORLD_POSITION_OFFSET")

    m["hierba"] = material("M_Hierba", hierba, two_sided=True, tangent_space_normal=False, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, **comunes)

    sol_v3 = unreal.LinearColor(math.sin(az) * math.cos(math.radians(sol["altura"])), -math.cos(az) * math.cos(math.radians(sol["altura"])),
                                math.sin(math.radians(sol["altura"])), 0)

    def agua(nodo):
        entradas = [("p", nodo(POS), ""), ("v", nodo(unreal.MaterialExpressionCameraVectorWS), ""), ("t", nodo(unreal.MaterialExpressionTime), ""),
                    ("Oa", objeto(nodo, "OlasGrandes", olas[0], NOR), ""), ("Ob", objeto(nodo, "OlasPequenas", olas[1], NOR), ""),
                    ("Gr", objeto(nodo, "Ruidos", ruidos, LIN), ""), ("Ci", objeto(nodo, "Cielo", foto, LIN), "")]
        for n, v in (("haciaSol", sol_v3), ("luzSol", unreal.LinearColor(*[LUZ["sol"] * x for x in SOL_COLOR], 0)),
                     ("fondo", unreal.LinearColor(0.052, 0.074, 0.064, 0))):
            entradas.append((n, nodo(V3, parameter_name=n, default_value=v), ""))
        entradas.append(("fuerza", nodo(ES, parameter_name="Oleaje", default_value=1.0), ""))
        al_canal(codigo(nodo, HLSL.AGUA, FL3, entradas), "MP_EMISSIVE_COLOR")

    m["agua"] = material("M_Agua", agua, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, **comunes)

    def cielo(nodo):
        mira = nodo(unreal.MaterialExpressionCameraVectorWS)
        d = codigo(nodo, "return float3(-v.xy, max(-v.z, 0.001));", FL3, [("v", mira, "")])
        tex = nodo(unreal.MaterialExpressionTextureSampleParameterCube, parameter_name="Foto", texture=foto, sampler_type=LIN)
        unir(d, tex, "UVs")
        sol_v = nodo(V3, parameter_name="HaciaSol", default_value=unreal.LinearColor(
            math.sin(az) * math.cos(math.radians(sol["altura"])), -math.cos(az) * math.cos(math.radians(sol["altura"])),
            math.sin(math.radians(sol["altura"])), 0))
        fuerza = nodo(ES, parameter_name="Luminancia", default_value=1.0)
        fin = codigo(nodo, "float c = dot(d, normalize(s.xyz)); return t * f + float3(1, 0.93, 0.82) * smoothstep(0.99995, 0.99998, c) * 60.0;",
                     FL3, [("d", d, ""), ("s", sol_v, ""), ("t", tex, "RGB"), ("f", fuerza, "")])
        al_canal(fin, "MP_EMISSIVE_COLOR")

    m["cielo"] = material("M_Cielo", cielo, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True)

    def sombra(nodo):
        entradas = [("p", nodo(POS), ""), ("ojo", nodo(unreal.MaterialExpressionCameraPositionWS), "")]
        entradas.append(("Mapa", objeto(nodo, "Mapa", blanco_l, LIN), ""))
        for n in ("Centro", "Derecha", "Arriba", "Rayo", "Medidas", "Paso"):
            e = nodo(V3, parameter_name=n, default_value=unreal.LinearColor(1, 1, 1, 1))
            cuatro = nodo(unreal.MaterialExpressionAppendVector)
            unir(e, cuatro, "A", "RGB")
            unir(e, cuatro, "B", "A")
            entradas.append((n, cuatro, ""))
        al_canal(codigo(nodo, HLSL.SOMBRA, FL1, entradas), "MP_EMISSIVE_COLOR")

    m["sombra"] = material("M_SombraLejana", sombra, material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    return m, {"blanco": blanco, "blanco_l": blanco_l, "plana": plana, "cielo": foto}


INSTANCIAS_MAT = {}
CON_TONO = re.compile(r"carroceria|carrocería|pintura|chapa", re.I)


def limpio(nombre):
    return re.sub(r"\W", "_", nombre)


def instancia_material(pieza, ranura, d, maestro, comunes):
    """Instancia propia de la pieza para una ranura de material."""
    clave = (pieza, ranura)
    if clave in INSTANCIAS_MAT:
        return INSTANCIAS_MAT[clave]
    carpeta = f"{JUEGO}/Piezas/{pieza}/Mat"
    nombre = "MI_" + limpio(ranura)
    ruta = f"{carpeta}/{nombre}"
    tipo = d.get("tipo", "opaco")
    if tipo not in maestro:
        decir("AVISO", pieza, ranura, "tipo de material desconocido:", tipo)
        tipo = "opaco"
    mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else ASSETS.create_asset(
        nombre, carpeta, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, maestro[tipo])

    def poner_tex(parametro, valor, clase):
        fichero = SALIDA / pieza / valor
        if not fichero.exists():
            decir("AVISO", pieza, ranura, "falta la textura", valor)
            return False
        t = textura(fichero, f"{JUEGO}/Piezas/{pieza}/Tex", clase)
        if t:
            MEL.set_material_instance_texture_parameter_value(mi, parametro, t)
        return t is not None

    if tipo == "suelo":
        for lado in "ab":
            base = d.get(lado)
            if base:
                poner_tex(lado.upper() + "a", f"tex/{base}.png", "color")
                poner_tex(lado.upper() + "n", f"tex/{base}_n.png", "normal")
                poner_tex(lado.upper() + "r", f"tex/{base}_r.png", "dato")
        for k in ("ea", "eb", "me", "grietas", "hojas", "hojarasca", "macro", "losas", "fuerza", "pinta", "marea", "Brillo"):
            if k in d:
                MEL.set_material_instance_scalar_parameter_value(mi, k, float(d[k]))
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*d.get("tinte", [1, 1, 1])[:3], 1))
    elif tipo in ("luna", "cristal"):          # sin foto: el interior y los reflejos los calcula el material
        pass
    elif tipo not in ("agua", "suelo_detalle", "hierba"):      # el agua del estrecho y las marcas del suelo son siempre las del juego
        color = d.get("color", [0.35, 0.35, 0.35])
        tinte = d.get("tinte", [1, 1, 1])
        if isinstance(color, str):
            if not poner_tex("Textura", color, "hoja" if tipo in ("hoja", "recortado", "velo") else "capa" if d.get("atlas") else "color"):
                tinte = [0.35, 0.35, 0.35]
        else:
            MEL.set_material_instance_texture_parameter_value(mi, "Textura", comunes["blanco"])
            tinte = color
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*tinte[:3], 1))
        if isinstance(d.get("normal"), str):
            poner_tex("Normal", d["normal"], "normal")
        rug = d.get("rugosidad", 0.12 if tipo == "vidrio" else 0.8)
        if isinstance(rug, str):
            rug = 1.0 if poner_tex("TexturaRugosidad", rug, "dato") else 0.8
        MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", float(rug))
        MEL.set_material_instance_scalar_parameter_value(mi, "Metal", float(d.get("metal", 0.0)))
        if tipo == "coche":
            MEL.set_material_instance_scalar_parameter_value(mi, "Mate", float(d.get("mate", 1.2)))
            MEL.set_material_instance_scalar_parameter_value(mi, "Atlas", 1.0 if d.get("atlas") else 0.0)
        if tipo in ("opaco", "hoja", "coche"):
            MEL.set_material_instance_scalar_parameter_value(mi, "Tono", 1.0 if d.get("tono", bool(CON_TONO.search(ranura))) else 0.0)
        if tipo in ("opaco", "recortado", "hoja"):
            MEL.set_material_instance_static_switch_parameter_value(mi, "ColorVertice", bool(d.get("color_vertice", False)))
            variacion = float(d.get("variacion", 0.0))
            MEL.set_material_instance_static_switch_parameter_value(mi, "ConVariacion", variacion > 0)
            MEL.set_material_instance_scalar_parameter_value(mi, "Variacion", variacion)
        if tipo == "opaco":
            con = isinstance(d.get("detalle"), str) and poner_tex("Detalle", d["detalle"], "dato")
            if con and isinstance(d.get("detalle_normal"), str):
                poner_tex("DetalleNormal", d["detalle_normal"], "normal")
            MEL.set_material_instance_static_switch_parameter_value(mi, "ConDetalle", bool(con))
            MEL.set_material_instance_scalar_parameter_value(mi, "DetalleMetros", float(d.get("detalle_m", 2.0)))
            MEL.set_material_instance_scalar_parameter_value(mi, "DetalleFuerza", float(d.get("detalle_fuerza", 0.8)))
        if tipo == "hoja" and "transluz" in d:
            MEL.set_material_instance_scalar_parameter_value(mi, "Transluz", float(d["transluz"]))
        if tipo == "emisivo":
            MEL.set_material_instance_scalar_parameter_value(mi, "Intensidad", float(d.get("intensidad", 1.5)))
        if tipo in ("fino", "hilo"):
            MEL.set_material_instance_scalar_parameter_value(mi, "Radio", float(d.get("radio", 6.0)))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    INSTANCIAS_MAT[clave] = mi
    return mi


# ------------------------------------------------------------------ mallas
def mallas_de(carpeta):
    if not EAL.does_directory_exist(carpeta):
        return []
    out = [EAL.load_asset(r) for r in EAL.list_assets(carpeta, recursive=True)]
    return sorted((a for a in out if isinstance(a, unreal.StaticMesh)), key=lambda a: a.get_name())


def importar_glb(fichero, carpeta):
    if EAL.does_directory_exist(carpeta):
        EAL.delete_directory(carpeta)
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = str(fichero), carpeta
    t.automated = t.replace_existing = True
    t.save = False
    ASSETS.import_asset_tasks([t])
    mallas = mallas_de(carpeta)
    if not mallas:
        raise RuntimeError(f"sin mallas al importar {fichero.name}")
    EAL.save_directory(carpeta, only_if_is_dirty=False, recursive=True)
    return mallas


def importar_malla(pieza, nombre, info):
    """Devuelve las mallas de <nombre>.glb con sus niveles de detalle y su colisión; solo rehace lo que cambió."""
    base = SALIDA / pieza / f"{nombre}.glb"
    if not base.exists():
        raise RuntimeError(f"falta {base.name}")
    lods = [p for p in (SALIDA / pieza / f"{nombre}_lod{i}.glb" for i in (1, 2)) if p.exists()]
    partes = info.get("partes")                # [parte de los triángulos que queda en cada nivel]: los de lejos salen del último fichero y los reduce Unreal
    if partes:
        lods = [lods[min(i, len(lods) - 1)] for i in range(len(partes) - 1)]
    if len(lods) + 1 < int(info.get("lods", 1)):
        decir("AVISO", pieza, nombre, f"declara {info.get('lods')} niveles y hay {len(lods) + 1}")
    colision = info.get("colision", "ninguna")
    carpeta = f"{JUEGO}/Piezas/{pieza}/M/{limpio(nombre)}"
    clave = carpeta
    precisa = pieza in ("suelo", "puente", "edificios", "fondo")          # coordenadas de textura de muchas vueltas: con 16 bits se redondean y se estira el dibujo
    h = huella(base, *sorted(set(lods))) + colision + (str(partes) + str(info.get("pantallas")) if partes else "") + ("uv32" if precisa else "")
    mallas = mallas_de(carpeta) if REG.get(clave) == h else []
    if mallas:
        return mallas, False
    mallas = importar_glb(base, carpeta)
    puestos = 1
    for i, fichero in enumerate(lods, start=1):
        temporal = f"{JUEGO}/Tmp/{limpio(nombre)}_lod{lods.index(fichero) + 1}"
        try:
            niveles = mallas_de(temporal) if fichero in lods[:i - 1] else importar_glb(fichero, temporal)
            for j, malla in enumerate(mallas):
                if j < len(niveles) and not unreal.VHerramientas.poner_nivel(malla, i, niveles[j]):
                    decir("AVISO", pieza, nombre, "no se pudo poner el nivel", i)
            puestos = i + 1
        except Exception as e:
            decir("AVISO", pieza, nombre, f"nivel {i}: {e}")
    for i, parte in enumerate(partes or ()):
        if parte < 1 and not all(unreal.VHerramientas.reducir(malla, i, float(parte)) for malla in mallas):
            decir("AVISO", pieza, nombre, "no se puede reducir el nivel", i)
    pantallas = [float(v) for v in info.get("pantallas", [1.0, 0.25, 0.08])][:puestos]
    for malla in mallas:
        if not unreal.VHerramientas.rematar(malla, pantallas, {"caja": 1, "compleja": 2}.get(colision, 0), False, precisa):
            decir("AVISO", pieza, nombre, "la malla se construyó con avisos")
        if malla.get_num_lods() != puestos:
            decir("ERROR", pieza, nombre, f"tiene {malla.get_num_lods()} niveles y se esperaban {puestos}")
        EAL.save_loaded_asset(malla)
    REG[clave] = h
    return mallas, True


def vestir(pieza, mallas, materiales, todos, maestro, comunes):
    """Pone en cada ranura la instancia propia. Devuelve True si alguna lleva tono por instancia."""
    con_tono = False
    for malla in mallas:
        cambiada = False
        for i, hueco in enumerate(malla.get_editor_property("static_materials")):
            ranura = str(hueco.get_editor_property("imported_material_slot_name") or hueco.get_editor_property("material_slot_name"))
            d = None
            for c in (ranura, re.sub(r"_\d{1,3}$", "", ranura)):
                d = materiales.get(c) or todos.get(c)
                if d:
                    ranura = c
                    break
            if d is None:
                decir("AVISO", pieza, malla.get_name(), "ranura sin definir en materiales.json:", ranura)
                d = {"tipo": "opaco", "color": [0.25, 0.24, 0.22]}
            mi = instancia_material(pieza, ranura, d, maestro, comunes)
            con_tono |= d.get("tono", bool(CON_TONO.search(ranura))) is True
            if malla.get_material(i) != mi:
                malla.set_material(i, mi)
                cambiada = True
        if cambiada:
            EAL.save_loaded_asset(malla)
    return con_tono


def congelada(pieza, nombre, materiales, todos):
    """Mallas ya importadas de una pieza que no se toca, y si alguna de sus ranuras lleva tono por instancia."""
    mallas = mallas_de(f"{JUEGO}/Piezas/{pieza}/M/{limpio(nombre)}")
    if not mallas:
        raise RuntimeError("la pieza está congelada y esta malla no se llegó a importar")
    con_tono = False
    for malla in mallas:
        for hueco in malla.get_editor_property("static_materials"):
            ranura = str(hueco.get_editor_property("imported_material_slot_name") or hueco.get_editor_property("material_slot_name"))
            for c in (ranura, re.sub(r"_\d{1,3}$", "", ranura)):
                d = materiales.get(c) or todos.get(c)
                if d:
                    con_tono |= d.get("tono", bool(CON_TONO.search(c))) is True
                    break
    return mallas, con_tono


def plano_sombra(plano, mat):
    """Copia propia del plano del motor con el material de la sombra de contacto."""
    ruta = f"{JUEGO}/Mat/plano_sombra"
    m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else EAL.duplicate_asset(plano.get_path_name(), ruta)
    if m.get_material(0) != mat:
        m.set_material(0, mat)
        EAL.save_loaded_asset(m)
    return m


def limpiar_temporales():
    if EAL.does_directory_exist(f"{JUEGO}/Tmp"):
        EAL.delete_directory(f"{JUEGO}/Tmp")


def sonidos():
    """Los .wav de datos/sonido como ondas de Unreal; los bucles se marcan al reproducirlos."""
    out = []
    for f in sorted((RAIZ / "datos" / "sonido").glob("*.wav")):
        ruta = f"{JUEGO}/Sonido/{f.stem}"
        h = huella(f)
        if REG.get(ruta) != h or not EAL.does_asset_exist(ruta):
            t = unreal.AssetImportTask()
            t.filename, t.destination_path, t.destination_name = str(f), f"{JUEGO}/Sonido", f.stem
            t.automated = t.replace_existing = True
            t.save = True
            ASSETS.import_asset_tasks([t])
            REG[ruta] = h
        s = EAL.load_asset(ruta)
        if isinstance(s, unreal.SoundWave):
            out.append(s)
        else:
            decir("ERROR no se pudo importar el sonido", f.name)
    decir("sonidos:", len(out))
    return out


# ------------------------------------------------------------------ nivel
def ue(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


TONOS = [(0.55, 0.55, 0.52), (0.30, 0.02, 0.02), (0.02, 0.05, 0.16), (0.16, 0.09, 0.03), (0.45, 0.33, 0.14),
         (0.04, 0.10, 0.05), (0.22, 0.23, 0.24), (0.015, 0.015, 0.015), (0.10, 0.20, 0.32), (0.60, 0.45, 0.03)]
VEHICULO = re.compile(r"coche|sedan|berlina|ranchera|camion|autobus|furgon|taxi|vehic|turismo|camioneta", re.I)
NO_CIRCULA = re.compile(r"aparcad|rueda|_lod", re.I)


def suelo_en(x, y):
    b = (DATOS / "suelo.bin").read_bytes()
    n, medio = struct.unpack("<if", b[:8])
    c = min(n - 1, max(0, int((x + medio) / (2 * medio) * n)))
    f = min(n - 1, max(0, int((medio - y) / (2 * medio) * n)))
    return struct.unpack_from("<f", b, 8 + (f * n + c) * 4)[0]


def componente(actor, clase):
    return actor.get_component_by_class(clase)


def ambiente(actores, maestro, comunes, agua):
    sol = leer(DATOS / "sol.json")
    az, alt = math.radians(sol["azimut_cuadricula"]), math.radians(sol["altura"])
    # dirección en la que viaja la luz: la contraria a la del sol
    vx, vy, vz = -math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), -math.sin(alt)
    giro = unreal.Rotator(0, math.degrees(math.asin(vz)), math.degrees(math.atan2(vy, vx)))
    s = actores.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 30000), giro)
    s.set_actor_label("Sol_27oct1980_1515")
    s.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    luz = componente(s, unreal.DirectionalLightComponent)
    for k, v in (("intensity", LUZ["sol"]), ("atmosphere_sun_light", False), ("use_temperature", True), ("temperature", LUZ["temperatura"]),
                 ("dynamic_shadow_distance_movable_light", 9000.0), ("dynamic_shadow_cascades", 2),
                 ("cascade_distribution_exponent", 2.6), ("dynamic_shadow_distance_stationary_light", 0.0),
                 ("light_source_angle", 0.54)):
        luz.set_editor_property(k, v)

    c = actores.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 8000))
    c.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sl = componente(c, unreal.SkyLightComponent)
    for k, v in (("real_time_capture", False), ("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP), ("cubemap", comunes["cielo"]),
                 ("cubemap_resolution", 128), ("intensity", LUZ["cielo"]), ("lower_hemisphere_is_black", True),
                 # luz devuelta por el suelo: sin ella lo que queda bajo el puente sale negro
                 ("lower_hemisphere_color", unreal.LinearColor(*LUZ["rebote"], 1))):
        sl.set_editor_property(k, v)

    n = actores.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    niebla = componente(n, unreal.ExponentialHeightFogComponent)
    for k, v in (("fog_density", LUZ["bruma"]), ("fog_height_falloff", 0.012), ("start_distance", 6000.0),
                 ("fog_max_opacity", 0.92), ("fog_cutoff_distance", 4500000.0), ("inscattering_color_cubemap", comunes["cielo"]),
                 ("inscattering_texture_tint", unreal.LinearColor(1, 1, 1, 1)), ("fully_directional_inscattering_color_distance", 600000.0),
                 ("non_directional_inscattering_color_distance", 20000.0)):
        try:
            niebla.set_editor_property(k, v)
        except Exception as e:
            decir("AVISO bruma:", k, e)

    cupula = actores.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    cupula.set_actor_label("Cielo")
    comp = cupula.static_mesh_component
    comp.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Sphere"))
    comp.set_material(0, maestro["cielo"])
    comp.set_collision_profile_name("NoCollision")
    comp.set_editor_property("cast_shadow", False)
    cupula.set_actor_scale3d(unreal.Vector(120000, 120000, 120000))      # 60 km de radio

    lejana = actores.spawn_actor_from_class(unreal.VSombra, unreal.Vector(0, 0, 0))
    lejana.set_editor_property("sol", s)
    lejana.set_editor_property("fuera", [x for x in (cupula, agua) if x])
    lejana.set_editor_property("funcion", maestro["sombra"])

    p = actores.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    p.set_editor_property("unbound", True)
    ajustes = p.get_editor_property("settings")
    for clave, valor in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                         ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_bias", LUZ["exposicion"]),
                         ("motion_blur_amount", 0.0), ("vignette_intensity", 0.25), ("bloom_intensity", 0.30),
                         ("lens_flare_intensity", 0.0), ("ambient_occlusion_intensity", 0.7), ("ambient_occlusion_radius", 120.0),
                         ("film_slope", 0.86), ("film_toe", 0.52), ("film_shoulder", 0.27), ("film_white_clip", 0.04)):
        try:
            ajustes.set_editor_property("override_" + clave, True)
            ajustes.set_editor_property(clave, valor)
        except Exception as e:
            decir("AVISO revelado:", clave, e)
    p.set_editor_property("settings", ajustes)
    decir(f"sol: azimut {sol['azimut']:.1f}, altura {sol['altura']:.1f}")


SOLO = {x for x in os.environ.get("VERRAZANO_SOLO", "").split(",") if x}
CONGELADAS = set(leer(DATOS / "congeladas.json")) if (DATOS / "congeladas.json").exists() else set()


def piezas():
    out = []
    for d in sorted(SALIDA.iterdir()) if SALIDA.exists() else []:
        if not d.is_dir() or (SOLO and d.name not in SOLO):
            continue
        if not (d / "instancias.json").exists():
            decir("AVISO", d.name, "sin instancias.json: no se importa todavía")
            continue
        try:
            inst = leer(d / "instancias.json")
            mat = leer(d / "materiales.json") if (d / "materiales.json").exists() else {}
            if not (d / "materiales.json").exists():
                decir("AVISO", d.name, "sin materiales.json")
            out.append((d.name, inst, mat))
        except Exception as e:
            decir("ERROR", d.name, "JSON mal formado:", e)
    return out


def main():
    preparar()
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game"], True)
    maestro, comunes = maestros()
    textura(DATOS / "mapa.png", f"{JUEGO}/UI", "interfaz")

    lista = piezas()
    nombres = {p for p, _, _ in lista}
    for carpeta in {r.split("/")[4] for r in (EAL.list_assets(f"{JUEGO}/Piezas", recursive=True) or [])}:
        if carpeta not in nombres and not SOLO:
            EAL.delete_directory(f"{JUEGO}/Piezas/{carpeta}")
            for k in [k for k in REG if k.startswith(f"{JUEGO}/Piezas/{carpeta}/")]:
                del REG[k]
            decir("retirada la pieza", carpeta)

    todos = {}
    for _, _, mat in lista:
        todos.update(mat)

    niveles = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    # primero las mallas (lo caro); el nivel se monta al final
    montaje, vehiculos, pesos, hay_agua, nuevas = [], [], [], False, 0
    for pieza, inst, materiales in lista:
        declaradas = dict(inst.get("mallas", {}))
        colocadas = inst.get("instancias", {})
        for n in colocadas:
            declaradas.setdefault(n, {})
        total = 0
        for nombre, info in declaradas.items():
            try:
                if pieza in CONGELADAS:
                    nueva = False
                    mallas, con_tono = congelada(pieza, nombre, materiales, todos)
                else:
                    mallas, nueva = importar_malla(pieza, nombre, info)
                    con_tono = vestir(pieza, mallas, materiales, todos, maestro, comunes)
                nuevas += nueva
                puestas = [i for i in colocadas.get(nombre, []) if len(i) >= 3]
                propios = inst.get("colores", {}).get(nombre)
                if propios and len(propios) != len(puestas):
                    decir("AVISO", pieza, nombre, f"{len(propios)} colores para {len(puestas)} instancias: se ignoran")
                    propios = None
                total += len(puestas)
                if puestas:
                    montaje.append((pieza, nombre, info, mallas, puestas, con_tono, propios))
                if VEHICULO.search(nombre) and not NO_CIRCULA.search(nombre) and info.get("circula", True):
                    vehiculos += mallas
                    pesos += [float(info.get("trafico", 1.0))] * len(mallas)
                hay_agua |= any((materiales.get(s) or {}).get("tipo") == "agua" for s in materiales) and "agua" in nombre.lower()
                if nueva and nuevas % 30 == 0:
                    limpiar_temporales()            # por tandas: cada borrado pasa el recolector entero (más de un segundo)
                    REGISTRO.write_text(json.dumps(REG), encoding="utf-8")
            except Exception as e:
                decir("ERROR", pieza, nombre, e)
        decir(f"pieza {pieza}: {len(declaradas)} mallas, {total} instancias{' (congelada)' if pieza in CONGELADAS else ''}")
        limpiar_temporales()
    REGISTRO.write_text(json.dumps(REG), encoding="utf-8")

    mapa = f"{JUEGO}/Mapa"
    if EAL.does_asset_exist(mapa):
        EAL.delete_asset(mapa)
    if not niveles.new_level(mapa):
        raise RuntimeError("no se pudo crear el nivel: borra unreal/Content/Verrazano/Mapa.umap")

    actores_hism, triangulos = 0, 0
    for pieza, nombre, info, mallas, puestas, con_tono, propios in montaje:
        celdas = {}
        for k, i in enumerate(puestas):
            celdas.setdefault((math.floor(i[0] / 200.0), math.floor(i[1] / 200.0)), []).append((i, propios[k] if propios else None))
        for (cx, cy), grupo in celdas.items():
            transformadas, tonos = [], []
            for i, tono in grupo:
                x, y, z = i[:3]
                giro = i[3] if len(i) > 3 else 0.0
                e = i[4] if len(i) > 4 else 1.0
                ez = i[7] if len(i) > 7 else e                                    # árboles del parque: alto y copa por separado
                cabeceo, alabeo = (i[5], i[6]) if len(i) > 6 else (0.0, 0.0)      # coches en cuesta
                transformadas.append(unreal.Transform(ue(x, y, z), unreal.Rotator(alabeo, cabeceo, -giro), unreal.Vector(e, e, ez)))
                if con_tono or tono:
                    t = tono or TONOS[int(abs(x * 7.31 + y * 3.77)) % len(TONOS)]
                    tonos.append(unreal.LinearColor(*t, 1))
            for malla in mallas:
                a = actores.spawn_actor_from_class(unreal.VInstancias, ue(cx * 200 + 100, cy * 200 + 100, 0))
                a.set_actor_label(f"{pieza}_{malla.get_name()}_{cx}_{cy}")
                a.set_folder_path(pieza)
                a.montar(malla, transformadas, tonos, info.get("colision", "ninguna") != "ninguna",
                         bool(info.get("sombra", True)), float(info.get("distancia_max", 0) or 0))
                actores_hism += 1
        for malla in mallas:
            triangulos += malla.get_num_triangles(0) * len(puestas)

    a = None
    if not hay_agua:
        a = actores.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        a.set_actor_label("Agua_del_estrecho")
        comp = a.static_mesh_component
        comp.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Plane"))
        comp.set_material(0, maestro["agua"])
        comp.set_collision_profile_name("NoCollision")
        comp.set_editor_property("cast_shadow", False)
        a.set_actor_scale3d(unreal.Vector(16000, 16000, 1))

    ambiente(actores, maestro, comunes, a)

    # sombra de contacto: un plano por coche aparcado, 45 cm más grande que él por cada lado
    plano = EAL.load_asset("/Engine/BasicShapes/Plane")
    sombra = plano_sombra(plano, maestro["contacto"])
    for pieza, nombre, info, mallas, puestas, _, _ in montaje:
        if not VEHICULO.search(nombre):
            continue
        caja = mallas[0].get_bounding_box()
        largo, ancho = caja.max.x - caja.min.x, caja.max.y - caja.min.y
        celdas = {}
        for i in puestas:
            celdas.setdefault((math.floor(i[0] / 200.0), math.floor(i[1] / 200.0)), []).append(unreal.Transform(
                ue(i[0], i[1], i[2] + 0.03), unreal.Rotator(0, 0, -(i[3] if len(i) > 3 else 0)), unreal.Vector((largo + 90) / 100, (ancho + 90) / 100, 1)))
        for (cx, cy), lista_s in celdas.items():
            s = actores.spawn_actor_from_class(unreal.VInstancias, ue(cx * 200 + 100, cy * 200 + 100, 0))
            s.set_actor_label(f"sombra_{nombre}_{cx}_{cy}")
            s.set_folder_path("sombras")
            s.montar(sombra, lista_s, [], False, False, 160.0)

    inicio = (40.0, 30.0)
    z = suelo_en(*inicio)
    mira = math.degrees(math.atan2(-269 - inicio[1], -366 - inicio[0]))
    actores.spawn_actor_from_class(unreal.PlayerStart, ue(inicio[0], inicio[1], z + 1.3), unreal.Rotator(0, 0, -mira))

    matas = [m for n in ("mata_cerca_a", "mata_cerca_b", "mata_lejos_a", "mata_lejos_b") for m in mallas_de(f"{JUEGO}/Piezas/cesped/M/{n}")]
    if len(matas) == 4:
        cesped = actores.spawn_actor_from_class(unreal.VHierba, unreal.Vector(0, 0, 0))
        cesped.set_editor_property("mallas", matas)
    else:
        decir(f"AVISO césped de cerca: {len(matas)} mallas de 4")

    trafico = actores.spawn_actor_from_class(unreal.VTrafico, unreal.Vector(0, 0, 0))
    trafico.set_editor_property("mallas", vehiculos)
    trafico.set_editor_property("pesos", pesos)
    trafico.set_editor_property("sombra", sombra)
    if not vehiculos:
        decir("AVISO ninguna pieza trae todavía vehículos: no habrá tráfico")

    ondas = sonidos()
    if ondas:
        actores.spawn_actor_from_class(unreal.VSonido, unreal.Vector(0, 0, 0)).set_editor_property("sonidos", ondas)
    REGISTRO.write_text(json.dumps(REG), encoding="utf-8")

    if not niveles.save_current_level():
        raise RuntimeError("no se pudo guardar el nivel")
    decir(f"MAPA GUARDADO: {len(lista)} piezas, {nuevas} mallas reimportadas, {actores_hism} actores instanciados, "
          f"{len(vehiculos)} modelos en el tráfico, {triangulos / 1e6:.2f} M de triángulos colocados (nivel 0)")


if os.environ.get("VERRAZANO_TODO"):
    REG = {}
else:
    try:
        REG = leer(REGISTRO)
    except Exception:
        REG = {}
try:
    main()
finally:
    REGISTRO.write_text(json.dumps(REG), encoding="utf-8")
    (RAIZ / "renders" / "importar.txt").write_text("\n".join(RESUMEN) + "\n", encoding="utf-8")
