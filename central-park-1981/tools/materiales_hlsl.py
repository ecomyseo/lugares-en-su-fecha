"""Código HLSL de los materiales maestros (lo usa tools/importar_unreal.py). Posiciones del mundo en cm; el mapa de zona, en metros."""
import json
from pathlib import Path

# funciones comunes, dentro de una estructura para que valgan en un nodo Custom
COMUN = """
struct Util {
  float2 azar(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
  float luz(float3 c) { return dot(c, float3(0.2126, 0.7152, 0.0722)); }
  float2 gira(float2 p, float a) { float s = sin(a), c = cos(a); return float2(p.x * c - p.y * s, p.x * s + p.y * c); }
  void panal(float2 uv, out float3 w, out float2 a, out float2 b, out float2 c) {
    uv *= 1.7;
    float2 s = float2(uv.x - 0.57735027 * uv.y, 1.15470054 * uv.y);
    float2 i = floor(s);
    float3 t = float3(frac(s), 0);
    t.z = 1 - t.x - t.y;
    if (t.z > 0) { w = t.zyx; a = i; b = i + float2(0, 1); c = i + float2(1, 0); }
    else { w = float3(-t.z, 1 - t.y, 1 - t.x); a = i + 1; b = i + float2(1, 0); c = i + float2(0, 1); }
    w = pow(max(w, 0.0001), 7);
    w /= w.x + w.y + w.z;
    a = azar(a); b = azar(b); c = azar(c);
  }
};
Util U;
"""

# luz ambiental que llega: cielo visible junto a edificios y árboles. Zo = zona.png
OCLUSION = """
float2 q = (p.xy * 0.01 + n.xy * 1.6 + 1300.0) / 2600.0;
if (any(q < 0.002) || any(q > 0.998)) return 1;
float4 z = Zo.SampleLevel(ZoSampler, q, 0);
float alto = p.z * 0.01 - z.a * 64.0;
float libre = smoothstep(-0.5, max(z.b * 64.0, 3.0) * 1.15, alto);
return lerp(minimo, 1.0, lerp(z.g, 1.0, libre));
"""

# manchas grandes en coordenadas del mundo para que nada quede uniforme. Gr = grietas.png (azul y alfa: ruidos)
VARIACION = """
float2 q = p.xy + p.z * float2(0.10, 0.06);                               // en lo vertical, la mancha baja estirada, como el agua
float a = Gr.Sample(GrSampler, q / 2700.0).b;
float b = Gr.Sample(GrSampler, q.yx / 9100.0 + 0.37).a;
float m = (a - 0.5) * 1.5 + (b - 0.5) * 1.7;
return lerp(float3(1, 1, 1), saturate(1 + m * float3(0.95, 1.0, 1.08)), cuanto);
"""

