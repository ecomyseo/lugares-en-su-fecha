"""Medidas y silueta de cada vehículo (metros; x hacia el morro, z desde el suelo).

Largo, ancho, alto y batalla: datos/epoca1980.json (seguro=false salvo autobuses). Los modelos que no vienen allí
(Checker, escarabajo, step van) usan las cifras habituales de catálogo: también seguro=false.
  techo  = perfil superior de la carrocería baja [(t, z)], t = 0 en la cola y 1 en el morro
  inv    = montantes del habitáculo de atrás adelante [(t_abajo, t_arriba)], seg = material entre cada dos
           (g cristal, p chapa, v vinilo)
"""

CELDAS = {}
_x = _y = _fila = 0
for _n, _w, _h in (
        [(f"placa{i}", 256, 128) for i in range(8)]
        + [(n, 64, 64) for n in ("goma", "banda_blanca", "negro", "blanco", "vinilo", "azul_bus", "rojo", "ambar")]
        + [("bajos", 64, 64), ("gris", 64, 64), ("faro_cuad", 96, 96), ("faro_red", 96, 96),
           ("piloto", 96, 96), ("piloto_amb", 96, 96), ("lamas", 128, 64)]
        + [("rejilla_h", 256, 64), ("rejilla_v", 256, 64), ("rejilla_c", 256, 64), ("damero", 256, 64), ("numero", 256, 64)]
        + [("policia", 256, 64), ("taxi", 256, 64), ("nyc", 512, 64), ("destino", 512, 64), ("destino2", 512, 64),
           ("reparto", 512, 64), ("madera", 512, 96), ("acanalado", 512, 96)]):
    if _x + _w > 1024:
        _x, _y, _fila = 0, _y + _fila, 0
    CELDAS[_n] = (_x, _y, _w, _h)
    _x, _fila = _x + _w, max(_fila, _h)
assert _y + _fila <= 1024, "no cabe el atlas de detalle"


def sedan(L, W, H, bat, **k):
    """Tres cuerpos americano: maletero, habitáculo, capó largo."""
    m = dict(L=L, W=W, H=H, bat=bat, eje_t=-0.06, r=0.345, sill=0.30, medio=0.62, corona=0.03,
             techo=[(0, 0.90), (0.015, 0.97), (0.22, 0.99), (0.30, 0.98), (0.66, 0.96), (0.70, 0.96), (0.975, 0.87), (1, 0.82)],
             inv=[(0.215, 0.305), (0.30, 0.345), (0.335, 0.37), (0.475, 0.475), (0.495, 0.49), (0.645, 0.565), (0.67, 0.58)],
             seg="ppgpgp", zr=H, tumbo=0.17, redondeo=0.04, faros="cuad4", rejilla="rejilla_h", pilotos="anchos",
             puertas=[], manillas=[], placa=0, cromado=True, vierteaguas=True, banda=True, antena=True)
    m.update(k)
    return m


