// Suelo por capas de foto (port de materiales_hlsl.SUELO): panal contra la repetición, segunda capa por manchas,
// grietas y betún, carril bici, hojas caídas. Lecturas de cerca: 3 color + normal + rugosidad + capa B + 2 ruidos + arbolado + hojas = 10;
// lejos (más de 4 cm por píxel): 1 color + capa B + 2 ruidos + arbolado = 5.

export const SUELO = /* glsl */`
uniform sampler2D Aa, An, Ar, Ba, ruidos, hojasT, arbolado;
uniform float ea, eb, me, grietas, hojas, hojarasca, macro, fuerza, pinta;
uniform vec3 tinte;
#ifdef DESGASTE
// mapa de desgaste a lo largo de una calle: R aceite y humedad, G rodera pulida, B polvo; desMarco = origen y eje, desCaja = (s0, t0, 1/ds, 1/dt)
uniform sampler2D desgaste;
uniform vec4 desMarco, desCaja;
#endif

void panal(vec2 uv, out vec3 w, out vec2 a, out vec2 b, out vec2 c) {
  uv *= 1.7;
  vec2 s = vec2(uv.x - 0.57735027 * uv.y, 1.15470054 * uv.y);
  vec2 i = floor(s);
  vec3 t = vec3(fract(s), 0.0);
  t.z = 1.0 - t.x - t.y;
  if (t.z > 0.0) { w = t.zyx; a = i; b = i + vec2(0, 1); c = i + vec2(1, 0); }
  else { w = vec3(-t.z, 1.0 - t.y, 1.0 - t.x); a = i + 1.0; b = i + vec2(1, 0); c = i + vec2(0, 1); }
  w = pow(max(w, 0.0001), vec3(7.0));
  w /= w.x + w.y + w.z;
  a = azar2(a); b = azar2(b); c = azar2(c);
}

void main() {
  vec2 p = planta(), ua = vUv * ea, dx = dFdx(ua), dy = dFdy(ua);
  float metro = max(length(dFdx(p)), length(dFdy(p)));
  vec4 g = texture(ruidos, gira(p, 0.5) / 12.0);
  vec4 g2 = texture(ruidos, gira(p, 1.1) / 53.0);
  float arbol = texture(arbolado, (vec2(p.x, p.y) - vec2(45.0 - 512.0, 50.0 - 512.0)) / 1024.0).r;

  vec3 ca; vec2 na; float ra;
  if (metro < 0.04) {
    vec3 w; vec2 o1, o2, o3;
    panal(ua, w, o1, o2, o3);
    ca = textureGrad(Aa, ua + o1, dx, dy).rgb * w.x + textureGrad(Aa, ua + o2, dx, dy).rgb * w.y + textureGrad(Aa, ua + o3, dx, dy).rgb * w.z;
    vec2 om = w.x > w.y && w.x > w.z ? o1 : w.y > w.z ? o2 : o3;          // normal y rugosidad: solo la celda que manda
    na = textureGrad(An, ua + om, dx, dy).rg * 2.0 - 1.0;
    ra = textureGrad(Ar, ua + om, dx, dy).r;
  #ifdef BLANDO
    ra = max(ra, 0.85);                                                  // la hierba y la tierra no espejean el cielo
  #endif
    float va = smoothstep(0.018, 0.04, metro);                           // el paso a la versión de lejos se funde: sin raya en el suelo
    ca = mix(ca, textureGrad(Aa, ua, dx, dy).rgb, va);
    na *= 1.0 - va;
    ra = mix(ra, 0.85, va);
  } else {                                                               // lejos el relieve no se ve
    ca = texture(Aa, ua).rgb;
    na = vec2(0.0);
    ra = 0.85;
  }

  // segunda capa: entra por manchas y, en el césped, bajo los árboles
  vec3 cb = texture(Ba, gira(vUv, 0.63) * eb).rgb;
  float lb = luma(cb), la = luma(ca);
  float mancha = g.b * 0.55 + g2.b * 0.45 + (g2.a - 0.5) * 0.7;
  float m = clamp((mancha - (1.0 - me) + arbol * hojarasca * 0.55) * 5.0 + (lb - 0.16) * 1.2, 0.0, 1.0);
  vec3 c = mix(ca, cb, m);
  float r = mix(ra, mix(ra, 0.85, 0.5), m);
  na *= 1.0 - m * 0.5;

  float grande = 1.0 + ((g2.b - 0.5) * 0.55 + (g.a - 0.5) * 0.45 + (g2.a - 0.5) * 0.5) * macro;
  c *= grande;

  vec3 ng = normalize(vN);
  float llano = smoothstep(0.45, 0.8, ng.y);
  if (pinta > 0.01) {                                           // carril bici: pintura verde comida por el árido
    float gp = clamp((g.b * 0.95 + (g2.b - 0.5) * 0.9 + (g2.a - 0.5) * 0.8 + (la / 0.155) * 0.34 - 1.02) * 3.0, 0.0, 1.0);
    vec3 verde = mix(vec3(0.052, 0.150, 0.078), vec3(0.085, 0.190, 0.112), g.a) * (0.72 + 0.28 * clamp(la / 0.155, 0.0, 1.0));
    c = mix(c, verde * grande, pinta * (1.0 - gp * 0.80));
    c = mix(c, c * vec3(0.72, 1.06, 0.80), pinta * gp * 0.6);
    r = mix(r, 0.74, pinta * (1.0 - gp) * 0.7);
  }
  // grietas (ruidos.r = distancia, 0-53 mm) y betún (ruidos.g)
  float mm = g.r * 53.0 + (la - 0.14) * 22.0;
  float raja = (1.0 - smoothstep(2.0, 8.5, mm)) * grietas * clamp(0.012 / max(metro, 0.0001), 0.0, 1.0) * llano;
  float betun = g.g * grietas * clamp((g2.b - 0.44) * 9.0, 0.0, 1.0) * llano;
  c = mix(c, vec3(0.020, 0.019, 0.019), betun * 0.86);
  r = mix(r, 0.55, betun * 0.8);
  na *= 1.0 - betun * 0.7;
  c = mix(c, c * 0.16, raja);

  // hojas sueltas, enteras, con un cerco de sombra
  float den = clamp(arbol * hojas * (0.55 + g.b * 0.8) + (g.b - 0.62) * 0.35 * hojas * clamp(arbol * 8.0 + 0.25, 0.0, 1.0), 0.0, 1.0) * llano;
  if (den > 0.004) {
    float lejos = clamp((metro - 0.010) / 0.03, 0.0, 1.0);
    vec4 k = lejos < 1.0 ? textureGrad(hojasT, gira(p, 0.35) / 1.5, gira(dFdx(p), 0.35) / 1.5, gira(dFdy(p), 0.35) / 1.5) : vec4(0.0);
    float corte = 1.0 - den * 0.62;
    float v1 = smoothstep(corte - 0.03, corte + 0.03, k.a);
    c *= 1.0 - (smoothstep(corte - 0.45, corte, k.a) - v1) * 0.4 * (1.0 - lejos);
    c = mix(c, k.rgb, v1 * (1.0 - lejos));
    c = mix(c, vec3(0.150, 0.085, 0.030), lejos * clamp(den * 0.85, 0.0, 1.0));
    r = mix(r, 0.7, v1);
    na *= 1.0 - v1 * 0.6;
  }
#ifdef DESGASTE
  vec2 dq = vec2(p.x, -p.y) - desMarco.xy;
  vec2 du = (vec2(dot(dq, desMarco.zw), dot(dq, vec2(-desMarco.w, desMarco.z))) - desCaja.xy) * desCaja.zw;
  vec3 ds = texture(desgaste, du).rgb;
  ds *= step(0.0, du.x) * step(du.x, 1.0) * step(0.0, du.y) * step(du.y, 1.0) * llano;
  float grano = texture(ruidos, gira(p, 0.8) / 2.3).a;
  float ac = clamp(ds.r * (0.55 + 0.9 * grano), 0.0, 1.0);
  c *= (1.0 - ac * 0.68) * (1.0 - ds.g * 0.20);
  c = mix(c, vec3(0.150, 0.122, 0.090), ds.b * clamp(0.15 + g.a * 0.6 + (grano - 0.5) * 0.8, 0.0, 0.75));
  r = mix(mix(r, 0.66, ds.g * 0.55), 0.62, ac * 0.85);
  na *= 1.0 - max(ac, ds.g * 0.6) * 0.6;
#endif
  vec3 n = normalMapa(ng, na * fuerza, vUv);
  colorSalida = vec4(niebla(alumbrar(c * tinte * vCol.rgb, n, ng, clamp(r, 0.25, 1.0), 0.0, 1.0), vP), 1.0);
}
`;
