// ===== ENDEAVOUR ENGINE: core (math, WebGL helpers, mesh builder, shaders) ==========================
// A self-contained WebGL2 renderer written for this project (no libraries). Units: metres near the
// shuttle, kilometres for the Earth / sky pass. World frame: East-North-Up at Launch Complex 39A.
'use strict';
const V3 = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]),
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t],
};
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const hexc = (h) => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
function rnd(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
function M4() { return [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; }
function mmul(a, b) {
  const r = new Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
    let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; r[i * 4 + j] = s;
  }
  return r;
}
function persp(fov, asp, n, f) {
  const t = 1 / Math.tan(fov / 2), nf = 1 / (n - f);
  return [t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) * nf, -1, 0, 0, 2 * f * n * nf, 0];
}
function lookAt(e, c, up) {
  const z = V3.norm(V3.sub(e, c)), x = V3.norm(V3.cross(up, z)), y = V3.cross(z, x);
  return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -V3.dot(x, e), -V3.dot(y, e), -V3.dot(z, e), 1];
}
function minv(m) {
  const a = m, r = new Array(16);
  const b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4];
  const b03 = a[1] * a[6] - a[2] * a[5], b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6];
  const b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12], b08 = a[8] * a[15] - a[11] * a[12];
  const b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
  const d = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
  r[0] = (a[5] * b11 - a[6] * b10 + a[7] * b09) * d; r[1] = (a[2] * b10 - a[1] * b11 - a[3] * b09) * d;
  r[2] = (a[13] * b05 - a[14] * b04 + a[15] * b03) * d; r[3] = (a[10] * b04 - a[9] * b05 - a[11] * b03) * d;
  r[4] = (a[6] * b08 - a[4] * b11 - a[7] * b07) * d; r[5] = (a[0] * b11 - a[2] * b08 + a[3] * b07) * d;
  r[6] = (a[14] * b02 - a[12] * b05 - a[15] * b01) * d; r[7] = (a[8] * b05 - a[10] * b02 + a[11] * b01) * d;
  r[8] = (a[4] * b10 - a[5] * b08 + a[7] * b06) * d; r[9] = (a[1] * b08 - a[0] * b10 - a[3] * b06) * d;
  r[10] = (a[12] * b04 - a[13] * b02 + a[15] * b00) * d; r[11] = (a[9] * b02 - a[8] * b04 - a[11] * b00) * d;
  r[12] = (a[5] * b07 - a[4] * b09 - a[6] * b06) * d; r[13] = (a[0] * b09 - a[1] * b07 + a[2] * b06) * d;
  r[14] = (a[13] * b01 - a[12] * b03 - a[14] * b00) * d; r[15] = (a[8] * b03 - a[9] * b01 + a[10] * b00) * d;
  return r;
}
// model matrix from axes (columns X, Y, Z) and origin
function frameM(X, Y, Z, o) { return [X[0], X[1], X[2], 0, Y[0], Y[1], Y[2], 0, Z[0], Z[1], Z[2], 0, o[0], o[1], o[2], 1]; }
function rotAxis(v, k, a) {               // rotate v about unit axis k by angle a (Rodrigues)
  const c = Math.cos(a), s = Math.sin(a), kv = V3.cross(k, v), d = V3.dot(k, v);
  return [v[0] * c + kv[0] * s + k[0] * d * (1 - c), v[1] * c + kv[1] * s + k[1] * d * (1 - c), v[2] * c + kv[2] * s + k[2] * d * (1 - c)];
}
function xformP(M, p) { return [M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12], M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13], M[2] * p[0] + M[6] * p[1] + M[10] * p[2] + M[14]]; }
function xformV(M, p) { return [M[0] * p[0] + M[4] * p[1] + M[8] * p[2], M[1] * p[0] + M[5] * p[1] + M[9] * p[2], M[2] * p[0] + M[6] * p[1] + M[10] * p[2]]; }
// Catmull-Rom style smooth interpolation through a table of [x, y]
function interp(tab, x, col) {
  col = col || 1;
  if (x <= tab[0][0]) return tab[0][col];
  const n = tab.length;
  if (x >= tab[n - 1][0]) return tab[n - 1][col];
  let i = 0; while (tab[i + 1][0] < x) i++;
  const x0 = tab[i][0], x1 = tab[i + 1][0], y0 = tab[i][col], y1 = tab[i + 1][col];
  const t = (x - x0) / (x1 - x0);
  const m0 = i > 0 ? (y1 - tab[i - 1][col]) / (x1 - tab[i - 1][0]) * (x1 - x0) : (y1 - y0);
  const m1 = i < n - 2 ? (tab[i + 2][col] - y0) / (tab[i + 2][0] - x0) * (x1 - x0) : (y1 - y0);
  const t2 = t * t, t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * m1;
}

