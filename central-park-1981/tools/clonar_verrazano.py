"""Genera el proyecto de Unreal y las herramientas de Central Park a partir de los de D:/dev/verrazano-1980 (que no se tocan).

    python -X utf8 tools/clonar_verrazano.py          -> unreal/ (C++ y configuración) y tools/ (importar, compilar, empaquetar, juego en vivo, pruebas)

Se puede repetir: lo que mejore en Verrazano (brújula, ratón, grabación, materiales) llega aquí al volver a lanzarlo. Lo propio de Central Park está
en las listas de abajo; cada cadena tiene que aparecer una sola vez en el original o el guion se para. Solo escribe los ficheros que cambian.
"""
import re
import shutil
import subprocess
from pathlib import Path

VIEJO, NUEVO = Path("D:/dev/verrazano-1980"), Path("D:/dev/central-park-1981")
FUENTE = "unreal/Source/Verrazano1980/"

# ------------------------------------------------------------------ lo propio de Central Park
RECORTAR = """// zona jugable: de la calle 59 a la 85 y de Central Park West a la Quinta, girada 28,9 grados con la cuadrícula de Manhattan
static FVector2D Recortar(double X, double Y, double Margen)
{
	const FVector2D U(0.483282, 0.875465), W(0.875465, -0.483282);
	const double A = FMath::Clamp(X * U.X + Y * U.Y, -1075.0 + Margen, 1075.0 - Margen);
	const double B = FMath::Clamp(X * W.X + Y * W.Y, -465.0 + Margen, 465.0 - Margen);
	return U * A + W * B;
}
"""
CAMBIOS = {
    FUENTE + "VHud.cpp": [
        ("// El mapa (tools/preparar_datos.py) cubre de -900 a 900 m en los dos ejes, norte arriba.\nstatic constexpr double MEDIO_MAPA = 900.0;\nstatic constexpr float DESVIO_CUADRICULA = 0.63f;",
         "// El mapa (tools/preparar_datos.py) cubre de -1.200 a 1.200 m en los dos ejes, norte arriba.\nstatic constexpr double MEDIO_MAPA = 1200.0;\nstatic constexpr float DESVIO_CUADRICULA = 0.67f;"),
        ("se aparta 0,63 grados", "se aparta 0,67 grados"),
    ],
    FUENTE + "VDatos.h": [
        ("	bool HaySuelo() const { return Rejilla.Num() > 0; }\n",
         "	bool HaySuelo() const { return Rejilla.Num() > 0; }\n	/** Cota de la lámina de agua en ese punto, en metros; -1000 donde no hay. */\n	float Agua(double X, double Y) const;\n"),
        ("	float Medio = 0.f;\n", "	float Medio = 0.f;\n	TArray<float> Laminas;\n	int32 LadoAgua = 0;\n	float MedioAgua = 0.f;\n"),
    ],
    FUENTE + "VDatos.cpp": [
        ("	if (const TSharedPtr<FJsonObject> C = LeerJson(TEXT(\"calles.json\")))\n",
         "	if (FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir() / TEXT(\"Datos/agua.bin\"))) && Bytes.Num() > 8)\n	{\n"
         "		FMemory::Memcpy(&LadoAgua, Bytes.GetData(), 4);\n		FMemory::Memcpy(&MedioAgua, Bytes.GetData() + 4, 4);\n"
         "		if (LadoAgua > 1 && Bytes.Num() == 8 + LadoAgua * LadoAgua * 4)\n		{\n			Laminas.SetNumUninitialized(LadoAgua * LadoAgua);\n"
         "			FMemory::Memcpy(Laminas.GetData(), Bytes.GetData() + 8, LadoAgua * LadoAgua * 4);\n		}\n	}\n"
         "	if (Laminas.Num() == 0) UE_LOG(LogTemp, Warning, TEXT(\"VERRAZANO sin láminas de agua\"));\n\n"
         "	if (const TSharedPtr<FJsonObject> C = LeerJson(TEXT(\"calles.json\")))\n"),
        ("static double DistanciaALinea(",
         "float FVDatos::Agua(double X, double Y) const\n{\n	if (Laminas.Num() == 0) return -1000.f;\n"
         "	const int32 C = FMath::FloorToInt32((X + MedioAgua) / (2.0 * MedioAgua) * LadoAgua), F = FMath::FloorToInt32((MedioAgua - Y) / (2.0 * MedioAgua) * LadoAgua);\n"
         "	return C < 0 || F < 0 || C >= LadoAgua || F >= LadoAgua ? -1000.f : Laminas[F * LadoAgua + C];\n}\n\nstatic double DistanciaALinea("),
        ('return TEXT("Puente Verrazano-Narrows");', 'return TEXT("Puente");'),
        ('return TEXT("Bajo el puente Verrazano-Narrows");', 'return TEXT("Bajo el puente");'),
        ("double Menor = 18.0;", "double Menor = 9.0;"),
    ],
    FUENTE + "VJuego.cpp": [
        ("static constexpr double LIMITE = 707.0;        // zona jugable, metros\nstatic constexpr double LIMITE_PUENTE = 2350.0; // el tablero llega a Staten Island\n", RECORTAR),
        ("	if (FMath::Abs(L.X) > LIMITE || FMath::Abs(L.Y) > LIMITE) return false;\n", "	if (FVector2D::DistSquared(Recortar(L.X, L.Y, 0.0), L) > 1.0e-4) return false;\n"),
        ("	if (Datos.HaySuelo() && Terreno < 0.35) return false;\n", "	const double Lamina = Datos.Agua(L.X, L.Y);\n	if (Terreno < Lamina) return false;\n"),
        ("if (Golpe.ImpactNormal.Z < 0.7 || (Datos.HaySuelo() && Golpe.ImpactPoint.Z / 100.0 < 0.35)) return false;",
         "if (Golpe.ImpactNormal.Z < 0.7 || Golpe.ImpactPoint.Z / 100.0 < Lamina) return false;"),
        ("	const FVector2D Base(FMath::Clamp(L.X, -LIMITE + 2, LIMITE - 2), FMath::Clamp(L.Y, -LIMITE + 2, LIMITE - 2));\n", "	const FVector2D Base = Recortar(L.X, L.Y, 2.0);\n"),
        ("	const double Terreno = Datos.Suelo(L.X, L.Y);\n	const bool bEnAlto = Pies - Terreno > 25.0;\n\n"
         "	const double X = FMath::Clamp(L.X, bEnAlto ? -LIMITE_PUENTE : -LIMITE, LIMITE);\n	const double Y = FMath::Clamp(L.Y, bEnAlto ? -1300.0 : -LIMITE, LIMITE);\n"
         "	if (X != L.X || Y != L.Y)\n	{\n		Jugador->SetActorLocation(FVDatos::AUnreal(X, Y, L.Z),",
         "	const FVector2D R = Recortar(L.X, L.Y, 0.0);\n	if (FVector2D::DistSquared(R, FVector2D(L.X, L.Y)) > 1.0e-4)\n	{\n		Jugador->SetActorLocation(FVDatos::AUnreal(R.X, R.Y, L.Z),"),
        ("	const bool bHundido = Datos.HaySuelo() ? Pies < 0.2 : Pies < -20.0;\n", "	const double Lamina = Datos.Agua(L.X, L.Y);           // en los lagos se vuelve a la orilla\n	const bool bHundido = Pies < Lamina - 0.12;\n"),
        ("(!Datos.HaySuelo() || Pies > 0.5))", "Pies > Lamina + 0.1)"),
    ],
    FUENTE + "VSonido.cpp": [
        ("			if (Datos.Suelo(X, Y) > 0.15) continue;\n			Orilla = FVDatos::AUnreal(X, Y, 0.3);\n",
         "			const float Lamina = Datos.Agua(X, Y);\n			if (Lamina < -100.f) continue;\n			Orilla = FVDatos::AUnreal(X, Y, Lamina + 0.3);\n"),
        # en el parque no hay gaviotas: arrendajos, gorriones, palomas y estorninos por todas partes, y ánades junto a los lagos (tools/aves.py)
        ('StartsWith(TEXT("gaviota"))) Gaviotas.Add(S);\n', 'StartsWith(TEXT("pajaro"))) Gaviotas.Add(S);\n		else if (N.StartsWith(TEXT("pato"))) Patos.Add(S);\n'),
        ("%d sonidos, %d gaviotas,", "%d sonidos, %d pájaros,"),
        ("Azar.FRandRange(5.f, 26.f)", "Azar.FRandRange(1.8f, 8.f)"),
        ("		if (Gaviotas.Num() && DistOrilla < 160.0)\n", "		const bool bPato = Patos.Num() && DistOrilla < 60.0 && Azar.FRand() < 0.22f;\n		const TArray<TObjectPtr<USoundBase>>& Aves = bPato ? Patos : Gaviotas;\n		if (Aves.Num())\n"),
        ("Azar.FRandRange(2500.f, 8000.f)", "bPato ? Azar.FRandRange(300.f, 1200.f) : Azar.FRandRange(900.f, 6000.f)"),
        ("FMath::Lerp(Oyente, bHayOrilla ? Orilla : Oyente, 0.6)", "(bPato ? Orilla : Oyente)"),
        ("Azar.FRandRange(900.f, 3200.f))", "bPato ? 0.f : Azar.FRandRange(150.f, 1100.f))"),
        ("Gaviotas[Azar.RandRange(0, Gaviotas.Num() - 1)]", "Aves[Azar.RandRange(0, Aves.Num() - 1)]"),
        ("Azar.FRandRange(0.35f, 0.7f)", "Azar.FRandRange(0.22f, 0.5f)"),
        ("Atenuar(12, 220, false)", "Atenuar(8, 130, false)"),
    ],
    FUENTE + "VSonido.h": [("TArray<TObjectPtr<USoundBase>> Gaviotas;", "TArray<TObjectPtr<USoundBase>> Gaviotas;\n	UPROPERTY(Transient)\n	TArray<TObjectPtr<USoundBase>> Patos;")],
    FUENTE + "VSombra.h": [
        ("(27/10/1980, 15:15)", "(24/10/1981, 15:15)"),
        ("FVector Centro = FVector(-150, -110, 20);", "FVector Centro = FVector(0, 0, 25);"),
        ("double Ancho = 1900.0;", "double Ancho = 1560.0;"),
        ("double Alto = 1150.0;", "double Alto = 1400.0;"),
    ],
    "unreal/Config/DefaultGame.ini": [("Description=Fort Hamilton y el puente Verrazano-Narrows, octubre de 1980", "Description=Central Park, Nueva York, octubre de 1981")],
    "unreal/Verrazano1980.uproject": [("Fort Hamilton y el puente Verrazano-Narrows en 1980", "Central Park en octubre de 1981")],
    "tools/importar_unreal.py": [
        ('s.set_actor_label("Sol_27oct1980_1515")', 's.set_actor_label("Sol_24oct1981_1515")'),
        ("inicio = (40.0, 30.0)", "inicio = (-62.0, -430.0)                  # al sur del Mall, mirando hacia Bethesda"),
        ("math.atan2(-269 - inicio[1], -366 - inicio[0])", "math.atan2(-210 - inicio[1], 15 - inicio[0])"),
        ('ruidos = textura(ST / "grietas.png", propias, "mascara")',
         'ruidos = textura(DATOS / "grietas.png", propias, "mascara")\n    reflejo = textura(DATOS / "reflejo.png", propias, "capa")'),
        ('ST = SALIDA / "suelo" / "tex"', 'ST = DATOS / "base"                    # las capas de los maestros; cada suelo trae las suyas'),
        ('("fondo", unreal.LinearColor(0.052, 0.074, 0.064, 0))):', '("fondo", unreal.LinearColor(0.040, 0.046, 0.024, 0))):'),
        ('al_canal(codigo(nodo, HLSL.AGUA, FL3, entradas), "MP_EMISSIVE_COLOR")',
         'entradas.append(("Re", objeto(nodo, "Reflejo", reflejo, COL), ""))\n        al_canal(codigo(nodo, LAGO.lago(HLSL.AGUA), FL3, entradas), "MP_EMISSIVE_COLOR")'),
        ("import materiales_hlsl as HLSL\n", "import lago_hlsl as LAGO\nimport materiales_hlsl as HLSL\n"),
        ("importlib.reload(HLSL)\n", "importlib.reload(HLSL)\nimportlib.reload(LAGO)\n"),
        ('+ Path(HLSL.__file__).read_text(encoding="utf-8")', '+ Path(HLSL.__file__).read_text(encoding="utf-8") + Path(LAGO.__file__).read_text(encoding="utf-8")'),
    ],
    "tools/materiales_hlsl.py": [],
    "tools/hlsl_vidrio.py": [],
    "tools/compilar.py": [],
    "tools/empaquetar.py": [],
    "tools/juego.py": [],
    "tools/vivo.py": [],
    "tools/mudo.ps1": [],
    "tools/capturar_unreal.py": [],
    "tools/medir_fps.py": [],
    "tools/probar_grabacion.py": [
        ("más 0,63 grados", "más 0,67 grados"),
        ("""RUMBOS = [("1 N", [-185, -112], 1.65, [-185, 388, 8]), ("91 E", [-185, -112], 1.65, [315, -112, 8]), ("181 S", [-185, -112], 1.65, [-185, -612, 8]),
          ("271 O", [-185, -112], 1.65, [-685, -112, 8]), ("67 NE, en el puente", [-600, -365], 83, [-370, -264.6, 85])]""",
         """RUMBOS = [("1 N", [-62, -430], 1.65, [-62, 70, 8]), ("91 E", [-62, -430], 1.65, [438, -430, 8]), ("181 S", [-62, -430], 1.65, [-62, -930, 8]),
          ("271 O", [-62, -430], 1.65, [-562, -430, 8]), ("30 NE, a lo largo del parque", [-62, -430], 1.65, [180, 7, 8])]"""),
        ('nombre="inicio", pos=[-185, -112], base="terreno", altura=1.7, mira=[-300, -250, 20]', 'nombre="inicio", pos=[-62, -430], base="terreno", altura=1.7, mira=[15, -210, 6]'),
        ("pos=[-185, -112], altura=1.65, mira=[-150, -230, 5]", "pos=[-62, -430], altura=1.65, mira=[15, -210, 5]"),
    ],
    "tools/cielo.py": [("el del 27/10/1980 a las 15:15", "el del 24/10/1981 a las 15:15")],
}
# el mapa de zona cubre ±1.300 m en vez de ±768
ZONA = {"tools/materiales_hlsl.py": 3, "tools/hlsl_vidrio.py": 1}
IGUALES = [FUENTE + n for n in ("VGrabacion.cpp", "VGrabacion.h", "VHerramientas.cpp", "VHerramientas.h", "VHierba.cpp", "VHierba.h", "VHud.h", "VInstancias.cpp",
                                "VInstancias.h", "VJuego.h", "VJugador.cpp", "VJugador.h", "VSombra.cpp", "VTrafico.cpp", "VTrafico.h",
                                "Verrazano1980.Build.cs", "Verrazano1980.cpp")] + [
    "unreal/Source/Verrazano1980.Target.cs", "unreal/Source/Verrazano1980Editor.Target.cs", "unreal/Config/DefaultEngine.ini", "unreal/Config/DefaultInput.ini"]


