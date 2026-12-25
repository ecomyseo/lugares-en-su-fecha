"""HLSL de lo que brilla: carrocerías, cromados, lunas de coche con su interior y ventanas de casa con la habitación detrás.

Los reflejos salen de dos fotos panorámicas hechas dentro del propio juego (tools/entorno.py): Ci, el centro de una calle de casas
(x hacia una acera, y a lo largo, z arriba), y Cp, un sitio despejado (ejes del mundo). Entradas en cm, cálculo en metros."""

ENTORNO = """
struct Ent {
  // d en ejes de calle: x > 0 hacia la acera de enfrente, y a lo largo, z arriba; h: altura sobre la calzada; W: distancia a la fachada de enfrente
  float3 calle(TextureCube C, SamplerState s, float3 d, float h, float W, float des, float mip) {
    d.x = max(d.x, 0.03);
    float tp = W / d.x, zt = h + d.z * tp, m = W * 0.5;
    float3 q = float3(m, d.y * tp + des, zt - 1.7);
    if (zt < 0) { float ts = h / max(-d.z, 0.001); q = float3(ts * d.x - m, ts * d.y + des, -1.7); }
    if (zt < 13) q.y = abs(frac(q.y / 56.0) * 2 - 1) * 28.0 - 14.0;          // la calle se repite en espejo cada 28 m
    else q.y -= des;
    return C.SampleLevel(s, normalize(q), mip).rgb;
  }
  float mip(float3 R, float minimo) { return clamp(log2(max(max(length(ddx(R)), length(ddy(R))) * 700.0, 1.0)), minimo, 8.0); }
  float azar(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float2 zona(Texture2D Z, SamplerState s, float2 m) {                       // cota del suelo y altura de lo que hay alrededor
    float2 q = (m + 1300.0) / 2600.0;
    if (any(q < 0.002) || any(q > 0.998)) return float2(0, 0);
    float4 z = Z.SampleLevel(s, q, 0);
    return float2(z.a, z.b) * 64.0;
  }
};
Ent E;
"""

