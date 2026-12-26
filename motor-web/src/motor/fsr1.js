/*
Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.
The MIT License

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

*/
// AMD FidelityFX Super Resolution 1 para WebGL2. Adaptación del algoritmo de FSR1Node de Three.js r188.
// https://gpuopen.com/fidelityfx-superresolution/
// El búfer de entrada tiene antialias temporal, exposición, curva de tonos y codificación sRGB.
// Los dos pases usan texelFetch con coordenadas limitadas, incluidos los cuatro bordes.
const base = `
uniform sampler2D uT;
vec3 leer(ivec2 p) {
    return texelFetch(uT, clamp(p, ivec2(0), textureSize(uT, 0) - 1), 0).rgb;
}
float luz(vec3 c) { return dot(c, vec3(0.5, 1.0, 0.5)); }
`;

export const EASU = base + `
void borde(inout vec2 dir, inout float fuerza, float peso, float arriba, float izq, float centro, float der, float abajo) {
    vec2 a = vec2(izq, arriba), b = vec2(der, abajo);
    vec2 salto = b - a;
    dir += peso * salto;
    vec2 radio = max(abs(centro - a), abs(b - centro));
    vec2 pendiente = min(abs(salto) / max(radio, vec2(1.0 / 65536.0)), vec2(1.0));
    fuerza += peso * dot(pendiente, pendiente);
}
void main() {
    vec2 punto = vUv * vec2(textureSize(uT, 0)) - 0.5;
    ivec2 origen = ivec2(floor(punto));
    vec2 t = fract(punto), s = 1.0 - t;
    const ivec2 o[12] = ivec2[12](
        ivec2(0,-1), ivec2(1,-1),
        ivec2(-1,0), ivec2(0,0), ivec2(1,0), ivec2(2,0),
        ivec2(-1,1), ivec2(0,1), ivec2(1,1), ivec2(2,1),
        ivec2(0,2), ivec2(1,2));
    vec3 c[12];
    float y[12];
    for (int j = 0; j < 12; ++j) {
        c[j] = leer(origen + o[j]);
        y[j] = luz(c[j]);
    }
    vec2 dir = vec2(0.0);
    float f = 0.0;
    borde(dir, f, s.x*s.y, y[0], y[2], y[3], y[4], y[7]);
    borde(dir, f, t.x*s.y, y[1], y[3], y[4], y[5], y[8]);
    borde(dir, f, s.x*t.y, y[3], y[6], y[7], y[8], y[10]);
    borde(dir, f, t.x*t.y, y[4], y[7], y[8], y[9], y[11]);
    float norma = dot(dir, dir);
    dir = norma < 1.0 / 32768.0 ? vec2(1, 0) : dir * inversesqrt(norma);
    f = 0.25 * f * f;
    vec2 ejes = vec2(mix(1.0, 1.0 / max(abs(dir.x), abs(dir.y)), f), 1.0 - 0.5 * f);
    float lobulo = mix(0.5, 0.21, f);
    vec3 suma = vec3(0);
    float total = 0.0;
    for (int j = 0; j < 12; ++j) {
        vec2 d = vec2(o[j]) - t;
        vec2 r = vec2(dot(d, dir), dot(d, vec2(-dir.y, dir.x))) * ejes;
        float z = min(dot(r,r), 1.0/lobulo);
        float a = z*lobulo - 1.0, b = 0.4*z - 1.0;
        float w = (1.5625*b*b - 0.5625) * a*a;
        suma += c[j]*w;
        total += w;
    }
    vec3 lo = min(min(c[3],c[4]), min(c[7],c[8]));
    vec3 hi = max(max(c[3],c[4]), max(c[7],c[8]));
    salida = vec4(clamp(suma/max(total, 1e-6), lo, hi), 1);
}
`;

export const RCAS = base + `
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    vec3 n = leer(p + ivec2(0,-1)), s = leer(p + ivec2(0,1));
    vec3 w = leer(p + ivec2(-1,0)), e = leer(p + ivec2(1,0)), c = leer(p);
    vec3 lo = min(min(n,s), min(w,e)), hi = max(max(n,s), max(w,e));
    vec3 coef = max(-min(lo,c)/max(4.0*hi, vec3(1e-6)),
                    -(1.0-max(hi,c))/max(4.0*(1.0-lo), vec3(1e-6)));
    float k = clamp(max(coef.r, max(coef.g, coef.b)), -0.1875, 0.0);
    vec3 vecinos = n+s+w+e;
    float yMax = max(luz(c), max(max(luz(n),luz(s)), max(luz(w),luz(e))));
    float yMin = min(luz(c), min(min(luz(n),luz(s)), min(luz(w),luz(e))));
    float ruido = abs(luz(0.25*vecinos-c))/max(yMax-yMin, 1.0/65536.0);
    k *= exp2(-0.45) * (1.0 - 0.5*min(ruido, 1.0));
    vec3 color = (c + k*vecinos)/(1.0 + 4.0*k);
    vec2 q = gl_FragCoord.xy;
    float grano = fract(52.9829189*fract(dot(q, vec2(0.06711056, 0.00583715)))) - fract(sin(dot(q, vec2(12.9898, 78.233)))*43758.5453);
    salida = vec4(clamp(color + grano / 255.0, 0., 1.), 1.);
}
`;