# suelo por capas: A y B fotográficas, grietas y betún, hojas sueltas, manchas y losas
SUELO = COMUN + """
float2 dx = ddx(uv), dy = ddy(uv);
float metro = max(length(ddx(p.xy)), length(ddy(p.xy))) * 0.01;            // metros por píxel
float4 g = Gr.Sample(GrSampler, U.gira(p.xy, 0.5) / 1200.0);
float4 g2 = Gr.Sample(GrSampler, U.gira(p.xy, 1.1) / 5300.0);
float4 zona = Zo.SampleLevel(ZoSampler, (p.xy * 0.01 + 1300.0) / 2600.0, 0);

float3 ca, na; float ra;
float junta = 0, tono = 1; float2 surco = 0;
[branch] if (losas > 0.5) {
  float2 tl = losas > 1.5 ? float2(9.0, 3.6) : float2(1.5, 1.5);           // aceras: losas de 1,5 m; autopista: de carril, cada 9 m
  float2 q = uv * 6 / tl, id = floor(q), f = q - id;
  float2 az = U.azar(id + 7.0), az2 = U.azar(id.yx + 91.0);
  float2 ua = f * tl / 6 * ea + az;
  ca = Aa.SampleGrad(AaSampler, ua, dx * ea, dy * ea).rgb;
  na = UnpackNormalMap(An.SampleGrad(AnSampler, ua, dx * ea, dy * ea)).xyz;
  ra = Ar.SampleGrad(ArSampler, ua, dx * ea, dy * ea).r;
  tono = 1 + (az.x - 0.5) * 0.20 + (az2.x > 0.93 ? 0.13 : 0) - (az2.y > 0.9 ? 0.12 : 0);
  float2 lado = min(f, 1 - f) * tl;                                        // metros hasta la junta
  float cerca = min(lado.x, lado.y);
  float px = max(metro, 0.0005);
  float ju = losas > 1.5 ? 0.011 : 0.005;
  junta = saturate((ju + px * 0.5 - cerca) / px) * saturate(ju * 2.4 / px);
  if (losas > 1.5) {                                                       // goteo de aceite en medio del carril y rodadas pulidas
    float ce = abs(f.y - 0.5) * tl.y, w1 = g.b * 0.6 + g2.a * 0.4;
    tono *= 1 - 0.34 * exp(-ce * ce / 0.16) * saturate(w1 * 2.2 - 0.35) + 0.07 * exp(-(ce - 0.85) * (ce - 0.85) / 0.06);
  }
  float sucio = saturate(1 - cerca / 0.10) * 0.22 * saturate(0.1 / px);
  tono *= 1 - sucio;
  surco = (lado.x < lado.y ? float2(f.x < 0.5 ? -1 : 1, 0) : float2(0, f.y < 0.5 ? -1 : 1)) * saturate(1 - cerca / 0.012) * saturate(0.006 / px);
} else {
  float2 ua = uv * ea; float2 dxa = dx * ea, dya = dy * ea;
  float3 w; float2 o1, o2, o3;
  U.panal(ua, w, o1, o2, o3);
  ca = 0; na = 0; ra = 0;
  [branch] if (w.x > 0.01) { ca += Aa.SampleGrad(AaSampler, ua + o1, dxa, dya).rgb * w.x; na += UnpackNormalMap(An.SampleGrad(AnSampler, ua + o1, dxa, dya)).xyz * w.x; ra += Ar.SampleGrad(ArSampler, ua + o1, dxa, dya).r * w.x; }
  [branch] if (w.y > 0.01) { ca += Aa.SampleGrad(AaSampler, ua + o2, dxa, dya).rgb * w.y; na += UnpackNormalMap(An.SampleGrad(AnSampler, ua + o2, dxa, dya)).xyz * w.y; ra += Ar.SampleGrad(ArSampler, ua + o2, dxa, dya).r * w.y; }
  [branch] if (w.z > 0.01) { ca += Aa.SampleGrad(AaSampler, ua + o3, dxa, dya).rgb * w.z; na += UnpackNormalMap(An.SampleGrad(AnSampler, ua + o3, dxa, dya)).xyz * w.z; ra += Ar.SampleGrad(ArSampler, ua + o3, dxa, dya).r * w.z; }
}

// segunda capa: entra por manchas y, en el césped, bajo los árboles
float2 ub = U.gira(uv, 0.63) * eb;
float3 cb = Ba.Sample(BaSampler, ub).rgb;
float lb = U.luz(cb), la = U.luz(ca);
float mancha = g.b * 0.55 + g2.b * 0.45 + (g2.a - 0.5) * 0.7;
float m = saturate((mancha - (1 - me) + zona.r * hojarasca * 0.55) * 5.0 + (lb - 0.16) * 1.2);
float3 nb = UnpackNormalMap(Bn.Sample(BnSampler, ub)).xyz;
float rb = Br.Sample(BrSampler, ub).r;
float3 c = lerp(ca, cb, m);
float3 nn = lerp(na, nb, m);
float r = lerp(ra, rb, m);

// tono general: manchas de decenas de metros y de pocos metros
float grande = 1 + ((g2.b - 0.5) * 0.55 + (g.a - 0.5) * 0.45 + (g2.a - 0.5) * 0.5) * macro;
c *= grande * tono;

float llano = smoothstep(0.45, 0.8, cara.z);
// carril para bicicletas: pintura verde comida por el árido, por manchas y donde más se rueda; las grietas y el betún van por encima
[branch] if (pinta > 0.01) {
  float gp = saturate((g.b * 0.95 + (g2.b - 0.5) * 0.9 + (g2.a - 0.5) * 0.8 + (la / 0.155) * 0.34 - 1.02) * 3.0);
  float3 verde = lerp(float3(0.052, 0.150, 0.078), float3(0.085, 0.190, 0.112), g.a) * (0.72 + 0.28 * saturate(la / 0.155));
  c = lerp(c, verde * grande, pinta * (1 - gp * 0.80));
  c = lerp(c, c * float3(0.72, 1.06, 0.80), pinta * gp * 0.6);            // resto de color en los poros
  r = lerp(r, 0.74, pinta * (1 - gp) * 0.7);
}
// piedras de la orilla: hasta donde sube la marea, mojadas; más abajo, con verdín. El borde es irregular y arriba quedan secas y claras
[branch] if (marea > 0.01) {
  float h = p.z * 0.01 - 0.55 + (g.b - 0.5) * 0.9 + (g2.b - 0.5) * 0.6;
  float moja = (1 - smoothstep(-0.05, 0.45, h)) * marea;
  float verdin = moja * (1 - smoothstep(-0.55, -0.05, h + (g.a - 0.5) * 0.5));
  c = lerp(c, c * float3(0.46, 0.45, 0.42), moja);
  c = lerp(c, float3(0.028, 0.040, 0.012) * (0.6 + la * 3), verdin * 0.75);
  r = lerp(r, 0.38, moja * 0.8);
}
// grietas: g.r guarda la distancia (0-53 mm); el árido les come el borde
float mm = g.r * 53.0 + (la - 0.14) * 22.0;
float nitida = saturate(0.012 / max(metro, 0.0001));
float raja = (1 - smoothstep(2.0, 8.5, mm)) * grietas * nitida * llano;
float betun = g.g * grietas * saturate((g2.b - 0.44) * 9.0) * llano;
c = lerp(c, float3(0.020, 0.019, 0.019), betun * 0.86);
r = lerp(r, 0.55, betun * 0.8);
nn = lerp(nn, float3(0, 0, 1), betun * 0.7);
c = lerp(c, c * 0.16, raja);
c = lerp(c, c * float3(0.24, 0.22, 0.19), junta);
nn.xy += surco * 0.8;

// hojas sueltas, enteras y con su sombra
float den = saturate(zona.r * hojas * (0.55 + g.b * 0.8) + (g.b - 0.62) * 0.35 * hojas * saturate(zona.r * 8 + 0.25)) * llano;
float lejos = saturate((metro - 0.010) / 0.03);
[branch] if (den > 0.004) {
  float2 h1 = U.gira(p.xy, 0.35) / 150.0, h2 = U.gira(p.xy, 2.2) / 187.0 + 0.41;
  float2 dir = U.gira(sombra.xy, 0.35) * 0.0085;
  float4 k1 = Ho.Sample(HoSampler, h1), k2 = Ho.Sample(HoSampler, h2);
  float corte = 1.0 - den * 0.62;
  float v1 = smoothstep(corte - 0.03, corte + 0.03, k1.a), v2 = smoothstep(corte - 0.03, corte + 0.03, k2.a);
  float s1 = smoothstep(corte - 0.03, corte + 0.03, Ho.Sample(HoSampler, h1 - dir).a);
  c *= 1 - s1 * 0.55 * (1 - lejos);
  float3 n1 = UnpackNormalMap(Hn.Sample(HnSampler, h1)).xyz;
  c = lerp(c, k2.rgb, v2 * (1 - lejos)); nn = lerp(nn, float3(0, 0, 1), v2 * 0.7);
  c = lerp(c, k1.rgb, v1 * (1 - lejos)); nn = lerp(nn, n1, v1);
  c = lerp(c, float3(0.150, 0.085, 0.030), lejos * saturate(den * 0.85));
  r = lerp(r, 0.7, max(v1, v2));
}
Normal = normalize(float3(nn.xy * fuerza, max(nn.z, 0.2)));
Rug = saturate(r);
return c;
"""