# carrocería, cromados y todo lo demás del coche. La capa brillante refleja la calle; el color de debajo lo ilumina el motor.
# eje: hacia dónde mira el coche; l: punto en ejes del coche (cm); tex.a: pintura que toma el tono; dato: rugosidad, metal y oclusión;
# atlas = 1 en la flota nueva (0: metal y rugosidad fijos); placa: matrícula, distinta en cada coche (suerte)
COCHE = ENTORNO + """
float3 N = normalize(n), V = normalize(v);
float NV = saturate(dot(N, V));
float3 R = reflect(-V, N);
float3 T = normalize(float3(eje.xy, 0.0001)), A = float3(-T.y, T.x, 0);
float2 z0 = E.zona(Zo, ZoSampler, p.xy * 0.01);
bool arriba = abs(p.z * 0.01 - z0.x) > 5;                                    // sobre un tablero
float h = arriba ? 0.9 : clamp(p.z * 0.01 - z0.x, 0.15, 3.2);
float3 q = l * 0.01;

float a = saturate((tex.a - 0.016) / 0.984);
float3 base = tex.rgb * color * lerp(1, tono * lerp(1.0, 1.35, atlas), conTono * lerp(1.0, a, atlas));
Metal = lerp(metalFijo, dato.g, atlas);
Rug = lerp(dato.r * rugFija, dato.r, atlas);
Ao = lerp(1.0, dato.b, atlas);
[branch] if (placa > 0.5) {
  float k = floor(frac(suerte * 13.7) * 31.99);
  base = Ma.SampleGrad(MaSampler, (float2(fmod(k, 4), floor(k / 4)) + clamp(uv, 0.012, 0.988)) / float2(4, 8), ddx(uv) / float2(4, 8), ddy(uv) / float2(4, 8)).rgb;
  Metal = 0; Rug = 0.42;
}

// suciedad de calle: película gris en los bajos y polvo en lo horizontal; cada coche lleva la suya
float mugre = lerp(0.25, 1.0, frac(suerte * 5.31));
float m1 = Gr.Sample(GrSampler, float2(q.x * 0.31 + q.y * 0.17, q.z * 0.42) + suerte * 7.0).b;
float m2 = Gr.Sample(GrSampler, float2(q.x * 0.9, q.y * 0.9 + q.z * 0.6) + suerte * 3.0).a;
float bajos = smoothstep(0.85, 0.12, q.z + (m1 - 0.5) * 0.7);
float polvo = mugre * saturate(bajos * 0.62 + saturate(N.z) * (0.10 + 0.22 * m2) + (m1 - 0.55) * 0.25) * (placa > 0.5 ? 0.5 : 1.0);
base = lerp(base, float3(0.135, 0.122, 0.104), polvo * 0.62);
Rug = lerp(Rug, 0.75, polvo * 0.7);
Metal *= 1 - polvo * 0.55;

float lado = dot(R, A);
float2 z1 = E.zona(Zo, ZoSampler, p.xy * 0.01 + A.xy * sign(lado) * 11.0);
float cerrado = saturate((max(z1.y, z0.y) - 2.5) / 3.0) * (arriba ? 0 : 1);
float k = E.mip(R, lerp(mate, Rug * 7.5, atlas));
float3 c1 = 0, c2 = 0;
[branch] if (cerrado > 0.01) c1 = E.calle(Ci, CiSampler, float3(abs(lado), dot(R, T) * sign(lado + 0.0001), R.z), h, 15.0, dot(p.xy, T.xy) * 0.01, k);
[branch] if (cerrado < 0.99) c2 = Cp.SampleLevel(CpSampler, float3(R.xy, max(R.z, -0.6)), k).rgb;
float3 luz = lerp(c2, c1, cerrado);
float pico = pow(1 - NV, 5) * (1 - Rug * 0.8);
float3 F = lerp(float3(0.045, 0.045, 0.045), lerp(float3(0.66, 0.67, 0.69), max(base, 0.05), atlas), Metal);
F = F + (1 - F) * pico;
float bajo = lerp(saturate(h / 0.35), 1.0, Metal);                           // los bajos no ven el cielo
Reflejo = luz * F * bajo * Ao;
Rug = max(Rug, 0.17);
return lerp(base * (1 - F.g * 0.8), 0.008, Metal);                           // el cromado guarda un resto para el destello del sol
"""

# cristal de coche visto de cerca: reflejo y un velo verdoso; detrás está el interior de verdad. Devuelve la opacidad (mezcla premultiplicada)
CRISTAL = ENTORNO + """
float3 N = normalize(n), V = normalize(v);
float NV = saturate(dot(N, V));
float3 R = reflect(-V, N);
float3 T = normalize(float3(eje.xy, 0.0001)), A = float3(-T.y, T.x, 0);
float2 z0 = E.zona(Zo, ZoSampler, p.xy * 0.01);
bool arriba = abs(p.z * 0.01 - z0.x) > 5;
float h = arriba ? 1.1 : clamp(p.z * 0.01 - z0.x, 0.4, 3.2);
float lado = dot(R, A);
float2 z1 = E.zona(Zo, ZoSampler, p.xy * 0.01 + A.xy * sign(lado) * 11.0);
float cerrado = arriba ? 0 : saturate((max(z1.y, z0.y) - 2.5) / 3.0);
float k = E.mip(R, 0.2);
float3 c1 = 0, c2 = 0;
[branch] if (cerrado > 0.01) c1 = E.calle(Ci, CiSampler, float3(abs(lado), dot(R, T) * sign(lado + 0.0001), R.z), h, 15.0, dot(p.xy, T.xy) * 0.01, k);
[branch] if (cerrado < 0.99) c2 = Cp.SampleLevel(CpSampler, float3(R.xy, max(R.z, -0.6)), k).rgb;
float3 q = l * 0.01;
float m1 = Gr.Sample(GrSampler, float2(q.x + q.y * 0.6, q.z * 1.3) * 0.55 + suerte * 7.0).b;
float polvo = lerp(0.03, 0.13, frac(suerte * 5.31)) * (0.5 + m1);
float F = lerp(0.085, 1, pow(1 - NV, 5));
Reflejo = lerp(c2, c1, cerrado) * F * (1 - polvo * 0.5) + polvo * float3(0.13, 0.125, 0.11) * 0.8;
return saturate(1 - (1 - F) * 0.74 * (1 - polvo));
"""