// ------------------------------------------------------------------ mesh builder
class MB {
  constructor() { this.p = []; this.n = []; this.c = []; this.u = []; this.i = []; }
  get count() { return this.p.length / 3; }
  v(p, n, c, uv) { this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.c.push(c[0], c[1], c[2]); this.u.push(uv ? uv[0] : 0, uv ? uv[1] : 0); return this.count - 1; }
  t(a, b, c) { this.i.push(a, b, c); }
  // grid of points P[i][j] (i along, j around) with colour function col(i,j,p,n)
  grid(P, col, closeJ, uvf) {
    const m = P.length, n = P[0].length, base = this.count;
    for (let i = 0; i < m; i++) for (let j = 0; j < n; j++) {
      const p = P[i][j];
      const ti = V3.sub(P[Math.min(i + 1, m - 1)][j], P[Math.max(i - 1, 0)][j]);
      const jn = closeJ ? (j + 1) % n : Math.min(j + 1, n - 1), jp = closeJ ? (j - 1 + n) % n : Math.max(j - 1, 0);
      const tj = V3.sub(P[i][jn], P[i][jp]);
      let nn = V3.cross(tj, ti); if (V3.len(nn) < 1e-12) nn = [0, 0, 1];
      nn = V3.norm(nn);
      this.v(p, nn, col(i, j, p, nn), uvf ? uvf(i, j) : [j / (n - 1), i / (m - 1)]);
    }
    const nj = closeJ ? n : n - 1;
    for (let i = 0; i < m - 1; i++) for (let j = 0; j < nj; j++) {
      const j1 = (j + 1) % n;
      const a = base + i * n + j, b = base + i * n + j1, c = base + (i + 1) * n + j, d = base + (i + 1) * n + j1;
      this.t(a, c, b); this.t(b, c, d);
    }
  }
  // surface of revolution about axis (o, d) with radius profile [[s, r], ...]
  lathe(o, d, prof, col, seg, phase) {
    seg = seg || 40; d = V3.norm(d);
    const a0 = Math.abs(d[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0];
    const u = V3.norm(V3.cross(d, a0)), w = V3.cross(d, u);
    const P = prof.map(([s, r]) => {
      const row = [];
      for (let j = 0; j < seg; j++) {
        const th = (j / seg) * Math.PI * 2 + (phase || 0);
        row.push(V3.add(V3.add(o, V3.mul(d, s)), V3.add(V3.mul(u, r * Math.cos(th)), V3.mul(w, r * Math.sin(th)))));
      }
      return row;
    });
    this.grid(P, typeof col === 'function' ? col : () => col, true, (i, j) => [j / seg, i / (prof.length - 1)]);
  }
  // ellipsoid centred at o with semi-axes (along X,Y,Z of basis) and optional radial displacement fn
  ellip(o, r, col, nu, nv, disp, basis) {
    nu = nu || 24; nv = nv || 16;
    const B = basis || [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
    const P = [];
    for (let i = 0; i <= nv; i++) {
      const th = (i / nv) * Math.PI, row = [];
      for (let j = 0; j < nu; j++) {
        const ph = (j / nu) * Math.PI * 2;
        let q = [Math.sin(th) * Math.cos(ph), Math.sin(th) * Math.sin(ph), Math.cos(th)];
        const k = disp ? disp(q, i, j) : 1;
        const lp = [q[0] * r[0] * k, q[1] * r[1] * k, q[2] * r[2] * k];
        row.push(V3.add(o, V3.add(V3.add(V3.mul(B[0], lp[0]), V3.mul(B[1], lp[1])), V3.mul(B[2], lp[2]))));
      }
      P.push(row);
    }
    this.grid(P, typeof col === 'function' ? col : () => col, true);
  }
  box(min, max, col, M) {
    const [x0, y0, z0] = min, [x1, y1, z1] = max;
    const F = [[[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0]], [[x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [0, 1, 0]],
      [[x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [-1, 0, 0]], [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1], [1, 0, 0]],
      [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1]], [[x0, y1, z0], [x1, y1, z0], [x1, y0, z0], [x0, y0, z0], [0, 0, -1]]];
    for (const f of F) {
      const nn = M ? V3.norm(xformV(M, f[4])) : f[4], b = this.count;
      for (let q = 0; q < 4; q++) this.v(M ? xformP(M, f[q]) : f[q], nn, typeof col === 'function' ? col(nn) : col, [q === 1 || q === 2 ? 1 : 0, q >= 2 ? 1 : 0]);
      this.t(b, b + 1, b + 2); this.t(b, b + 2, b + 3);
    }
  }
  // beam between two points (square section)
  beam(a, b, w, col) {
    const d = V3.sub(b, a), L = V3.len(d), Z = V3.norm(d);
    const X = V3.norm(V3.cross(Math.abs(Z[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0], Z)), Y = V3.cross(Z, X);
    this.box([-w / 2, -w / 2, 0], [w / 2, w / 2, L], col, frameM(X, Y, Z, a));
  }
  // flat polygon (convex) extruded along normal by thickness th; colTop/colBot/colEdge
  slab(pts, nrm, th, cTop, cBot, cEdge) {
    nrm = V3.norm(nrm);
    const top = pts.map((p) => V3.add(p, V3.mul(nrm, th / 2))), bot = pts.map((p) => V3.sub(p, V3.mul(nrm, th / 2)));
    let b = this.count; top.forEach((p) => this.v(p, nrm, cTop));
    for (let i = 1; i < pts.length - 1; i++) this.t(b, b + i, b + i + 1);
    b = this.count; bot.forEach((p) => this.v(p, V3.mul(nrm, -1), cBot));
    for (let i = 1; i < pts.length - 1; i++) this.t(b, b + i + 1, b + i);
    for (let i = 0; i < pts.length; i++) {
      const j = (i + 1) % pts.length, e = V3.norm(V3.cross(V3.sub(pts[j], pts[i]), nrm)), c = typeof cEdge === 'function' ? cEdge(i) : cEdge;
      const q = this.count;
      this.v(top[i], e, c); this.v(top[j], e, c); this.v(bot[j], e, c); this.v(bot[i], e, c);
      this.t(q, q + 2, q + 1); this.t(q, q + 3, q + 2);
    }
  }
  quad(o, ex, ey, col, flip) {   // textured quad: o corner, ex, ey edge vectors; uv (0,0)..(1,1)
    const nn = V3.norm(V3.cross(ex, ey)), n2 = flip ? V3.mul(nn, -1) : nn, b = this.count;
    this.v(o, n2, col, [0, 1]); this.v(V3.add(o, ex), n2, col, [1, 1]); this.v(V3.add(V3.add(o, ex), ey), n2, col, [1, 0]); this.v(V3.add(o, ey), n2, col, [0, 0]);
    if (flip) { this.t(b, b + 2, b + 1); this.t(b, b + 3, b + 2); } else { this.t(b, b + 1, b + 2); this.t(b, b + 2, b + 3); }
  }
}

// ------------------------------------------------------------------ GL
let gl = null;
function upload(mb) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const buf = (data, loc, size) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); };
  buf(mb.p, 0, 3); buf(mb.n, 1, 3); buf(mb.c, 2, 3); buf(mb.u, 3, 2);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(mb.i), gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  return { vao, n: mb.i.length };
}
function prog(vs, fs, attribs) {
  const p = gl.createProgram();
  for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.slice(0, 300));
    gl.attachShader(p, s);
  }
  (attribs || ['aP', 'aN', 'aC', 'aUV']).forEach((a, i) => gl.bindAttribLocation(p, i, a));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name.replace(/\[0\]$/, ''); u[nm] = gl.getUniformLocation(p, nm); }
  return { p, u };
}
function texFromCanvas(cv, rep) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, rep ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
function loadTex(urls, cb) {               // try each URL in turn; cb(texture|null)
  const img = new Image(); img.crossOrigin = 'anonymous'; let k = 0;
  img.onload = () => { try { cb(texFromCanvas(img, true)); } catch (e) { next(); } };
  img.onerror = () => next();
  function next() { k++; if (k < urls.length) img.src = urls[k]; else cb(null); }
  if (!urls.length) cb(null); else img.src = urls[0];
}