# casillas del atlas de detalle: pintura vial, parches, tapas, bordillos, muros y postes. El dibujo va en coordenadas del mundo.
DETALLE = COMUN + """
float2 cu = uv * 4, ce = floor(cu), l = frac(cu);
float k = ce.x + ce.y * 4;
float3 an = abs(n);
float2 w = an.z > 0.6 ? p.xy : (an.x > an.y ? p.yz : p.xz);
float4 g = Gr.Sample(GrSampler, U.gira(w, 0.5) / 1200.0);
float4 g2 = Gr.Sample(GrSampler, w / 310.0);
float3 asf = Aa.Sample(AaSampler, w / 200.0).rgb;
float3 hor = Ba.Sample(BaSampler, w / 230.0).rgb;
float grano = U.luz(asf) / 0.155;
float3 c; float r = 0.88;
Normal = float3(0, 0, 1);
[branch] if (k > 7.5 && k < 8.5) {                                             // marcas del carril para bicicletas: plantilla y raya blancas
  float gasto = saturate((g.b * 1.05 + (g2.b - 0.5) * 1.1 + grano * 0.42 - 1.10) * 4.0);
  c = lerp(float3(0.54, 0.53, 0.485) * (0.80 + 0.2 * grano), asf * float3(0.60, 0.86, 0.66), gasto * 0.80);
  r = lerp(0.62, 0.9, gasto);
} else if (k < 1.5) {
  float3 pintura = k < 0.5 ? float3(0.50, 0.485, 0.44) : float3(0.50, 0.285, 0.035);
  float gasto = saturate((g.b * 1.25 + (g2.b - 0.5) * 1.1 + grano * 0.42 - 1.02) * 4.5);
  c = lerp(pintura * (0.80 + 0.2 * grano), asf * 0.82, gasto * roce);
  r = lerp(0.62, 0.9, gasto);
} else if (k < 2.5) {
  c = asf * float3(0.40, 0.40, 0.41) * (0.85 + g2.b * 0.3);
  float2 b = min(l - 0.032, 0.968 - l);
  c *= lerp(0.45, 1, saturate(min(b.x, b.y) * 26));
} else if (k < 3.5) {
  float2 t = (l - 0.032) / 0.936;
  float4 ta = Ta.Sample(TaSampler, t);
  c = lerp(asf * 0.7, ta.rgb * 1.5, ta.a);
  Normal = lerp(float3(0, 0, 1), UnpackNormalMap(Tn.Sample(TnSampler, t)).xyz, ta.a);
  r = lerp(0.9, 0.5, ta.a);
} else if (k < 4.5) {
  c = hor * 1.25; r = 0.85;
} else if (k < 5.5) {
  c = float3(0.145, 0.160, 0.145) * (0.7 + g2.b * 0.6); r = 0.5;
} else if (k < 6.5) {
  c = hor * (0.72 + g.b * 0.5); r = 0.9;
  if (an.z < 0.6) {                                                        // sillería: hiladas de 45 cm a matajunta
    float2 b = w / float2(98.0, 45.0); float fila = floor(b.y);
    b.x += frac(fila * 0.5) + frac(sin(fila * 12.9) * 43.7) * 0.22;
    float2 f = frac(b), ld = min(f, 1 - f) * float2(98.0, 45.0);           // cm hasta la junta
    float px = max(max(length(ddx(w)), length(ddy(w))), 0.05), jt = min(ld.x, ld.y);
    float2 az = U.azar(float2(floor(b.x), fila) + 3.0);
    c = hor * lerp(float3(0.66, 0.65, 0.62), float3(1.06, 0.99, 0.88), az.x) * (0.74 + g.b * 0.45 + (az.y - 0.5) * 0.12);
    c *= 1 - 0.62 * saturate((0.8 + px * 0.5 - jt) / px) * saturate(2.0 / px);
    float bisel = saturate(1 - jt / 3.5) * saturate(6.0 / px);
    Normal = normalize(float3(ld.x < ld.y ? sign(f.x - 0.5) * bisel * 0.6 : 0, ld.x < ld.y ? 0 : sign(f.y - 0.5) * bisel * 0.6, 1));
  }
} else {
  c = float3(0.040, 0.043, 0.041) * (0.7 + g2.b * 0.7); r = 0.55;
}
Rug = r;
return c;
"""

