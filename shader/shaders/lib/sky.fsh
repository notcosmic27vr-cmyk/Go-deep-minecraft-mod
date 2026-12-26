varying vec2 uv;
uniform sampler2D colortex0, depthtex0;
uniform mat4 gbufferProjectionInverse;
#include "/lib/common.glsl"
float cell(vec2 p) { return hash(floor(p)); }
float cloudAt(vec2 p) {               // chunky clouds: big cells knocked back by smaller ones
    vec2 q = p / 5.;
    float c = cell(q), near = max(max(cell(q + vec2(.45, 0.)), cell(q - vec2(.45, 0.))), max(cell(q + vec2(0., .3)), cell(q - vec2(0., .3))));
    return max(step(.80, c), step(.86, near));
}
void main() {
    vec4 c = texture2D(colortex0, uv);
    if (texture2D(depthtex0, uv).r >= 1.) {
        vec4 v = gbufferProjectionInverse * vec4(uv * 2. - 1., 1., 1.);
        vec3 d = toWorld(v.xyz / v.w);
        Env e = getEnv(1.);
        vec3 s = mix(lin(e.hor), lin(e.top), smoothstep(.05, .95, d.y));
#ifdef YEEPS
  #if !defined NETHER && !defined END
        // rolling hill shapes, peach diamond stars and a big cream moon
        float az = atan(d.z, d.x), h1 = .40 + .10 * sin(az * 2. + .8) + .04 * sin(az * 5.), h2 = .10 + .06 * sin(az * 3. + 2.) + .02 * sin(az * 7.);
        s = lin(d.y > h1 ? e.top : d.y > h2 ? e.fogNear : e.hor);
        if (d.y > h2 + .04) {
            vec2 g = vec2(az * 7. , asin(clamp(d.y, -1., 1.)) * 7.), c0 = floor(g), f = g - c0 - .5; float k = hash(c0);
            f -= (vec2(hash(c0 + 3.1), hash(c0 + 7.7)) - .5) * .6; f.x *= max(cos(asin(clamp(d.y, -1., 1.))), .2);
            float sz = .028 + .03 * hash(c0 + 1.3);
            if (k > .62 && abs(f.x) + abs(f.y) < sz) s = lin(k > .88 ? vec3(1., .988, .933) : k > .75 ? vec3(.976, .851, .706) : vec3(.773, .624, .443));
        }
        float moon = dot(d, normalize(vec3(.55, .62, -.45)));
        if (moon > .9905) s = lin(vec3(.965, .878, .624));
        if (moon > .9905 && dot(d, normalize(vec3(.515, .66, -.45))) > .9925) s = lin(vec3(1., .945, .760));
  #endif
#elif !defined NETHER && !defined END
        vec3 S = toWorld(sunPosition);
        float open = smoothstep(.0, .06, d.y), dark = 1. - smoothstep(-.12, .12, S.y);
        // stars: little squares
        vec3 a = abs(d); vec2 g = a.y > max(a.x, a.z) ? d.xz / a.y : a.x > a.z ? d.yz / a.x : d.xy / a.z;
        g *= 70.; vec2 q = abs(fract(g) - .5);
        float star = step(.985, cell(g + (a.y > max(a.x, a.z) ? 0. : a.x > a.z ? 200. : 400.))) * step(max(q.x, q.y), .14);
        s += vec3(.55, .8, .85) * star * dark * open;
        // blocky sun and moon
        vec3 X = normalize(cross(S, vec3(0., .001, 1.))), Y = cross(X, S);
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? 1. : -1., z = dot(d, S) * sg;
            if (z <= 0.) continue;
            vec2 p = abs(vec2(dot(d, X), dot(d, Y)) / z);
            float m = max(max(p.x, p.y), (p.x + p.y) * .78), size = i == 0 ? .085 : .06;
            vec3 k = i == 0 ? lin(e.sun) * 1.3 + .15 : vec3(.62, .85, .88);
            s += k * .22 * exp(-max(m - size, 0.) * 14.) * open;
            s = mix(s, k, step(m, size) * open);
        }
        // clouds
        if (d.y > .02) {
            vec2 p = d.xz / d.y * 9. + cameraPosition.xz * .012 + frameTimeCounter * .03;
            float k = cloudAt(p) * smoothstep(.05, .22, d.y);
            s = mix(s, lin(e.cloud), k * .95);
        }
#endif
        if (isEyeInWater == 1) s = lin(vec3(.149, .401, .467));
        if (isEyeInWater == 2) s = lin(vec3(.95, .38, .08));
        if (isEyeInWater == 3) s = lin(vec3(.75, .87, .95));
        s *= 1. - blindness;
        c = vec4(finish(s, gl_FragCoord.xy), 1.);
    }
    /* DRAWBUFFERS:0 */
    gl_FragData[0] = c;
}