const NOISE = `
  float h3(vec3 p){ p=fract(p*0.3183099+0.1); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float vn(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
    return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
  float fbm(vec3 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*vn(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=0.5; } return s; }
  vec3 tone(vec3 c){ c*=0.95; return clamp((c*(2.51*c+0.03))/(c*(2.43*c+0.59)+0.14),0.0,1.0); }`;

// lit meshes: vertex colour * texture, sun + sky/earth hemisphere light, specular, fog, tone map
const LIT_VS = `#version 300 es
  in vec3 aP; in vec3 aN; in vec3 aC; in vec2 aUV;
  uniform mat4 uVP, uM; uniform float uTime, uWave, uFur; uniform vec3 uWaveO, uWaveD;
  out vec3 vW; out vec3 vN; out vec3 vC; out vec2 vUV;
  ${NOISE}
  void main(){
    vec3 p=aP;
    if(uFur>0.0){ p+=aN*uFur*(fbm(aP*38.0)-0.45); }
    if(uWave>0.0){ float s=max(0.0,dot(p-uWaveO,uWaveD)); p+=vec3(sin(uTime*1.3+p.z*6.0),cos(uTime*1.1+p.x*7.0),0.6*sin(uTime*0.9+p.y*5.0))*uWave*s; }
    vec4 w=uM*vec4(p,1.0); vW=w.xyz; vN=mat3(uM)*aN; vC=aC; vUV=aUV; gl_Position=uVP*w; }`;
