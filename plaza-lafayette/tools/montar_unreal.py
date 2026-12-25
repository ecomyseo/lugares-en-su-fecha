"""Importa las piezas exportadas de Blender y monta el nivel jugable /Game/Plaza/Mapa.

Se ejecuta dentro de Unreal: UnrealEditor-Cmd.exe PlazaLafayette.uproject -run=pythonscript -script=<este fichero>
"""
import json
import math

import unreal

ORIGEN = "D:/dev/plaza-lafayette/datos/unreal"
DESTINO = "/Game/Plaza"
M = json.load(open(f"{ORIGEN}/instancias.json", encoding="utf-8"))
EAL = unreal.EditorAssetLibrary


def aviso(*t):
    unreal.log_warning("PLAZA " + " ".join(str(x) for x in t))


def importar(nombre):
    carpeta = f"{DESTINO}/{nombre}"
    if not EAL.does_directory_exist(carpeta):
        t = unreal.AssetImportTask()
        t.filename = f"{ORIGEN}/{nombre}.glb"
        t.destination_path = carpeta
        t.automated = True
        t.save = True
        t.replace_existing = True
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    mallas = []
    for ruta in EAL.list_assets(carpeta, recursive=True):
        a = EAL.load_asset(ruta)
        if isinstance(a, unreal.StaticMesh):
            mallas.append(a)
    if not mallas:
        aviso("SIN MALLAS", nombre)
    for malla in mallas:
        vestir(malla)
    return mallas


def solida(malla):
    cuerpo = malla.get_editor_property("body_setup")
    cuerpo.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(malla)


def ue(x, y, z):
    """Metros de Blender a centímetros de Unreal (glTF invierte el eje Y)."""
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


MEL = unreal.MaterialEditingLibrary
HERRAMIENTAS = unreal.AssetToolsHelpers.get_asset_tools()
TEXTURAS = "D:/dev/plaza-lafayette/datos/tex"


def textura(nombre):
    ruta = f"{DESTINO}/Tex/{nombre}"
    if not EAL.does_asset_exist(ruta):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = f"{TEXTURAS}/{nombre}.png", f"{DESTINO}/Tex"
        t.automated = t.save = t.replace_existing = True
        HERRAMIENTAS.import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    # Las baldosas del césped y la tierra cubren mallas grandes con UV repetidas.
    # Conserva sus niveles de detalle para que las briznas y las hojas se vean desde el suelo.
    if nombre in ("cesped", "tierra") and not tex.get_editor_property("never_stream"):
        tex.set_editor_property("never_stream", True)
        if not EAL.save_loaded_asset(tex):
            raise RuntimeError(f"No se pudo guardar la textura de detalle: {ruta}")
    return tex