def generales(t):
    for viejo, nuevo in (("D:/dev/verrazano-1980_dl", "\x01"), ("D:/dev/verrazano-1980", "D:/dev/central-park-1981"), ("\x01", "D:/dev/verrazano-1980_dl"),
                         ("Verrazano 1980", "Central Park 1981"), ("Verrazano1980", "CentralPark1981"), ("VERRAZANO", "CENTRALPARK"), ("Verrazano", "CentralPark")):
        t = t.replace(viejo, nuevo)
    return t


def escribir(destino, datos):
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists() and destino.read_bytes() == datos:
        return 0
    destino.write_bytes(datos)
    return 1


def main():
    nuevos = 0
    for ruta in list(CAMBIOS) + IGUALES:
        crudo = (VIEJO / ruta).read_bytes()
        crlf = b"\r\n" in crudo
        t = crudo.decode("utf-8-sig" if crudo.startswith(b"\xef\xbb\xbf") else "utf-8").replace("\r\n", "\n")
        for viejo, nuevo in CAMBIOS.get(ruta, []):
            if t.count(viejo) != 1:
                raise SystemExit(f"{ruta}: {t.count(viejo)} veces en lugar de una: {viejo[:90]!r}")
            t = t.replace(viejo, nuevo)
        if ruta in ZONA:
            n = len(re.findall(r"768\.0\) / 1536\.0", t))
            if n != ZONA[ruta]:
                raise SystemExit(f"{ruta}: la zona aparece {n} veces, esperaba {ZONA[ruta]}")
            t = t.replace("768.0) / 1536.0", "1300.0) / 2600.0")
        t = generales(t)
        datos = (t.replace("\n", "\r\n") if crlf else t).encode("utf-8")
        nuevos += escribir(NUEVO / generales(ruta), (b"\xef\xbb\xbf" if crudo.startswith(b"\xef\xbb\xbf") else b"") + datos)
    print(f"{len(CAMBIOS) + len(IGUALES)} ficheros, {nuevos} escritos")

    # lo que no cambia: olas pequeñas, ruidos, texturas lisas y matas de césped (hechas para Verrazano con fuentes libres)
    dat, vdat = NUEVO / "datos/unreal", VIEJO / "datos/unreal"
    dat.mkdir(parents=True, exist_ok=True)
    for n in ("mar.json", "mar_a.bin", "mar_b.bin", "agua_n.png", "nubes.png", "blanco.png", "plana_n.png"):
        if not (dat / n).exists():
            shutil.copy(vdat / n, dat / n)
    if not (dat / "grietas.png").exists():
        shutil.copy(VIEJO / "salida/suelo/tex/grietas.png", dat / "grietas.png")
    (dat / "base").mkdir(exist_ok=True)
    for n in ("hojas", "hojas_n", "tapa", "tapa_n", *(c + s for c in ("asf_a", "asf_b", "hor_a", "hor_b") for s in ("", "_n", "_r"))):
        if not (dat / "base" / f"{n}.png").exists():
            shutil.copy(VIEJO / f"salida/suelo/tex/{n}.png", dat / "base" / f"{n}.png")
    if not (NUEVO / "salida/cesped").exists():
        shutil.copytree(VIEJO / "salida/cesped", NUEVO / "salida/cesped")

    # los intermedios de la compilación, en el disco rápido
    enlace, real = NUEVO / "unreal/Intermediate", Path.home() / "AppData/Local/CentralPark1981/Intermediate"
    if not enlace.exists():
        real.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace), str(real)], stdin=subprocess.DEVNULL, check=True)
        print("intermedios en", real)


if __name__ == "__main__":
    main()