const LIT_FS = `#version 300 es
  precision highp float;
  in vec3 vW; in vec3 vN; in vec3 vC; in vec2 vUV; out vec4 o;
  uniform vec3 uCam, uSun, uSunC, uSky, uGnd, uFogC; uniform float uFogD, uSpec, uEmi, uAlpha, uUseTex, uTone, uGlowI, uShade;
  uniform vec3 uGlowP, uGlowC, uTint; uniform sampler2D uTex;
  ${NOISE}
  void main(){
    vec3 V=normalize(uCam-vW), N=normalize(vN); if(dot(N,V)<0.0) N=-N;
    vec3 base=vC*uTint;
    if(uUseTex>0.5){ vec4 t=texture(uTex,vUV); if(t.a<0.05) discard; base=mix(base,t.rgb,t.a); }
    base=pow(base,vec3(2.2));
    float d=max(dot(N,uSun),0.0);
    vec3 H=normalize(uSun+V); float sp=pow(max(dot(N,H),0.0),60.0)*uSpec;
    vec3 amb=mix(uGnd,uSky,N.z*0.5+0.5);
    vec3 c=base*(amb*uShade+uSunC*d)+uSunC*sp*d;
    vec3 g=vW-uGlowP; c+=base*uGlowC*uGlowI/(1.0+dot(g,g)*0.004);
    c+=base*uEmi;
    float rim=pow(1.0-max(dot(N,V),0.0),3.0); c+=uSky*rim*0.12;
    float f=1.0-exp(-length(uCam-vW)*uFogD); c=mix(c,uFogC,f);
    if(uTone>0.5) c=tone(c); else c=pow(c,vec3(1.0/2.2));
    o=vec4(c,uAlpha); }`;