MODELOS = {
    "coche_caprice": sedan(5.39, 1.93, 1.42, 2.95, placa=0),
    "coche_ltd": sedan(5.31, 1.97, 1.39, 2.90, placa=1, rejilla="rejilla_v", pilotos="bloques",
                       techo=[(0, 0.93), (0.01, 0.99), (0.24, 1.0), (0.66, 0.97), (0.70, 0.96), (0.99, 0.89), (1, 0.85)],
                       inv=[(0.22, 0.27), (0.275, 0.31), (0.34, 0.355), (0.48, 0.475), (0.50, 0.49), (0.65, 0.575), (0.672, 0.59)],
                       seg="pgppgp", tumbo=0.15),
    "coche_cutlass": sedan(5.08, 1.82, 1.36, 2.75, placa=2, rejilla="rejilla_c", pilotos="bloques", medio=0.58,
                           techo=[(0, 0.82), (0.03, 0.91), (0.20, 0.96), (0.33, 0.93), (0.64, 0.93), (0.80, 0.90), (0.97, 0.80), (1, 0.74)],
                           inv=[(0.20, 0.30), (0.30, 0.345), (0.34, 0.37), (0.415, 0.42), (0.625, 0.545), (0.65, 0.56)],
                           seg="vvgvg", vinilo=True, manillas_n=1),
    "coche_nova": sedan(4.99, 1.83, 1.35, 2.82, placa=3, faros="red2", pilotos="bloques", r=0.33,
                        techo=[(0, 0.85), (0.02, 0.93), (0.18, 0.96), (0.66, 0.93), (0.70, 0.93), (0.97, 0.83), (1, 0.77)],
                        inv=[(0.17, 0.30), (0.26, 0.355), (0.30, 0.38), (0.465, 0.47), (0.49, 0.49), (0.645, 0.565), (0.668, 0.58)],
                        seg="ppgpgp"),
    "coche_familiar": sedan(5.45, 2.01, 1.45, 2.90, placa=4, rejilla="rejilla_c", pilotos="altos", madera=True, baca=True,
                            inv=[(0.012, 0.035), (0.04, 0.065), (0.225, 0.225), (0.245, 0.245), (0.475, 0.475), (0.495, 0.49),
                                 (0.645, 0.565), (0.67, 0.58)],
                            seg="pgpgpgp",
                            techo=[(0, 0.95), (0.01, 0.99), (0.66, 0.96), (0.70, 0.96), (0.975, 0.87), (1, 0.82)]),
    "coche_compacto": sedan(4.10, 1.62, 1.36, 2.40, placa=5, r=0.30, faros="red2", rejilla="rejilla_h", pilotos="bloques",
                            medio=0.60, sill=0.28,
                            techo=[(0, 0.80), (0.02, 0.90), (0.20, 0.92), (0.66, 0.90), (0.72, 0.89), (0.96, 0.78), (1, 0.72)],
                            inv=[(0.17, 0.25), (0.245, 0.30), (0.29, 0.33), (0.46, 0.46), (0.485, 0.48), (0.655, 0.565), (0.685, 0.585)],
                            seg="ppgpgp", tumbo=0.15),
    "coche_escarabajo": dict(L=4.07, W=1.55, H=1.50, bat=2.40, eje_t=-0.015, r=0.32, sill=0.34, medio=0.60, corona=0.09,
                             techo=[(0, 0.52), (0.04, 0.72), (0.12, 0.88), (0.22, 0.96), (0.62, 0.97), (0.70, 0.96), (0.82, 0.90),
                                    (0.92, 0.77), (0.98, 0.62), (1, 0.52)],
                             inv=[(0.12, 0.235), (0.22, 0.29), (0.36, 0.375), (0.405, 0.42), (0.57, 0.545), (0.625, 0.575), (0.68, 0.60)],
                             alto_inv=[1.25, 1.39, 1.475, 1.49, 1.47, 1.44, 1.38],
                             seg="pgpggp", zr=1.50, tumbo=0.20, redondeo=0.14, faros="aletas", rejilla=None, pilotos="chicos",
                             puertas=[], manillas=[], placa=6, cromado=True, vierteaguas=True, banda=False, antena=False,
                             aletas=True, ancho_caja=0.80, lamas_atras=True),
    "taxi_checker": sedan(5.15, 1.93, 1.60, 3.05, placa=7, faros="red2", rejilla="rejilla_h", pilotos="chicos", r=0.36,
                          sill=0.34, medio=0.72, corona=0.08, redondeo=0.12, esmalte="veh_esmalte_taxi", damero=True,
                          rotulo_taxi=True, tumbo=0.14,
                          techo=[(0, 0.84), (0.03, 1.0), (0.18, 1.08), (0.30, 1.06), (0.66, 1.05), (0.73, 1.08), (0.96, 1.0), (1, 0.88)],
                          inv=[(0.19, 0.255), (0.27, 0.30), (0.31, 0.33), (0.47, 0.47), (0.49, 0.49), (0.655, 0.60), (0.685, 0.62)],
                          seg="ppgpgp", zr=1.60),
    "vehic_patrulla": sedan(5.59, 1.97, 1.38, 3.00, placa=1, rejilla="rejilla_c", pilotos="anchos",
                            esmalte="veh_esmalte_policia", policia=True, techo_blanco=True, zr=1.38),
    "furgon_econoline": dict(L=4.75, W=2.02, H=2.05, bat=3.15, eje_t=0.02, r=0.36, sill=0.40, medio=0.85, corona=0.02,
                             techo=[(0, 1.22), (0.01, 1.24), (0.78, 1.24), (0.86, 1.20), (0.97, 1.05), (1, 0.98)],
                             inv=[(0.008, 0.015), (0.03, 0.035), (0.60, 0.60), (0.63, 0.63), (0.79, 0.775), (0.875, 0.80)],
                             seg="pppgp", zr=2.05, tumbo=0.06, redondeo=0.05, faros="red2", rejilla="rejilla_h",
                             pilotos="altos", puertas=[], manillas=[], placa=2, cromado=True, vierteaguas=True, banda=True,
                             antena=True, visera_luces=False),
    "camion_reparto": dict(L=6.50, W=2.35, H=2.90, bat=3.80, eje_t=-0.02, r=0.42, sill=0.55, medio=1.0, corona=0.02,
                           techo=[(0, 1.55), (0.005, 1.56), (0.84, 1.56), (0.885, 1.52), (0.985, 1.38), (1, 1.25)],
                           inv=[(0.004, 0.006), (0.015, 0.017), (0.70, 0.70), (0.715, 0.715), (0.835, 0.835), (0.905, 0.875)],
                           seg="pppgp", zr=2.90, tumbo=0.03, redondeo=0.05, faros="red2", rejilla="rejilla_v",
                           pilotos="chicos", puertas=[], manillas=[], placa=3, cromado=False, vierteaguas=False, banda=False,
                           antena=False, rotulo_reparto=True),
    "autobus_gmc": dict(L=12.19, W=2.59, H=3.07, bat=7.24, eje_t=-0.02, r=0.52, sill=0.36, medio=0.95, corona=0.02,
                        techo=[(0, 1.38), (0.004, 1.42), (0.99, 1.42), (1, 1.36)],
                        inv=[(0.004, 0.03)] + [(0.045 + i * 0.0883, 0.028 + i * 0.0883 + 0.028) for i in range(11)]
                            + [(0.978, 0.963)],
                        seg="p" + "g" * 11, zr=3.07, tumbo=0.10, redondeo=0.10, faros="red4", rejilla=None, pilotos="chicos",
                        puertas=[], manillas=[], placa=4, cromado=False, vierteaguas=False, banda=False, antena=False,
                        bus="gmc", panza=0.28),
    "autobus_grumman": dict(L=12.19, W=2.44, H=3.05, bat=7.60, eje_t=-0.03, r=0.52, sill=0.36, medio=0.90, corona=0.01,
                            techo=[(0, 1.36), (0.002, 1.37), (0.997, 1.37), (1, 1.35)],
                            inv=[(0.003, 0.004)] + [(0.035 + i * 0.1024, 0.035 + i * 0.1024) for i in range(10)] + [(0.994, 0.985)],
                            seg="p" + "g" * 10, zr=3.05, tumbo=0.02, redondeo=0.03, faros="cuad4", rejilla=None,
                            pilotos="chicos", puertas=[], manillas=[], placa=5, cromado=False, vierteaguas=False, banda=False,
                            antena=False, bus="grumman", panza=0.05),
}