# foto de profundidad hecha desde el sol (AVSombra): ilumina 1 cerca de la cámara y consulta la foto más allá de las cascadas
SOMBRA = """
float cam = length(p - ojo);
float f = saturate((cam - Paso.x) / max(Paso.y - Paso.x, 1));
if (f <= 0) return 1;
float3 q = p - Centro.xyz;
float alto = Medidas.z * Medidas.y / Medidas.x;
float2 uv = float2(dot(q, Derecha.xyz) / Medidas.z + 0.5, 0.5 - dot(q, Arriba.xyz) / alto);
float2 borde = saturate((0.5 - abs(uv - 0.5)) * 40);
if (any(borde <= 0)) return 1;
float prof = dot(q, Rayo.xyz) + Medidas.w - 170.0;
float2 px = uv * Medidas.xy - 0.5;
int2 b = int2(floor(px));
float2 t = px - b;
float s = 0;
for (int y = -1; y <= 2; ++y) for (int x = -1; x <= 2; ++x) {
  float2 wq = float2(x == -1 ? 1 - t.x : (x == 2 ? t.x : 1), y == -1 ? 1 - t.y : (y == 2 ? t.y : 1));
  s += (Mapa.Load(int3(b + int2(x, y), 0)).r > prof ? 1 : 0) * wq.x * wq.y;
}
return lerp(1, s / 9.0, f * borde.x * borde.y);
"""