// flames / plumes (additive, premultiplied): kind 0 = RS-25 (H2O vapour, Mach diamonds), 1 = SRB, 2 = small jet
const PLUME_VS = `#version 300 es
  in vec3 aP; in vec3 aN; in vec3 aC; in vec2 aUV;
  uniform mat4 uVP, uM; uniform float uLen, uWide, uNeck;
  out vec2 vUV; out vec3 vW; out vec3 vN;
  void main(){
    float s=aUV.y; vec3 p=aP;                 // unit plume: axis -z, radius 1 at s=0
    float r=mix(1.0, uWide, pow(s,0.7)) * (1.0 - uNeck*sin(3.14159*min(s*3.0,1.0))*0.35);
    p.xy*=r; p.z*=uLen;
    vec4 w=uM*vec4(p,1.0); vW=w.xyz; vN=mat3(uM)*normalize(vec3(aN.xy,0.0)); vUV=aUV; gl_Position=uVP*w; }`;
const PLUME_FS = `#version 300 es
  precision highp float;
  in vec2 vUV; in vec3 vW; in vec3 vN; out vec4 o;
  uniform float uTime, uKind, uI, uDiam, uSeed; uniform vec3 uCam;
  ${NOISE}
  void main(){
    float s=vUV.y;
    vec3 V=normalize(uCam-vW), N=normalize(vN);
    float core=pow(abs(dot(N,V)),1.3);
    float n=fbm(vec3(vUV.x*6.0+uSeed, s*9.0-uTime*9.0, uSeed));
    vec3 c; float a;
    if(uKind<0.5){                               // RS-25: pale blue-white, translucent, Mach diamonds
      float dia=pow(0.5+0.5*cos(s*6.2832*uDiam),10.0)*exp(-s*2.2);
      a=core*(0.30*exp(-s*2.2)+1.3*dia*smoothstep(0.02,0.07,s))*(0.75+0.5*n);
      c=mix(vec3(0.62,0.78,1.0),vec3(1.0,0.86,0.72),dia);
      a+=core*exp(-s*30.0)*1.2;              // bright near the exit
    } else if(uKind<1.5){                        // SRB: blinding yellow-white, orange edges
      a=core*pow(1.0-s,1.2)*(0.6+0.7*n);
      c=mix(vec3(1.0,0.98,0.86),vec3(1.0,0.55,0.18),smoothstep(0.05,0.6,s)+0.4*(1.0-core));
      a*=1.6;
    } else {                                     // small jet (separation motors, RCS)
      a=core*pow(1.0-s,2.0)*(0.6+0.6*n); c=vec3(1.0,0.82,0.55);
    }
    a*=uI*smoothstep(1.0,0.75,s);
    o=vec4(c*a,a); }`;

// soft particles (smoke, steam, fire puffs); premultiplied colour in aC, alpha in aN.x, size in aN.y
const PART_VS = `#version 300 es
  in vec3 aP; in vec3 aN; in vec3 aC;
  uniform mat4 uVP; uniform float uScale;
  out vec4 vC; out float vK;
  void main(){ vec4 p=uVP*vec4(aP,1.0); gl_Position=p; gl_PointSize=clamp(aN.y*uScale/p.w,1.0,420.0); vC=vec4(aC,aN.x); vK=aN.z; }`;
const PART_FS = `#version 300 es
  precision mediump float; in vec4 vC; in float vK; out vec4 o;
  ${NOISE}
  void main(){ vec2 q=gl_PointCoord-0.5; float d=length(q)*2.0;
    float n=fbm(vec3(q*3.0, vK*13.0));
    float a=smoothstep(1.0,0.25,d+0.35*(n-0.5))*vC.a;
    o=vec4(vC.rgb*a, a*(1.0-step(0.5,fract(vK))*0.0)); }`;