def material_base(nombre, hoja):
    """Material propio, válido en mallas instanciadas. `hoja`: recortado y con luz a través."""
    ruta = f"{DESTINO}/Mat/{nombre}"
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    m = HERRAMIENTAS.create_asset(nombre, f"{DESTINO}/Mat", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_instanced_static_meshes", True)
    if hoja:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        m.set_editor_property("two_sided", True)

    def nodo(clase, y, **props):
        n = MEL.create_material_expression(m, clase, -600, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    tex = nodo(unreal.MaterialExpressionTextureSampleParameter2D, 0, parameter_name="Textura",
               texture=EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    color = nodo(unreal.MaterialExpressionVectorParameter, 250, parameter_name="Color",
                 default_value=unreal.LinearColor(1, 1, 1, 1))
    mezcla = nodo(unreal.MaterialExpressionMultiply, 120)
    MEL.connect_material_expressions(tex, "RGB", mezcla, "A")
    MEL.connect_material_expressions(color, "", mezcla, "B")
    MEL.connect_material_property(mezcla, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for param, prop, y in (("Rugosidad", unreal.MaterialProperty.MP_ROUGHNESS, 400),
                           ("Metal", unreal.MaterialProperty.MP_METALLIC, 500)):
        n = nodo(unreal.MaterialExpressionScalarParameter, y, parameter_name=param, default_value=0.0)
        MEL.connect_material_property(n, "", prop)
    if hoja:
        MEL.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
        MEL.connect_material_property(mezcla, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


OPACO, HOJA = material_base("M_Opaco", False), material_base("M_Hoja", True)
# hojas y briznas modeladas como láminas: se tienen que ver por las dos caras
DOBLE = material_base("M_Doble", False)
DOBLE.set_editor_property("two_sided", True)
MEL.recompile_material(DOBLE)
EAL.save_loaded_asset(DOBLE)
LAMINAS = ("hoja_baja", "hoja_seca", "hoja_seca_clara", "brizna", "seto", "seto_claro", "hoja_palma")
INSTANCIAS = {}
APAGADOS = []


def material_de(nombre):
    d = M["materiales"].get(nombre)
    if d is None:
        return None
    if nombre in INSTANCIAS:
        return INSTANCIAS[nombre]
    ruta = f"{DESTINO}/Mat/MI_{nombre}"
    mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else HERRAMIENTAS.create_asset(
        f"MI_{nombre}", f"{DESTINO}/Mat", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, HOJA if d["hoja"] else DOBLE if nombre in LAMINAS else OPACO)
    if d["textura"]:
        MEL.set_material_instance_texture_parameter_value(mi, "Textura", textura(d["textura"]))
    color = [c * 0.55 for c in d["color"]] if d["hoja"] else d["color"]     # hojas más oscuras, como en las capturas
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", d["rugoso"])
    MEL.set_material_instance_scalar_parameter_value(mi, "Metal", d["metal"])
    EAL.save_loaded_asset(mi)
    INSTANCIAS[nombre] = mi
    return mi


def vestir(malla):
    for i, hueco in enumerate(malla.get_editor_property("static_materials")):
        nombre = str(hueco.get_editor_property("imported_material_slot_name") or hueco.get_editor_property("material_slot_name"))
        mi = material_de(nombre.split(".")[0]) or material_de(nombre.rsplit("_", 1)[0])
        if mi:
            malla.set_material(i, mi)
        else:
            aviso("SIN MATERIAL", malla.get_name(), nombre)
    # sin Nanite: en esta gráfica se ve la malla de reserva, simplificada (columnas retorcidas, ventanas borradas)
    nanite = malla.get_editor_property("nanite_settings")
    if nanite.get_editor_property("enabled"):
        nanite.set_editor_property("enabled", False)
        malla.set_editor_property("nanite_settings", nanite)
        APAGADOS.append(malla.get_name())
    EAL.save_loaded_asset(malla)


niveles = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
subobjetos = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
if EAL.does_asset_exist(f"{DESTINO}/Mapa"):
    EAL.delete_asset(f"{DESTINO}/Mapa")
if not niveles.new_level(f"{DESTINO}/Mapa"):
    # sin esto se montaría sobre un nivel sin nombre y no se guardaría nada
    raise RuntimeError("No se pudo crear el nivel: borra antes unreal/Content/Plaza/Mapa.umap")

# ---- geometría fija: suelo, edificios y monumentos
fijas = importar("estatico")
aviso("FIJAS", len(fijas))
for malla in fijas:
    solida(malla)
    a = actores.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    a.static_mesh_component.set_static_mesh(malla)
    a.set_actor_label(malla.get_name())
    if "toldo" in malla.get_name():
        c = malla.get_bounding_box()
        aviso("TOLDO centro Y", (c.min.y + c.max.y) / 2, "(debe ser positivo)")


def instanciados(etiqueta, malla, transformaciones, choque, sombra=True):
    actor = actores.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    actor.set_actor_label(etiqueta)
    raiz = subobjetos.k2_gather_subobject_data_for_instance(actor)[0]
    nuevo, fallo = subobjetos.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=raiz, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    dato = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(nuevo)
    comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(dato)
    comp.set_static_mesh(malla)
    comp.set_collision_profile_name("BlockAll" if choque else "NoCollision")
    comp.set_editor_property("cast_shadow", sombra)
    comp.add_instances(transformaciones, False, True)
    if etiqueta.startswith(("hierba", "hojarasca", "mata_seto")):       # menudencias: de lejos no se ven y cuestan
        comp.set_cull_distances(3000, 4000)
    aviso(etiqueta, comp.get_instance_count())


for nombre, info in M["plantillas"].items():
    arboles = M["instancias"].get(nombre, [])
    if not arboles:
        continue
    malla = importar(info["malla"])[0]
    menudo = nombre.startswith(("hierba", "hojarasca", "mata_seto"))
    choque = not (menudo or nombre.startswith("aspidistra"))
    if choque:
        solida(malla)
    instanciados(nombre, malla,
                 [unreal.Transform(ue(x, y, z), unreal.Rotator(0, 0, -math.degrees(g)), unreal.Vector(sx, sy, sz))
                  for x, y, z, g, sx, sy, sz in arboles], choque, sombra=not menudo)

# ---- árboles: madera propia de cada uno y sus copas
for nombre in M["madera"]:
    for malla in importar(nombre):
        a = actores.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        a.static_mesh_component.set_static_mesh(malla)
        a.set_actor_label(nombre)
        if "troncos" in nombre:          # solo los troncos estorban el paso
            solida(malla)
        else:
            a.static_mesh_component.set_collision_profile_name("NoCollision")
TARJETAS = {e: importar("hoja_" + e)[0] for e in ("roble", "magnolia", "platano", "copa")}
for clave, hojas in M["follaje"].items():
    instanciados("copas_" + clave, TARJETAS[clave.split("_")[0]],
                 [unreal.Transform(ue(x, y, z), unreal.Rotator(math.degrees(rx), math.degrees(ry), -math.degrees(rz)),
                                   unreal.Vector(e, e, e)) for x, y, z, rx, ry, rz, e in hojas], False)

# ---- luz, cielo y salida
sol = actores.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000),
                                     unreal.Rotator(0, -53, -123))      # el mismo sol que en Blender: desde el sureste
luz = sol.get_component_by_class(unreal.DirectionalLightComponent)
luz.set_editor_property("intensity", 6.0)
luz.set_editor_property("atmosphere_sun_light", True)
luz.set_editor_property("dynamic_shadow_distance_movable_light", 9000.0)
luz.set_editor_property("dynamic_shadow_cascades", 3)
sol.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
actores.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
cielo = actores.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 2000))
sl = cielo.get_component_by_class(unreal.SkyLightComponent)
sl.set_editor_property("real_time_capture", False)
sl.set_editor_property("intensity", 2.6)
sl.set_editor_property("light_color", unreal.Color(r=255, g=236, b=205, a=255))    # el cielo solo teñía de azul las sombras
cielo.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
niebla = actores.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
niebla.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.005)

revelado = actores.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
revelado.set_editor_property("unbound", True)
ajustes = revelado.get_editor_property("settings")
for clave, valor in (("auto_exposure_bias", 0.3), ("motion_blur_amount", 0.0), ("vignette_intensity", 0.2)):
    ajustes.set_editor_property("override_" + clave, True)
    ajustes.set_editor_property(clave, valor)
revelado.set_editor_property("settings", ajustes)

sx, sy = -60.0, -49.0      # esquina suroeste, junto al cartel
actores.spawn_actor_from_class(unreal.PlayerStart, ue(sx - 4, sy - 2, 1.2),
                               unreal.Rotator(0, 0, math.degrees(math.atan2(sy, -sx))))
modo = unreal.load_class(None, "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode.BP_FirstPersonGameMode_C")
editor.get_editor_world().get_world_settings().set_editor_property("default_game_mode", modo)
niveles.save_current_level()
EAL.save_directory(DESTINO)
aviso("NANITE APAGADO EN", len(APAGADOS), "mallas")
aviso("HECHO")