# juntas de puertas y manillas, dibujadas en el atlas de pintura
for _n, _m in MODELOS.items():
    _L, _s = _m["L"], _m["inv"]
    _zt = max(z for t, z in _m["techo"])

    def _x(t, L=_L):
        return (t - 0.5) * L

    if "bus" in _m:
        _m["puertas"] = [(_x(t), 0.4, _zt) for t in (0.86, 0.945, 0.43, 0.50)]
        continue
    if _n in ("furgon_econoline", "camion_reparto"):
        _ts = (0.63, 0.79, 0.34, 0.52) if _n == "furgon_econoline" else (0.715, 0.84, 0.01, 0.35)
    elif _n == "coche_escarabajo":
        _ts = (0.385, 0.67)
    elif _n == "coche_cutlass":
        _ts = (0.385, 0.66)
    else:
        _ts = (0.30, 0.484, 0.665)
    _m["puertas"] = [(_x(t), _m["sill"] + 0.05, _zt - 0.02) for t in _ts]
    _m["puertas"] += [(_x(0.70), 0.66, _zt), (_x(0.22), 0.66, _zt)]          # capó, aletas, maletero
    _m["bajo_puertas"] = [(_x(min(_ts)), _x(max(_ts)), _m["sill"] + 0.07)]
    _m["manillas"] = [(_x(t) + 0.16, _zt - 0.13) for t in sorted(_ts)[:-1]]

FILAS = {n: i for i, n in enumerate(MODELOS)}
CIVILES = [n for n, m in MODELOS.items() if "bus" not in m and not m.get("esmalte")]