// sky behind everything: stars, Milky Way band, Sun disc (direction-only, drawn at infinity)
const SKY_FS = `#version 300 es
  precision highp float; in vec2 vP; out vec4 o;
  uniform mat4 uIVP; uniform vec3 uSun; uniform float uStars, uTime;
  ${NOISE}
  float hs(vec3 p){ return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453); }
  void main(){
    vec4 a=uIVP*vec4(vP,-1.0,1.0), b=uIVP*vec4(vP,1.0,1.0);
    vec3 d=normalize(b.xyz/b.w-a.xyz/a.w);
    vec3 c=vec3(0.0);
    vec3 gal=normalize(vec3(0.3,-0.75,0.6));        // Milky Way plane (decorative orientation)
    float band=exp(-pow(dot(d,gal),2.0)*22.0);
    c+=vec3(0.55,0.6,0.75)*band*(0.25+0.75*fbm(d*7.0))*0.05*uStars;
    for(int k=0;k<3;k++){
      float sc=180.0+float(k)*210.0; vec3 q=d*sc; vec3 cell=floor(q); float r=hs(cell+float(k)*17.0);
      float th=0.982-band*0.03;
      if(r>th){ vec3 f=fract(q)-0.5; float s=exp(-dot(f,f)*(30.0+float(k)*20.0));
        float tw=0.75+0.25*sin(uTime*(1.0+r*4.0)+r*50.0);
        vec3 col=mix(vec3(1.0,0.82,0.65),vec3(0.7,0.82,1.0),hs(cell+3.1));
        c+=col*s*tw*(r-th)*55.0*uStars; }
    }
    float sd=dot(d,uSun);
    c+=vec3(1.0,0.97,0.9)*(smoothstep(0.99996,0.99999,sd)*40.0+pow(max(sd,0.0),900.0)*2.5+pow(max(sd,0.0),60.0)*0.25);
    o=vec4(c,1.0); }`;
const FULL_VS = `#version 300 es
  in vec3 aP; out vec2 vP; void main(){ vP=aP.xy; gl_Position=vec4(aP.xy,0.9999,1.0); }`;

// atmosphere: single-scattering ray march (Rayleigh + Mie) through a 100 km shell, drawn over the Earth.
// Output: in-scattered light (rgb) and transmittance (a) -> blend ONE, SRC_ALPHA.
const ATMO_FS = `#version 300 es
  precision highp float; in vec2 vP; out vec4 o;
  uniform mat4 uIVP; uniform vec3 uCamK, uSun, uEC; uniform float uR, uRa, uI;
  const vec3 BR=vec3(5.8e-3,13.5e-3,33.1e-3); const float BM=7e-3; const float HR=8.0, HM=1.2;
  vec2 rs(vec3 ro, vec3 rd, float r){ vec3 oc=ro-uEC; float b=dot(oc,rd), c=dot(oc,oc)-r*r, h=b*b-c; if(h<0.0) return vec2(1e9,-1e9); h=sqrt(h); return vec2(-b-h,-b+h); }
  void main(){
    vec4 a=uIVP*vec4(vP,-1.0,1.0), b=uIVP*vec4(vP,1.0,1.0);
    vec3 rd=normalize(b.xyz/b.w-a.xyz/a.w), ro=uCamK;
    vec2 ta=rs(ro,rd,uRa); if(ta.y<0.0){ o=vec4(0.0,0.0,0.0,1.0); return; }
    vec2 te=rs(ro,rd,uR);
    float t0=max(ta.x,0.0), t1=ta.y; if(te.x>0.0) t1=min(t1,te.x);
    float ds=(t1-t0)/16.0; vec3 sr=vec3(0.0), sm=vec3(0.0); float odr=0.0, odm=0.0;
    float mu=dot(rd,uSun);
    for(int i=0;i<16;i++){
      vec3 p=ro+rd*(t0+ds*(float(i)+0.5));
      float h=length(p-uEC)-uR; float dr=exp(-h/HR)*ds, dm=exp(-h/HM)*ds; odr+=dr; odm+=dm;
      vec2 ls=rs(p,uSun,uRa); float dl=ls.y/6.0, lr=0.0, lm=0.0;
      vec2 le=rs(p,uSun,uR); if(le.x>0.0){ continue; }
      for(int j=0;j<6;j++){ vec3 q=p+uSun*dl*(float(j)+0.5); float hq=length(q-uEC)-uR; lr+=exp(-hq/HR)*dl; lm+=exp(-hq/HM)*dl; }
      vec3 tau=BR*(odr+lr)+BM*1.1*(odm+lm); vec3 att=exp(-tau);
      sr+=dr*att; sm+=dm*att;
    }
    float pr=3.0/(16.0*3.14159)*(1.0+mu*mu);
    float g=0.76; float pm=3.0/(8.0*3.14159)*((1.0-g*g)*(1.0+mu*mu))/((2.0+g*g)*pow(1.0+g*g-2.0*g*mu,1.5));
    vec3 col=(sr*BR*pr+sm*BM*pm)*uI;
    vec3 T=exp(-(BR*odr+BM*1.1*odm));
    col=vec3(1.0)-exp(-col*1.2);
    o=vec4(col, (T.r+T.g+T.b)/3.0); }`;