# césped segado de cerca: mismas manchas grandes que el suelo, briznas secas sueltas y base oscura. v = color de vértice (azar, altura, claridad)
HIERBA = COMUN + """
float4 g = Gr.Sample(GrSampler, U.gira(p.xy, 0.5) / 1200.0);
float4 g2 = Gr.Sample(GrSampler, U.gira(p.xy, 1.1) / 5300.0);
float4 zona = Zo.SampleLevel(ZoSampler, (p.xy * 0.01 + 1300.0) / 2600.0, 0);
float grande = 1 + (g2.b - 0.5) * 0.55 + (g.a - 0.5) * 0.45 + (g2.a - 0.5) * 0.5;
float seca = saturate((v.r - 0.70 + (g2.a - 0.5) * 0.9 + zona.r * 0.35) * 3.0);
float3 c = lerp(float3(0.098, 0.128, 0.040), float3(0.250, 0.200, 0.095), seca);
c = lerp(c, float3(0.135, 0.150, 0.045), saturate((v.r - 0.45) * 2.0) * (1 - seca) * 0.6);
return c * lerp(0.42, 1.12, saturate(v.g * 1.25)) * (0.7 + 0.3 * v.b) * grande;
"""

# la hierba se hunde al llegar al borde del alcance y se mueve un poco con el viento
HIERBA_MUEVE = """
float d = length(p.xy - ojo.xy);
float baja = smoothstep(limite * 0.74, limite * 0.97, d);
float2 soplo = sin(t * float2(1.7, 1.3) + p.xy * float2(0.021, 0.017)) * 0.9 + sin(t * float2(4.1, 3.7) + p.yx * 0.09) * 0.35;
return float3(soplo * v.g * v.g, -v.g * 11.0 * baja);
"""

# grano de cerca, en coordenadas del mundo según la cara: De (0,5 = no cambia) y Dn (normal)
DETALLE_CERCA = """
float3 an = abs(n);
float2 w = an.z > 0.6 ? p.xy : (an.x > an.y ? float2(p.y, -p.z) : float2(p.x, -p.z));
w /= metros * 100.0;
Normal = UnpackNormalMap(Dn.Sample(DnSampler, w)).xyz * float3(fuerza, fuerza, 1);
float d = De.Sample(DeSampler, w).r * 2.0;
return lerp(1.0, d, min(fuerza, 1.0));
"""

# agua del estrecho, sin iluminación del motor: pendientes animadas de olas.py, cielo de la foto, el puente reflejado con cuentas y el destello del sol.
# Lo que no cabe en un píxel no se aplana: pasa a varianza y ensancha el reflejo. N = pendiente de la normal (xy/z), en el mundo de Unreal.
_MAR = Path(__file__).resolve().parent.parent / "datos" / "unreal" / "mar.json"
MAR = json.loads(_MAR.read_text(encoding="utf-8")) if _MAR.exists() else None


def _tabla(letra):
    q = (MAR[letra]["queda"] + [0.0] * 12)[:12] if MAR else [1.0] + [0.0] * 11
    return ", ".join(f"{v:.4f}" for v in q)