# las ruedas giran con el coche (giro, en radianes): cubo.xy = centro del buje en el coche (x, z) y cubo.z = 1 en la rueda. Vuelve en ejes del coche
RUEDA = """
if (cubo.z < 0.5) return 0;
float s = sin(giro), c = cos(giro);
float2 r = float2(l.x, l.z) - cubo.xy * 100.0;
float2 g = float2(r.x * c + r.y * s, -r.x * s + r.y * c);
return float3(g.x - r.x, 0, g.y - r.y);
"""

# luna de coche: reflejo, dos aguas de cristal tintado y, detrás, asientos, salpicadero y volante trazados en el espacio del coche.
# l, d: punto y dirección de la mirada en ejes del coche (cm); cab = (x de atrás, x de delante, borde bajo de los cristales, techo) en m; medio: medio ancho
LUNA = ENTORNO + """
struct Dentro {
  float x0, x1, zb, zr, w, lado, filas;
  float caja(float3 p, float3 c, float3 m, float r) { float3 q = abs(p - c) - m + r; return length(max(q, 0)) + min(max(q.x, max(q.y, q.z)), 0) - r; }
  float2 forma(float3 p) {                                                   // distancia y pieza: 1 tapizado, 2 plástico oscuro
    float3 q = p;
    float s;
    [branch] if (filas > 0.5) {                                              // autobús: filas de asientos
      q.x = p.x - x0; q.x = q.x - 0.78 * clamp(round(q.x / 0.78), 1, max(1, floor((x1 - x0) / 0.78) - 2));
      float2 c = float2(abs(abs(q.y) - w * 0.56) , 0);
      s = min(caja(float3(q.x + (q.z - 0.9) * 0.18, c.x, q.z), float3(0, 0, zb - 0.02), float3(0.05, w * 0.33, 0.42), 0.05),
              caja(float3(q.x, c.x, q.z), float3(0.24, 0, zb - 0.38), float3(0.22, w * 0.33, 0.06), 0.05));
      return float2(s, 1);
    }
    float a = x1 - 1.42, b = x0 + 0.42;                                      // respaldos de delante y de atrás
    float inc = (p.z - 0.6) * 0.20;
    s = caja(float3(p.x + inc, abs(p.y) - w * 0.46, p.z), float3(a, 0, 0.80), float3(0.085, w * 0.40, 0.30), 0.075);
    s = min(s, caja(float3(p.x + inc, abs(p.y) - w * 0.46, p.z), float3(a, 0, zb + 0.24), float3(0.055, 0.14, 0.075), 0.05));
    s = min(s, caja(p, float3(a + 0.33, 0, 0.55), float3(0.27, w * 0.88, 0.09), 0.07));
    [branch] if (x1 - x0 > 2.0) {
      s = min(s, caja(float3(p.x + inc, p.y, p.z), float3(b, 0, 0.78), float3(0.09, w * 0.86, 0.27), 0.08));
      s = min(s, caja(p, float3(b + 0.33, 0, 0.55), float3(0.27, w * 0.86, 0.09), 0.07));
    }
    float t = caja(p, float3(x1 - 0.22, 0, zb - 0.09), float3(0.26, w - 0.06, 0.11), 0.06);
    float3 v = p - float3(x1 - 0.60, lado * w * 0.46, zb - 0.01);            // volante
    float eje = dot(v, float3(-0.82, 0, 0.57));
    float rad = length(v - eje * float3(-0.82, 0, 0.57));
    t = min(t, length(float2(rad - 0.19, eje)) - 0.013);
    t = min(t, max(abs(eje) - 0.012, max(abs(dot(v, float3(0, 1, 0))) - 0.19, abs(dot(v, float3(0.57, 0, 0.82))) - 0.02)));
    return s < t ? float2(s, 1) : float2(t, 2);
  }
};
float3 N = normalize(n), V = normalize(v);
float NV = saturate(dot(N, V));
float3 R = reflect(-V, N);
float3 T = normalize(float3(eje.xy, 0.0001)), A = float3(-T.y, T.x, 0);
float2 z0 = E.zona(Zo, ZoSampler, p.xy * 0.01);
bool arriba = abs(p.z * 0.01 - z0.x) > 5;
float h = arriba ? 1.1 : clamp(p.z * 0.01 - z0.x, 0.4, 3.2);
float lado = dot(R, A);
float2 z1 = E.zona(Zo, ZoSampler, p.xy * 0.01 + A.xy * sign(lado) * 11.0);
float cerrado = arriba ? 0 : saturate((max(z1.y, z0.y) - 2.5) / 3.0);
float k = E.mip(R, 0);
float3 a = 0, b = 0;
[branch] if (cerrado > 0.01) a = E.calle(Ci, CiSampler, float3(abs(lado), dot(R, T) * sign(lado + 0.0001), R.z), h, 15.0, dot(p.xy, T.xy) * 0.01, k);
[branch] if (cerrado < 0.99) b = Cp.SampleLevel(CpSampler, float3(R.xy, max(R.z, -0.6)), k).rgb;
float3 fuera = lerp(b, a, cerrado);
float F = lerp(0.075, 1, pow(1 - NV, 5));

// dentro del coche
float3 dentro = float3(0.012, 0.013, 0.014);
float lejos = length(p - ojo) * 0.01;
[branch] if (lejos < 60 && cab.y - cab.x > 0.5) {
  Dentro D;
  D.x0 = cab.x; D.x1 = cab.y; D.zb = cab.z; D.zr = cab.w; D.w = medio; D.lado = -1; D.filas = cab.y - cab.x > 5.5 ? 1 : 0;
  float3 o = l * 0.01, r = normalize(d);
  float3 ir = 1 / float3(abs(r.x) < 0.0001 ? 0.0001 : r.x, abs(r.y) < 0.0001 ? 0.0001 : r.y, abs(r.z) < 0.0001 ? 0.0001 : r.z);
  float3 bajo = float3(cab.x - 0.5, -medio + 0.03, 0.34), alto = float3(cab.y + 0.6, medio - 0.03, cab.w);
  float3 tm = max((bajo - o) * ir, (alto - o) * ir);
  float sale = min(tm.x, min(tm.y, tm.z));
  float t = 0.02; float2 q = float2(1, 0);
  for (int i = 0; i < 20; ++i) { q = D.forma(o + r * t); if (q.x < 0.006 || t > sale) break; t += max(q.x, 0.012); }
  float az = frac(suerte * 7.31);                                            // propio de cada coche y fijo aunque se mueva
  float3 tela = az < 0.3 ? float3(0.055, 0.035, 0.022) : az < 0.5 ? float3(0.018, 0.026, 0.055) : az < 0.7 ? float3(0.085, 0.066, 0.046) : az < 0.85 ? float3(0.020, 0.019, 0.019) : float3(0.070, 0.014, 0.012);
  float3 pt = o + r * min(t, sale);
  float cielo = 0.30 + 0.70 * saturate((pt.z - 0.45) / (cab.w - 0.45));      // cuanto más alto, más luz entra por los cristales
  [branch] if (t < sale && q.x < 0.03) {
    float e = 0.02;
    float3 g = normalize(float3(D.forma(pt + float3(e, 0, 0)).x, D.forma(pt + float3(0, e, 0)).x, D.forma(pt + float3(0, 0, e)).x) - D.forma(pt).x + 0.00001);
    float3 c = q.y < 1.5 ? tela : float3(0.022, 0.022, 0.023);
    dentro = c * cielo * (0.30 + 0.45 * saturate(g.z) + 0.30 * saturate(-dot(g, r))) * 1.5;
  } else if (pt.z > cab.z + 0.02 && pt.z < cab.w - 0.05 && min(abs(frac((pt.x - cab.x) / 1.15) - 0.5), 1) < 0.46) {
    // se ve la calle por los cristales del otro lado
    float3 w = -V; float la = dot(w, A);
    float3 q2 = cerrado > 0.5 ? E.calle(Ci, CiSampler, float3(abs(la), dot(w, T) * sign(la + 0.0001), w.z), 1.2, 9.0, dot(p.xy, T.xy) * 0.01, 2.0)
                              : Cp.SampleLevel(CpSampler, float3(w.xy, max(w.z, -0.5)), 2.0).rgb;
    dentro = q2 * float3(0.52, 0.56, 0.54);
  } else {
    bool techo = pt.z > cab.w - 0.06;
    dentro = (techo ? float3(0.10, 0.095, 0.085) : tela * 0.9) * cielo * (techo ? 0.45 : 0.40);
  }
}
Reflejo = dentro * float3(0.80, 0.86, 0.84) * (1 - F) + fuera * F;
return 0.010;                                                                // velo de polvo: lo ilumina el sol
"""