// the Earth: day image (if it loaded) or a procedural fallback, night lights, ocean glint, clouds
const EARTH_VS = `#version 300 es
  in vec3 aP; in vec3 aN; in vec3 aC; in vec2 aUV;
  uniform mat4 uVP; uniform mat3 uRot; uniform vec3 uEC; uniform float uR;
  out vec3 vN; out vec2 vUV; out vec3 vW; out vec3 vE;
  void main(){ vec3 n=uRot*aP; vE=aP; vN=n; vUV=aUV; vW=uEC+n*uR; gl_Position=uVP*vec4(vW,1.0); }`;
const EARTH_FS = `#version 300 es
  precision highp float;
  in vec3 vN; in vec2 vUV; in vec3 vW; in vec3 vE; out vec4 o;
  uniform sampler2D uDay, uNight; uniform float uHasDay, uHasNight, uTime; uniform vec3 uSun, uCamK;
  ${NOISE}
  void main(){
    vec3 N=normalize(vN), V=normalize(uCamK-vW);
    float mu=dot(N,uSun);
    vec3 day; float ocean;
    if(uHasDay>0.5){ day=pow(texture(uDay,vUV).rgb,vec3(2.2)); ocean=smoothstep(0.02,0.08,day.b-day.r*0.9-0.01)*step(day.g,day.b*1.25); }
    else { float h=fbm(vE*3.2)+0.35*fbm(vE*9.0)-0.62; ocean=step(h,0.0);
           vec3 land=mix(vec3(0.16,0.22,0.09),vec3(0.42,0.36,0.22),smoothstep(0.0,0.4,fbm(vE*6.0)));
           land=mix(land,vec3(0.9),smoothstep(0.82,0.9,abs(vE.z)));
           day=pow(mix(land,vec3(0.02,0.07,0.2),ocean),vec3(1.0)); }
    float cl=smoothstep(0.52,0.78,fbm(vE*5.0+vec3(uTime*0.002,0.0,0.0)+fbm(vE*11.0)*0.6));
    cl*=1.0-smoothstep(0.85,0.95,abs(vE.z))*0.4;
    vec3 c=day*max(mu,0.0)*1.6;
    vec3 H=normalize(uSun+V); c+=vec3(1.0,0.9,0.75)*pow(max(dot(N,H),0.0),120.0)*ocean*1.6*step(0.0,mu);
    c=mix(c, vec3(1.0)*max(mu,0.0)*1.45, cl*0.85);
    float night=smoothstep(0.05,-0.12,mu);
    if(uHasNight>0.5){ c+=pow(texture(uNight,vUV).rgb,vec3(2.2))*vec3(1.0,0.75,0.45)*night*1.4*(1.0-cl*0.6); }
    o=vec4(c,1.0); }`;

// planets / Moon / Sun glints as sprites at "infinity"
const DOT_VS = `#version 300 es
  in vec3 aP; in vec3 aN; in vec3 aC;
  uniform mat4 uVP; out vec3 vC; out float vPh;
  void main(){ gl_Position=uVP*vec4(aP,1.0); gl_PointSize=aN.x; vC=aC; vPh=aN.y; }`;
const DOT_FS = `#version 300 es
  precision mediump float; in vec3 vC; in float vPh; out vec4 o;
  void main(){ vec2 q=gl_PointCoord-0.5; float d=length(q)*2.0;
    float disc=smoothstep(1.0,0.75,d*(vPh>0.5?1.0:2.6));
    float glow=exp(-d*d*6.0)*0.75;
    float lit=vPh>0.5? smoothstep(-0.25,0.15,-q.x+0.06):1.0;        // nearly-full Moon: thin dark limb
    vec3 c=vC*(disc*lit+glow*(vPh>0.5?0.15:1.0));
    o=vec4(c, max(disc,glow)); }`;