AGUA = COMUN + """
struct Mar {
  float queda(float lod, bool grande) {
    static const float A[12] = { @QA@ };
    static const float B[12] = { @QB@ };
    float l = clamp(lod, 0, 10.99); int i = (int)l;
    return grande ? lerp(A[i], A[i + 1], l - i) : lerp(B[i], B[i + 1], l - i);
  }
  // dos capas seguidas del bucle, fundidas
  float2 ola(Texture2DArray T, SamplerState S, float2 uv, float vuelta, float2 dx, float2 dy) {
    float f = frac(vuelta) * 64.0, i = floor(f);
    float2 a = T.SampleGrad(S, float3(uv, i), dx, dy).xy, b = T.SampleGrad(S, float3(uv, i > 62.5 ? 0 : i + 1), dx, dy).xy;
    return lerp(a, b, f - i) * 2 - 1;
  }
  float3 marco(float3 r) { return float3(r.x * 0.916513 - r.y * 0.400006, -r.x * 0.400006 - r.y * 0.916513, r.z); }   // (a lo largo hacia Brooklyn, de través, alto)
  // cuánto tapa un prisma (centro c y medios lados m en planta, de z0 a z1) mirando desde o hacia r; sl y sv: borde difuminado, en radianes
  float tapa(float3 o, float3 r, float2 c, float2 m, float z0, float z1, float sl, float sv, float3 sol, out float luz) {
    float rr = max(length(r.xy), 0.001); float2 u = r.xy / rr, d = c - o.xy;
    float D = dot(d, u), lat = abs(d.x * u.y - d.y * u.x), fx = abs(m.y * u.x), fy = abs(m.x * u.y), z = o.z + r.z / rr * D;
    luz = (fx * max(-sign(u.x) * sol.x, 0) + fy * max(-sign(u.y) * sol.y, 0)) / max(fx + fy, 0.001);
    float bl = D * sl + 0.2, bv = D * sv + 0.2;
    return D <= 0 ? 0 : smoothstep(-bl, bl, fx + fy - lat) * smoothstep(-bv, bv, z - z0) * smoothstep(-bv, bv, z1 - z);
  }
  void torre(float3 o, float3 r, float u, float sl, float sv, float3 s, inout float4 c) {
    float3 acero = float3(0.25, 0.29, 0.305), sombra = float3(0.42, 0.48, 0.58), sol = float3(5.2, 4.1, 3.0);
    float l, a = tapa(o, r, float2(u, 0), float2(4.8, 13.8), 175, 211, sl, sv, s, l);
    c = lerp(c, float4(acero * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, 18.5), float2(6.1, 5.2), 9, 211, sl, sv, s, l);
    c = lerp(c, float4(acero * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, -18.5), float2(6.1, 5.2), 9, 211, sl, sv, s, l);
    c = lerp(c, float4(acero * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, 18.3), float2(11.5, 10.8), -20, 9.9, sl, sv, s, l);               // pedestales, losa y escollera
    c = lerp(c, float4(float3(0.24, 0.215, 0.18) * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, -18.3), float2(11.5, 10.8), -20, 9.9, sl, sv, s, l);
    c = lerp(c, float4(float3(0.24, 0.215, 0.18) * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, 0), float2(12.8, 30.5), -20, 2.7, sl, sv, s, l);
    c = lerp(c, float4(float3(0.24, 0.215, 0.18) * (sombra + sol * l), 1), a);
    a = tapa(o, r, float2(u, 0), float2(27, 43), -20, 2.1, sl, sv, s, l);
    c = lerp(c, float4(float3(0.13, 0.12, 0.105) * (sombra + sol * 0.7 * l), 1), a);
  }
  float4 puente(float3 o, float3 r, float sl, float sv, float3 s) {
    float3 q = float3(abs(r.x) < 0.0001 ? 0.0001 : r.x, abs(r.y) < 0.0001 ? 0.0001 : r.y, max(r.z, 0.0001)), acero = float3(0.25, 0.29, 0.305);
    float4 c = 0;
    torre(o, q, -1298.45, sl, sv, s, c);
    float ta = (-15.7 - o.y) / q.y, tb = (15.7 - o.y) / q.y, s0 = max(min(ta, tb), 0), s1 = max(ta, tb);
    if (s1 > 0) {
      float u0 = o.x + q.x * s0, d0 = u0 + 649.2, bajo = 70.4 - 0.0000325 * d0 * d0, z0 = o.z + q.z * s0, b0 = s0 * sv + 0.4;
      float dentro = smoothstep(-1665, -1640, u0) * smoothstep(372, 350, u0);
      c = lerp(c, float4(acero * float3(0.40, 0.45, 0.52), 1), 0.72 * dentro * smoothstep(-b0, b0, z0 - bajo) * smoothstep(-b0, b0, bajo + 10.3 - z0));
      float sb = (bajo - o.z) / q.z, ub = o.x + q.x * sb, z1 = o.z + q.z * s1, b1 = s1 * sv + 0.4;      // por debajo: el fondo del tablero, en sombra
      c = lerp(c, float4(acero * float3(0.19, 0.21, 0.23), 1), 0.95 * smoothstep(-1665, -1640, ub) * smoothstep(372, 350, ub) * smoothstep(-b0, b0, bajo - z0) * smoothstep(-b1, b1, z1 - bajo));
    }
    torre(o, q, 0, sl, sv, s, c);
    return c;
  }
};
Mar M;
float2 q = p.xy * 0.01;
float3 ver = normalize(v), sol = normalize(haciaSol);
// huella del píxel en el agua: a lo lejos se alarga mucho hacia el fondo; más de seis veces lo ancho no se promedia en la textura, lo hace el suavizado temporal
float2 dx = ddx(q), dy = ddy(q);
float lx = length(dx), ly = length(dy), corto = max(min(lx, ly), 0.0005), tope = corto * 6;
dx *= min(1, tope / max(lx, 0.0001)); dy *= min(1, tope / max(ly, 0.0001));
float lado = sqrt(min(max(lx, ly), tope) * corto);
// rachas: manchas de agua algo más rizada y otras más lisas
float racha = Gr.SampleLevel(GrSampler, q / 430.0 + t * float2(-0.0013, 0.0011), 0).a * 0.65 + Gr.SampleLevel(GrSampler, q.yx / 137.0 + t * 0.0021, 0).b * 0.35;
float soplo = lerp(0.72, 1.24, smoothstep(0.34, 0.68, racha)) * fuerza;
static const float P1 = 0.85, P2 = 0.527;                                   // dos copias giradas de cada mapa: nunca se ve la repetición
float2 N = 0; float var = @RESTO@ * soplo * soplo + 0.0012;
{
  float2 a = M.ola(Oa, OaSampler, q / @LA@, t / @TA@, dx / @LA@, dy / @LA@);
  float2 b = U.gira(M.ola(Oa, OaSampler, U.gira(q, 0.42) / (@LA@ * 0.72), t / (@TA@ * 0.8485) + 0.37, U.gira(dx, 0.42) / (@LA@ * 0.72), U.gira(dy, 0.42) / (@LA@ * 0.72)), -0.42);
  N += (a * P1 + b * P2) * @RA@ * fuerza;
  float l = log2(lado * 512 / @LA@);
  var += @MA@ * fuerza * fuerza * (1 - 0.72 * M.queda(l, true) - 0.28 * M.queda(l + 0.47, true));
}
{
  float2 a = M.ola(Ob, ObSampler, q / @LB@, t / @TB@, dx / @LB@, dy / @LB@);
  float2 b = U.gira(M.ola(Ob, ObSampler, U.gira(q, -0.6) / (@LB@ * 0.74), t / (@TB@ * 0.86) + 0.61, U.gira(dx, -0.6) / (@LB@ * 0.74), U.gira(dy, -0.6) / (@LB@ * 0.74)), 0.6);
  N += (a * P1 + b * P2) * @RB@ * soplo;
  float l = log2(lado * 512 / @LB@);
  var += @MB@ * soplo * soplo * (1 - 0.72 * M.queda(l, false) - 0.28 * M.queda(l + 0.43, false));
}
float sg = sqrt(var * 0.5);

float2 l2 = float2(q.x, -q.y) - float2(-369.9, -264.3);
float3 o = float3(dot(l2, float2(0.916513, 0.400006)), dot(l2, float2(-0.400006, 0.916513)), 0.0), solM = M.marco(sol);
float2 vh = ver.xy / max(length(ver.xy), 0.0001);
static const float G7[7] = { -1.8, -1.2, -0.6, 0, 0.6, 1.2, 1.8 };
static const float W7[7] = { 0.049, 0.1205, 0.2067, 0.2475, 0.2067, 0.1205, 0.049 };
float mip = log2(max(sg * 1.0, 0.003) / 0.00077);
float3 cuerpo = fondo, suma = 0; float ws = 0;
for (int i = 0; i < 7; ++i) {
  float3 n = normalize(float3(N + vh * (G7[i] * sg), 1));
  float nv = dot(n, ver), w = W7[i] * nv / n.z;
  if (w <= 0) continue;
  float3 r = 2 * nv * n - ver;
  float f = 0.02 + 0.98 * pow(1 - saturate(nv), 5), otra = 1;
  if (r.z < 0) { r.z = -r.z; otra = 0.55; }                                 // el rayo da en otra ola: segundo rebote
  r = normalize(float3(r.xy, max(r.z, 0.012)));
  float3 L = Ci.SampleLevel(CiSampler, r, mip).rgb;
  float4 b = M.puente(o, M.marco(r), 2.0 * sg * max(ver.z, 0.06) + 0.004, 1.3 * sg, solM);
  suma += w * (f * otra * lerp(L, b.rgb, b.a) + (1 - f) * cuerpo);
  ws += w;
}
float3 c = ws > 0.00001 ? suma / ws : Ci.SampleLevel(CiSampler, normalize(float3(-ver.xy, 0.12)), 6.5).rgb * 0.75;

float3 H = normalize(ver + sol);
float2 dl = H.xy / H.z - N;
float vs = var * 0.5 + 0.0004;
float brillo = exp(-dot(dl, dl) / (2 * vs)) / (6.2832 * vs) * (0.02 + 0.98 * pow(1 - saturate(dot(ver, H)), 5)) / (4 * max(ver.z + 1.2 * sg, 0.03) * pow(H.z, 4));
brillo = min(brillo, 3.0) * (1 - M.puente(o, solM, 0.01, 0.01, solM).a);
return c + brillo * luzSol;
"""
for _k, _v in ({"@QA@": _tabla("a"), "@QB@": _tabla("b"), "@RESTO@": MAR["resto"], "@LA@": MAR["a"]["metros"], "@LB@": MAR["b"]["metros"], "@TA@": MAR["a"]["bucle"],
                "@TB@": round(MAR["b"]["bucle"], 5), "@RA@": MAR["a"]["tope"], "@RB@": MAR["b"]["tope"], "@MA@": MAR["a"]["media"], "@MB@": MAR["b"]["media"]} if MAR else {}).items():
    AGUA = AGUA.replace(_k, _v if isinstance(_v, str) else f"{_v:.6g}" + ("" if "." in f"{_v:.6g}" else ".0"))

