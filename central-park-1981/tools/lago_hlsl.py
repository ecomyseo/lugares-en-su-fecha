"""Agua de los lagos de Central Park: rizos pequeños, agua turbia verdosa y el reflejo de las arboledas y las torres.

El reflejo se busca avanzando el rayo sobre reflejo.png (tools/preparar_datos.py): color de lo que hay en cada metro y, en el alfa, la cota de su punto más alto.
Usa la estructura Mar del agua de Verrazano (materiales_hlsl.AGUA): las mismas olas pequeñas animadas, reducidas.
"""
CUERPO = """
Mar M;
float2 q = p.xy * 0.01;
float3 ver = normalize(v), sol = normalize(haciaSol);
float2 dx = ddx(q), dy = ddy(q);
float lx = length(dx), ly = length(dy), corto = max(min(lx, ly), 0.0005), tope = corto * 6;
dx *= min(1, tope / max(lx, 0.0001)); dy *= min(1, tope / max(ly, 0.0001));
float lado = sqrt(min(max(lx, ly), tope) * corto);
// ratos de brisa: manchas rizadas entre otras casi lisas
float racha = Gr.SampleLevel(GrSampler, q / 95.0 + t * float2(-0.0011, 0.0009), 0).a * 0.6 + Gr.SampleLevel(GrSampler, q.yx / 38.0 + t * 0.0017, 0).b * 0.4;
float soplo = lerp(0.10, 0.62, smoothstep(0.38, 0.66, racha)) * fuerza;
static const float E = 2.3;                                                // las olas pequeñas del mar, 2,3 veces más cortas
float2 N = 0;
float2 a1 = M.ola(Ob, ObSampler, q * E / @LB@, t * 1.5 / @TB@, dx * E / @LB@, dy * E / @LB@);
float2 b1 = U.gira(M.ola(Ob, ObSampler, U.gira(q, -0.6) * E / (@LB@ * 0.74), t * 1.5 / (@TB@ * 0.86) + 0.61, U.gira(dx, -0.6) * E / (@LB@ * 0.74), U.gira(dy, -0.6) * E / (@LB@ * 0.74)), 0.6);
N += (a1 * 0.85 + b1 * 0.527) * @RB@ * soplo;
float l = log2(lado * E * 512 / @LB@);
float var = 0.00004 + @MB@ * soplo * soplo * (1 - 0.72 * M.queda(l, false) - 0.28 * M.queda(l + 0.43, false));
float sg = sqrt(var * 0.5);

float3 n = normalize(float3(N, 1));
float nv = saturate(dot(n, ver));
float3 r = 2 * nv * n - ver;
r = normalize(float3(r.xy, max(abs(r.z), 0.004)));
float f = 0.02 + 0.98 * pow(1 - nv, 5);
float3 L = Ci.SampleLevel(CiSampler, r, log2(max(sg, 0.0015) / 0.00077)).rgb;

// arboledas, rocas y torres que caen en el reflejo
float azar = frac(52.9829189 * frac(dot(floor(q * 57.0) + 5.588238 * (float)(ResolvedView.StateFrameIndexMod8), float2(0.06711056, 0.00583715))));
float3 o = float3(q, p.z * 0.01 + 0.02);
float d = 1.2 * (1 + 0.24 * azar), abre = 2.2 * sg * max(ver.z, 0.10) + 0.003;
float4 c = 0;
float2 rh = normalize(r.xy + 0.00001), sh = normalize(sol.xy);
float cara = saturate(0.55 - 0.62 * dot(rh, sh));                          // mirando de espaldas al sol se ve el lado iluminado
[loop] for (int i = 0; i < 27; ++i) {
  float3 x = o + r * d;
  float2 uv = (x.xy + 1300.0) / 2600.0;
  if (c.a > 0.97 || any(uv < 0) || any(uv > 1)) break;
  float blando = 0.35 + d * abre * 2.0;
  float4 s = Re.SampleLevel(ReSampler, uv, max(0, log2(blando / 1.27)));
  float alto = s.a * 255.0, tapa = smoothstep(-blando, blando, alto - x.z) * (1 - c.a);
  float cima = saturate((x.z - o.z) / max(alto - o.z, 1.0));               // la parte baja de la arboleda, en sombra
  c.rgb += tapa * s.rgb * (float3(0.42, 0.48, 0.58) * (0.35 + 0.65 * cima) + luzSol * 0.3183 * 0.62 * cara * smoothstep(0.10, 0.75, cima));
  c.a += tapa;
  d *= 1.24;
}
L = L * (1 - c.a) + c.rgb;

// luz que entra y vuelve del agua turbia, algo más clara donde da el sol
float3 cuerpo = fondo * (1.0 + 0.5 * saturate(sol.z));
float3 fin = f * L + (1 - f) * cuerpo;

float3 H = normalize(ver + sol);
float2 dl = H.xy / H.z - N;
float vs = var * 0.5 + 0.00012;
float brillo = exp(-dot(dl, dl) / (2 * vs)) / (6.2832 * vs) * (0.02 + 0.98 * pow(1 - saturate(dot(ver, H)), 5)) / (4 * max(ver.z + 1.2 * sg, 0.03) * pow(H.z, 4));
return fin + min(brillo, 3.0) * luzSol * (1 - c.a);
"""


def lago(agua):
    """Cambia el cuerpo del agua del estrecho por el del lago; las constantes de las olas salen de datos/unreal/mar.json."""
    import json
    from pathlib import Path
    mar = json.loads((Path(__file__).resolve().parents[1] / "datos/unreal/mar.json").read_text(encoding="utf-8"))
    cabeza = agua[:agua.index("\nMar M;")]
    t = CUERPO
    for k, v in {"@LB@": mar["b"]["metros"], "@TB@": round(mar["b"]["bucle"], 5), "@RB@": mar["b"]["tope"], "@MB@": mar["b"]["media"]}.items():
        t = t.replace(k, f"{v:.6g}" + ("" if "." in f"{v:.6g}" else ".0"))
    return cabeza + t