# ventana de casa: la foto del atlas trae marco y cortinas; en el cristal (rugosidad baja) se añade la habitación y el reflejo de la calle
VENTANA = ENTORNO + """
Reflejo = 0; Brillo = 0.4; Rug = rug;
float cristal = saturate((0.45 - rug) * 6.0);
[branch] if (cristal < 0.02) return base;
float3 N = normalize(n), V = normalize(v);
float3 T = normalize(float3(-N.y, N.x, 0.0001));
float NV = saturate(dot(N, V));
float metro = max(length(ddx(p)), length(ddy(p))) * 0.01;                    // metros por píxel

// cada hoja tiene su origen y su inclinación: se saca de cómo cambia la textura con la pared
float s = dot(p, T);
float2 du = float2(ddx(uv.x), ddy(uv.x)), ds = float2(ddx(s), ddy(s)), dv = float2(ddx(uv.y), ddy(uv.y)), dz = float2(ddx(p.z), ddy(p.z));
float ku = dot(ds, du) / max(dot(du, du), 1e-14), kv = dot(dz, dv) / max(dot(dv, dv), 1e-14);
float2 cel = floor(uv * 16.0), f = uv * 16.0 - cel;
float s0 = s - ku * f.x / 16.0, zc = p.z - kv * f.y / 16.0;                   // esquina de la casilla en la pared
float2 id = round(float2(s0, zc) / 25.0) + cel * 3.0;
float az = E.azar(id), az2 = E.azar(id.yx + 17.0);
float firme = saturate(1.6 - metro * 90.0);
float3 No = normalize(N + (T * (az - 0.5) * 0.030 + float3(0, 0, (az2 - 0.5) * 0.024)) * firme
                      + T * sin(p.z * 0.045 + az * 40) * 0.0035 + float3(0, 0, sin(s * 0.06 + az2 * 40) * 0.0035));
float3 R = reflect(-V, No);
float F = lerp(0.105, 1, pow(1 - NV, 5));

// lo reflejado: la acera de enfrente o el campo abierto
float2 m = p.xy * 0.01;
float2 z0 = E.zona(Zo, ZoSampler, m + N.xy * 2.5), z1 = E.zona(Zo, ZoSampler, m + N.xy * 15.0), z2 = E.zona(Zo, ZoSampler, m + N.xy * 21.0);
float h = clamp(p.z * 0.01 - z0.x, 0.3, 30.0);
float cerrado = saturate((max(z1.y, z2.y) - 2.5) / 3.0) * saturate((22.0 - h) / 8.0);
float k = E.mip(R, 0.5);
float3 a = 0, b = 0;
[branch] if (cerrado > 0.01) a = E.calle(Ci, CiSampler, float3(dot(R, N), dot(R, T), R.z), h, 18.0, s * 0.01, k);
[branch] if (cerrado < 0.99) b = Cp.SampleLevel(CpSampler, float3(R.xy, max(R.z, -0.7)), k).rgb;
float3 fuera = lerp(b, a, cerrado);

// detrás del cristal: cortina de la foto o, donde la foto está oscura, la habitación
float tono = dot(base, float3(0.2126, 0.7152, 0.0722));
float tela = smoothstep(0.035, 0.10, tono);
float3 dentro = 0;
[branch] if (tela < 0.98 && metro < 0.06) {
  float3 r = float3(max(NV, 0.05), -dot(V, T), -V.z);                         // hacia dentro, a lo largo, arriba
  float2 o = float2((s - s0 - ku / 32.0) * 0.01, (p.z - zc) * 0.01 + 0.75);   // respecto al centro de la casilla y al suelo del cuarto
  o.y = clamp(abs(o.y), 0.6, 2.5);
  float hondo = 2.6 + 2.2 * az, medio = 1.5 + az2 * 0.7;
  float3 t3 = float3(hondo / r.x, ((r.y > 0 ? medio : -medio) - o.x) / (abs(r.y) < 0.001 ? 0.001 : r.y), ((r.z > 0 ? 2.65 : 0) - o.y) / (abs(r.z) < 0.001 ? 0.001 : r.z));
  t3 = max(t3, 0.0);
  float t = min(t3.x, min(t3.y, t3.z));
  float3 q = float3(r.x * t, o.x + r.y * t, o.y + r.z * t);
  float3 pared = lerp(float3(0.50, 0.44, 0.33), float3(0.36, 0.42, 0.40), step(0.6, frac(az * 7))) * (0.75 + 0.5 * frac(az2 * 5));
  float3 c = t3.x <= t ? pared : t3.y <= t ? pared * 0.8 : (r.z > 0 ? float3(0.62, 0.60, 0.54) : float3(0.16, 0.10, 0.06));
  if (t3.x <= t) {                                                            // en la pared del fondo, un cuadro o la puerta
    float2 e = abs(q.yz - float2((frac(az * 13) - 0.5) * 1.6, 1.55)) - float2(0.32, 0.24);
    if (max(e.x, e.y) < 0) c *= frac(az * 23) > 0.5 ? 0.35 : 1.5;
    float2 g = abs(q.yz - float2((frac(az2 * 11) - 0.5) * 2.4, 1.0)) - float2(0.42, 1.03);
    if (max(g.x, g.y) < 0) c *= 0.22;
  }
  float luz = 0.34 / (1 + q.x * q.x * 0.9) * (0.65 + 0.35 * saturate(1.4 - abs(q.z - 1.1)));
  dentro = c * luz * 0.55;
  if (frac(az * 31) > 0.955) dentro += c * float3(1.0, 0.62, 0.28) * 0.55;    // alguna lámpara encendida
}
Reflejo = (dentro * (1 - tela) * (1 - F) * 0.8 + fuera * F) * cristal;
Brillo = lerp(0.4, 0.0, cristal);
Rug = lerp(rug, 0.6, cristal);
return lerp(base, base * tela * 0.62 * (1 - F) + 0.008, cristal);
"""