# hilos (péndolas, cables): nunca más estrechos que un píxel; lo que se engordan se compensa haciéndolos más transparentes
FINO_GROSOR = """
float px = length(p - ojo) * 2 * tan(fov.x * 0.5) / max(tam.x, 1);
return n * max(px * 0.62 - radio, 0);
"""
# piezas de menos de un píxel (péndolas, pasamanos): translúcidas, de algo más de dos píxeles de ancho (así ninguna fila se queda sin
# pintar en ningún fotograma y el suavizado temporal no las corta a trazos) y con la opacidad que les toca
HILO_GROSOR = """
float px = length(p - ojo) * 2 * tan(fov.x * 0.5) / max(tam.x, 1);
return normalize(n) * max(px * 1.12 - radio, 0);
"""
HILO = """
float px = length(p - ojo) * 2 * tan(fov.x * 0.5) / max(tam.x, 1);
float3 m = normalize(n);
float3 ci = Ci.SampleLevel(CiSampler, normalize(float3(m.xy, max(m.z, 0.12))), 6).rgb;
Luz = base * (luzSol * saturate(dot(m, haciaSol)) * 0.3183 + ci * 0.85);
#if SHADOW_DEPTH_SHADER
return 1;
#else
return saturate(radio * 1.15 / max(px * 1.12, radio));
#endif
"""

# barandillas y telas metálicas: la transparencia sale de la foto ya promediada con la distancia, sin puntos
VELO = """
float3 m = normalize(n), h = haciaSol;
float3 ci = Ci.SampleLevel(CiSampler, normalize(float3(m.xy, 0.35)), 7).rgb;
Luz = base * (luzSol * (0.16 + 0.55 * saturate(dot(m, h))) * 0.3183 + ci * 0.80);
#if SHADOW_DEPTH_SHADER
return a > 0.33 ? 1 : 0;
#else
return saturate(a);
#endif
"""

# rejas, vallas y árboles lejanos: lo que cubre medio píxel se dibuja la mitad de los fotogramas y el suavizado temporal lo funde
RECORTE = """
#if SHADOW_DEPTH_SHADER
return a > 0.33 ? 1 : 0;
#else
float azar = frac(52.9829189 * frac(dot(floor(pixel) + 5.588238 * (float)(ResolvedView.StateFrameIndexMod8), float2(0.06711056, 0.00583715))));
return saturate((a - 0.06) * 1.12) > azar ? 1 : 0;
#endif
"""

# láminas de hojas: vistas de canto se deshacen, en vez de quedar como rayas
HOJA_CANTO = """
#if SHADOW_DEPTH_SHADER
return a;
#else
float3 g = cross(ddx(p), ddy(p));
float c = abs(dot(g / max(length(g), 0.000001), normalize(v)));
float queda = smoothstep(0.22, 0.32, c);
float azar = frac(52.9829189 * frac(dot(floor(pixel) + 5.588238 * (float)(ResolvedView.StateFrameIndexMod8), float2(0.06711056, 0.00583715))));
return queda > azar ? a : 0;
#endif
"""

# sombra de contacto bajo un coche: un plano que oscurece el suelo que haya hasta 30 cm por encima o por debajo
CONTACTO = """
float3 s = ojo + (p - ojo) * (escena / max(prof, 1));
float2 X = ddx(p.xy), Y = ddy(p.xy), ux = ddx(uv), uy = ddy(uv);
float det = X.x * Y.y - X.y * Y.x;
det = abs(det) < 0.0000001 ? 0.0000001 : det;
float2 gx = (ux * Y.y - uy * X.y) / det, gy = (uy * X.x - ux * Y.x) / det;    // cuánto cambia uv por cm este y por cm sur
float2 w = uv + (s.x - p.x) * gx + (s.y - p.y) * gy;
float2 tam = 1 / max(float2(length(float2(gx.x, gy.x)), length(float2(gx.y, gy.y))), 0.00001);   // cm
float2 h = abs(w - 0.5) * tam, b = max(h - (tam * 0.5 - 60), 0);
float e = length(b);        // 15 cm = borde de la carrocería: debajo, casi negro; fuera solo falta un poco de cielo
float fuera = 1 - saturate((e - 15) / 45), a = lerp(0.40 * fuera * fuera, 1, 1 - smoothstep(0, 22, e));
return a * saturate(1.4 - abs(s.z - p.z) / 24) * fuerza;
"""
