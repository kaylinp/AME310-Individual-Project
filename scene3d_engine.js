// SCENE 3D ENGINE - a small WebGL2 renderer for the application views (no libraries needed).
// Reads the global SCENE object written by scene3d.py: meshes, particle flows, labels, camera views.
// Effects: lit metal and glass, glowing diffuser, star or studio background, animated flow particles
// colored by speed, animated rocket flame, spinning fan, orbit / zoom / pan with the mouse.
(function () {
  'use strict';
  const S = SCENE;
  const wrap = document.getElementById('wrap');
  const canvas = document.getElementById('gl');
  const over = document.getElementById('over');
  const octx = over.getContext('2d');
  const labelBox = document.getElementById('labels');
  const gl = canvas.getContext('webgl2', { antialias: true, premultipliedAlpha: false });
  if (!gl) { document.getElementById('nogl').style.display = 'flex'; return; }

  // ------------------------------------------------------------------ small math
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const len = (a) => Math.hypot(a[0], a[1], a[2]);
  const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  function basis(d) {
    const a = Math.abs(d[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0];
    const u = norm(cross(d, a));
    return [u, cross(d, u)];
  }
  function perspective(fov, asp, n, f) {
    const t = 1 / Math.tan(fov / 2), nf = 1 / (n - f);
    return [t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) * nf, -1, 0, 0, 2 * f * n * nf, 0];
  }
  function lookAt(e, c, up) {
    const z = norm(sub(e, c)), x = norm(cross(up, z)), y = cross(z, x);
    return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1];
  }
  function mmul(a, b) {                                   // column-major 4x4: a * b
    const r = new Array(16);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
      let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; r[i * 4 + j] = s;
    }
    return r;
  }
  function inv(m) {                                       // general 4x4 inverse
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
  const hex = (h) => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
  function turbo(x) {                                     // Google "Turbo" colormap (polynomial fit)
    x = Math.min(1, Math.max(0, x));
    return [0.13572138 + x * (4.6153926 + x * (-42.66032258 + x * (132.13108234 + x * (-152.94239396 + x * 59.28637943)))),
            0.09140261 + x * (2.19418839 + x * (4.84296658 + x * (-14.18503333 + x * (4.27729857 + x * 2.82956604)))),
            0.1066733 + x * (12.64194608 + x * (-60.58204836 + x * (110.36276771 + x * (-89.90310912 + x * 27.34824973))))]
      .map((v) => Math.min(1, Math.max(0, v)));
  }

  // ------------------------------------------------------------------ shaders
  function prog(vs, fs) {
    const p = gl.createProgram();
    for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name; u[nm] = gl.getUniformLocation(p, nm); }
    return { p, u };
  }
  const NOISE = `
    float h3(vec3 p){ p=fract(p*0.3183099+0.1); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
    float vn(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
      return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
                 mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
    float fbm(vec3 p){ return 0.55*vn(p)+0.28*vn(p*2.03)+0.17*vn(p*4.01); }`;
  const MESH = prog(`#version 300 es
    in vec3 aP; in vec3 aN; in vec2 aUV; out vec2 vUV;
    uniform mat4 uVP; uniform vec3 uSpinC; uniform float uSpin; uniform vec3 uLift; uniform float uRocketM;
    uniform float uFlame, uFlameK; uniform vec3 uFlameTop;
    out vec3 vW; out vec3 vN;
    void main(){
      vec3 p=aP, n=aN;
      if(uFlame>0.5){ p.z=uFlameTop.z+(p.z-uFlameTop.z)*uFlameK; p.xy=uFlameTop.xy+(p.xy-uFlameTop.xy)*(0.55+0.45*min(uFlameK,1.2)); }
      if(uSpin!=0.0){ float c=cos(uSpin), s=sin(uSpin); vec3 q=p-uSpinC;
        p=uSpinC+vec3(c*q.x-s*q.y, s*q.x+c*q.y, q.z); n=vec3(c*n.x-s*n.y, s*n.x+c*n.y, n.z); }
      if(uRocketM>0.5) p+=uLift;
      vUV=aUV; vW=p; vN=n; gl_Position=uVP*vec4(p,1.0); }`,
  `#version 300 es
    precision highp float;
    in vec3 vW; in vec3 vN; in vec2 vUV; out vec4 o;
    uniform sampler2D uTex; uniform float uUseTex;
    uniform vec3 uCol, uEmi, uCam, uFog, uRim, uSky, uGnd, uFlameTop;
    uniform float uOp, uMetal, uEmiS, uGlass, uPulse, uTime, uStripes, uGrid, uFlame, uFlameLen, uFogD, uFlameK, uGlowI;
    uniform vec3 uLift, uGlowP, uGridC;
    ${NOISE}
    void main(){
      vec3 V=normalize(uCam-vW);
      vec3 N=normalize(vN); if(dot(N,V)<0.0) N=-N;        // light the side that faces the camera
      float nv=max(dot(N,V),0.0);
      float fres=pow(1.0-nv,3.0);
      if(uFlame>0.5){                                   // animated exhaust flame (additive)
        float t=clamp((uFlameTop.z+uLift.z-vW.z)/(uFlameLen*max(uFlameK,0.05)),0.0,1.0);
        float n=fbm(vec3(vW.x*2.2,vW.y*2.2,vW.z*1.4+uTime*7.0));
        float core=pow(nv,1.6);
        float a=core*pow(1.0-t,1.4)*(0.55+0.65*n)*uOp*min(uFlameK,1.0);
        vec3 c=mix(vec3(1.0,0.97,0.88),vec3(1.0,0.55,0.15),smoothstep(0.0,0.35,t));
        c=mix(c,vec3(0.85,0.25,0.08),smoothstep(0.35,0.9,t));
        o=vec4(c*a*1.6,1.0); return; }               // premultiplied, drawn with ONE,ONE
      vec3 base=uCol;
      if(uUseTex>0.5) base=texture(uTex,vUV).rgb;            // decal (logo)
      if(uStripes>0.0){ float ang=atan(vW.y,vW.x); base*=0.82+0.18*smoothstep(0.35,0.5,abs(fract(ang*uStripes/6.2832)-0.5)); }
      if(uGrid>0.0){ vec2 g=abs(fract(vW.xy/uGrid)-0.5); float l=1.0-smoothstep(0.0,0.02,min(g.x,g.y));
        base=mix(base,uGridC,l*0.35); }
      vec3 L1=normalize(vec3(0.55,-0.45,0.75)), L2=normalize(vec3(-0.6,0.65,0.35));
      float d1=max(dot(N,L1),0.0), d2=max(dot(N,L2),0.0);
      vec3 H=normalize(L1+V);
      float shin=mix(20.0,110.0,uMetal);
      float sp=pow(max(dot(N,H),0.0),shin)*mix(0.12,0.75,uMetal);
      vec3 amb=mix(uGnd,uSky,N.z*0.5+0.5)*0.55;
      vec3 c=base*(amb+d1*vec3(1.0,0.95,0.88)*0.82+d2*vec3(0.5,0.6,0.9)*0.2);
      c+=sp*mix(vec3(1.0),base,uMetal*0.75);
      c+=uRim*fres*(0.16+uGlass*0.45);
      vec3 gd=vW-uGlowP; c+=base*vec3(1.0,0.55,0.22)*uGlowI/(1.0+dot(gd,gd)*0.05);   // engine-flame light
      float pulse=uPulse>0.5?(0.72+0.28*sin(uTime*2.6)):1.0;
      c+=uEmi*uEmiS*pulse*(0.55+0.9*fres);
      float a=uOp;
      if(uGlass>0.0) a=clamp(uOp+fres*0.35*uGlass,0.0,1.0);
      float fd=1.0-exp(-length(uCam-vW)*uFogD);
      c=mix(c,uFog,fd*0.55);
      c=c/(1.0+0.22*c);                                // gentle highlight roll-off
      o=vec4(c,a); }`);
  const PART = prog(`#version 300 es
    in vec3 aP; in vec4 aC; in float aS;
    uniform mat4 uVP; uniform float uScale, uMaxS;
    out vec4 vC;
    void main(){ vec4 p=uVP*vec4(aP,1.0); gl_Position=p; gl_PointSize=clamp(aS*uScale/p.w,1.5,uMaxS); vC=aC; }`,
  `#version 300 es
    precision mediump float; in vec4 vC; out vec4 o; uniform float uCore;
    void main(){ float d=length(gl_PointCoord-0.5)*2.0; float a=exp(-d*d*3.2)*(1.0-step(1.0,d));
      float core=exp(-d*d*16.0)*uCore; o=vec4((vC.rgb*1.15+core*0.22)*a*vC.a*0.8, a*vC.a); }`);
  const BG = prog(`#version 300 es
    in vec2 aP; out vec2 vP; void main(){ vP=aP; gl_Position=vec4(aP,0.999,1.0); }`,
  `#version 300 es
    precision highp float; in vec2 vP; out vec4 o;
    uniform mat4 uIVP; uniform float uSpace, uTime, uAlt, uStars; uniform vec3 uTop, uBot, uHor;
    ${NOISE}
    float hs(vec3 p){ return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453); }
    void main(){
      vec4 a=uIVP*vec4(vP,-1.0,1.0), b=uIVP*vec4(vP,1.0,1.0);
      vec3 dir=normalize(b.xyz/b.w-a.xyz/a.w);
      vec3 c=mix(uBot,uTop,smoothstep(-0.35,0.6,dir.z));
      c+=uHor*exp(-abs(dir.z+0.03)*7.0)*(1.0-uAlt);
      c=mix(c,vec3(0.004,0.006,0.016),uAlt*0.85);
      if(uSpace>0.5){
        float neb=fbm(dir*3.0+vec3(0.0,0.0,uTime*0.01));
        c+=vec3(0.18,0.08,0.32)*smoothstep(0.45,0.85,neb)*0.55+vec3(0.0,0.18,0.22)*smoothstep(0.55,0.95,fbm(dir*5.0+7.0))*0.35;
        vec3 q=dir*260.0; vec3 cell=floor(q); float r=hs(cell);
        if(r>0.985){ vec3 f=fract(q)-0.5; float s=exp(-dot(f,f)*28.0);
          float tw=0.65+0.35*sin(uTime*(1.5+r*3.0)+r*40.0); c+=vec3(0.85,0.9,1.0)*s*tw*(r-0.985)*90.0*uStars; }
      } else {
        float v=1.0-0.35*length(vP); c*=v;
      }
      o=vec4(c,1.0); }`);

  // ------------------------------------------------------------------ geometry
  function gridMesh(P, m, n) {                            // P: m x n points -> positions, normals, indices
    const pos = new Float32Array(m * n * 3), nor = new Float32Array(m * n * 3), idx = [];
    const at = (i, j) => P[i * n + j];
    for (let i = 0; i < m; i++) for (let j = 0; j < n; j++) {
      const p = at(i, j);
      const ti = sub(at(Math.min(i + 1, m - 1), j), at(Math.max(i - 1, 0), j));
      const tj = sub(at(i, (j + 1) % n), at(i, (j - 1 + n) % n));
      let nn = cross(tj, ti); if (len(nn) < 1e-9) nn = [0, 0, 1];
      nn = norm(nn);
      pos.set(p, (i * n + j) * 3); nor.set(nn, (i * n + j) * 3);
    }
    for (let i = 0; i < m - 1; i++) for (let j = 0; j < n - 1; j++) {
      const a = i * n + j, b = a + 1, c = a + n, d = c + 1; idx.push(a, c, b, b, c, d);
    }
    return { pos, nor, idx: new Uint32Array(idx) };
  }
  function lathe(M) {                                     // surface around the axis p0 -> p1, radius profile r
    const p0 = M.p0, p1 = M.p1, r = M.r, m = r.length, n = (M.seg || 56) + 1;
    const ax = sub(p1, p0), d = norm(ax), [u, v] = basis(d), P = [];
    for (let i = 0; i < m; i++) {
      const t = i / (m - 1), c0 = add(p0, mul(ax, t));
      for (let j = 0; j < n; j++) {
        const th = (j / (n - 1)) * 2 * Math.PI, c = Math.cos(th), s = Math.sin(th);
        const k = M.sq ? 1 / Math.max(Math.abs(c), Math.abs(s)) : 1;
        P.push(add(c0, add(mul(u, r[i] * k * c), mul(v, r[i] * k * s))));
      }
    }
    return gridMesh(P, m, n);
  }
  function box(M) {
    const [x0, y0, z0] = M.min, [x1, y1, z1] = M.max, pos = [], nor = [], idx = [];
    const F = [[[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0]],
               [[x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [0, 1, 0]],
               [[x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [-1, 0, 0]],
               [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1], [1, 0, 0]],
               [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1]],
               [[x0, y1, z0], [x1, y1, z0], [x1, y0, z0], [x0, y0, z0], [0, 0, -1]]];
    F.forEach((f, k) => { for (let q = 0; q < 4; q++) { pos.push(...f[q]); nor.push(...f[4]); }
      idx.push(4 * k, 4 * k + 1, 4 * k + 2, 4 * k, 4 * k + 2, 4 * k + 3); });
    return { pos: new Float32Array(pos), nor: new Float32Array(nor), idx: new Uint32Array(idx) };
  }
  function poly(M) {                                      // flat convex polygon (fins, blades)
    const p = M.pts, nn = norm(cross(sub(p[1], p[0]), sub(p[2], p[0]))), pos = [], nor = [], idx = [];
    p.forEach((q) => { pos.push(...q); nor.push(...nn); });
    for (let i = 1; i < p.length - 1; i++) idx.push(0, i, i + 1);
    return { pos: new Float32Array(pos), nor: new Float32Array(nor), idx: new Uint32Array(idx) };
  }
  function decal(M) {                                     // textured sticker: on a vertical cone band, or a flat quad
    const pos = [], nor = [], uv = [], idx = [];
    if (M.shape === 'cone') {
      const m = M.zs.length, n = 40;
      for (let i = 0; i < m; i++) for (let j = 0; j < n; j++) {
        const ph = M.phi0 - M.phiW / 2 + M.phiW * j / (n - 1), r = M.rs[i];
        pos.push(r * Math.cos(ph), r * Math.sin(ph), M.zs[i]); nor.push(Math.cos(ph), Math.sin(ph), 0.25);
        uv.push(j / (n - 1), i / (m - 1));
      }
      for (let i = 0; i < m - 1; i++) for (let j = 0; j < n - 1; j++) { const a = i * n + j; idx.push(a, a + n, a + 1, a + 1, a + n, a + n + 1); }
    } else {
      const o = M.o, ex = M.ex, ey = M.ey, nn = norm(cross(ex, ey));
      [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(([a, b]) => { pos.push(...add(o, add(mul(ex, a), mul(ey, b)))); nor.push(...nn); uv.push(a, b); });
      idx.push(0, 1, 2, 0, 2, 3);
    }
    return { pos: new Float32Array(pos), nor: new Float32Array(nor), uv: new Float32Array(uv), idx: new Uint32Array(idx) };
  }
  const textures = {};
  for (const [name, src] of Object.entries(S.textures || {})) {
    const tex = gl.createTexture(), img = new Image();
    img.onload = () => {
      gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const ext = gl.getExtension('EXT_texture_filter_anisotropic');
      if (ext) gl.texParameterf(gl.TEXTURE_2D, ext.TEXTURE_MAX_ANISOTROPY_EXT, 8);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); textures[name].ready = true;
    };
    textures[name] = { tex, ready: false }; img.src = src;
  }
  const meshes = S.meshes.map((M) => {
    const g = M.kind === 'lathe' ? lathe(M) : M.kind === 'box' ? box(M) : M.kind === 'decal' ? decal(M) : poly(M);
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    for (const [name, data] of [['aP', g.pos], ['aN', g.nor]]) {
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(MESH.p, name); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
    }
    if (g.uv) {
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, g.uv, gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(MESH.p, 'aUV'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    }
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.idx, gl.STATIC_DRAW);
    let c = [0, 0, 0]; for (let i = 0; i < g.pos.length; i += 3) c = add(c, [g.pos[i], g.pos[i + 1], g.pos[i + 2]]);
    return Object.assign({}, M, { vao, n: g.idx.length, center: mul(c, 3 / g.pos.length),
      col: hex(M.color || '#888888'), emiC: hex(M.emissive || '#000000') });
  });

  // ------------------------------------------------------------------ particle flows
  const flows = (S.flows || []).map((F) => {
    const P = F.path, cum = [0];
    for (let i = 1; i < P.length; i++) cum.push(cum[i - 1] + len(sub(P[i], P[i - 1])));
    const L = cum[cum.length - 1], seg = [];
    for (let i = 0; i < P.length - 1; i++) { const d = norm(sub(P[i + 1], P[i])); seg.push([d, ...basis(d)]); }
    const parts = [];
    for (let k = 0; k < F.count; k++) {
      const rf = F.wall ? 0.82 + 0.12 * Math.random() : Math.sqrt(Math.random()) * (F.rmax || 0.85);
      parts.push({ s: Math.random() * L, rf, a: Math.random() * 6.2832, sz: 0.7 + 0.6 * Math.random() });
    }
    return Object.assign({}, F, { cum, L, seg, parts });
  });
  function sample(F, s) {                                 // point on the flow path at arc length s
    const c = F.cum; let i = 0;
    while (i < c.length - 2 && c[i + 1] < s) i++;
    const t = Math.min(1, Math.max(0, (s - c[i]) / ((c[i + 1] - c[i]) || 1)));
    const P = F.path;
    return { p: add(P[i], mul(sub(P[i + 1], P[i]), t)), r: F.radius[i] + (F.radius[i + 1] - F.radius[i]) * t,
             v: F.speed[i] + (F.speed[i + 1] - F.speed[i]) * t, b: F.seg[i] };
  }
  const nPart = flows.reduce((a, F) => a + F.count, 0);
  const pPos = new Float32Array(nPart * 3), pCol = new Float32Array(nPart * 4), pSz = new Float32Array(nPart);
  const pvao = gl.createVertexArray(); gl.bindVertexArray(pvao);
  const pbuf = {};
  for (const [name, size, data] of [['aP', 3, pPos], ['aC', 4, pCol], ['aS', 1, pSz]]) {
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
    const loc = gl.getAttribLocation(PART.p, name); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
    pbuf[name] = [b, data];
  }
  // ------------------------------------------------------------------ mission state (filled further down)
  const MS = S.mission || null;
  const st = { phase: 'idle', tl: 0, lift: 0, vel: 0, flameK: MS && MS.type === 'rocket' ? 0 : 1, power: 1, heat: 0,
               cool: 0, front: -1, temp: 22, shake: 0, alt: 0, done: false };

  function stepParticles(dt) {
    let q = 0;
    for (const F of flows) {
      const gain = (F.ac ? st.power : 1) * (F.ignite ? Math.min(1, st.flameK) : 1);
      const lift = F.rocket ? st.lift : 0;
      const sp = F.fire && F.rocket ? 1 + st.flameK * 0.6 : 1;
      for (const P of F.parts) {
        let o = sample(F, P.s);
        P.s += (o.v / S.vmax) * S.visSpeed * dt * sp * (F.ac ? Math.max(st.power, 0.05) : 1);
        if (P.s > F.L) { P.s -= F.L; P.rf = F.wall ? 0.82 + 0.12 * Math.random() : Math.sqrt(Math.random()) * (F.rmax || 0.85); P.a = Math.random() * 6.2832; }
        if (P.s < 0) P.s += F.L;
        o = sample(F, P.s);
        const [, u, v] = o.b, rr = o.r * P.rf;
        const swirl = F.fire ? P.a + P.s * 0.4 : P.a;
        const pos = add(o.p, add(mul(u, rr * Math.cos(swirl)), mul(v, rr * Math.sin(swirl))));
        pos[2] += lift;
        pPos.set(pos, q * 3);
        let col, al = 1;
        const fade = F.fadeEnd ? Math.min(1, (F.L - P.s) / (0.35 * F.L)) : 1;
        const fin = F.fadeIn ? Math.min(1, P.s / (0.08 * F.L)) : 1;
        if (F.fire) { const tt = P.s / F.L; col = [1.0, 0.85 - 0.55 * tt, 0.55 - 0.5 * tt]; al = (1 - tt) * 0.9; }
        else if (F.back) { col = [1.0, 0.22, 0.32]; al = 0.95; }
        else col = turbo(Math.abs(o.v) / S.vmax);
        pCol.set([col[0], col[1], col[2], al * fade * fin * gain], q * 4);
        pSz[q] = F.size * P.sz;
        q++;
      }
    }
    for (const k in pbuf) { const [b, d] = pbuf[k]; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); }
  }

  // ------------------------------------------------------------------ extra particle systems (smoke, heat haze)
  function makeSys(max) {
    const s = { max, n: 0, pos: new Float32Array(max * 3), col: new Float32Array(max * 4), sz: new Float32Array(max), buf: {} };
    s.vao = gl.createVertexArray(); gl.bindVertexArray(s.vao);
    for (const [name, size, data] of [['aP', 3, s.pos], ['aC', 4, s.col], ['aS', 1, s.sz]]) {
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
      const loc = gl.getAttribLocation(PART.p, name); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
      s.buf[name] = [b, data];
    }
    s.upload = () => { for (const k in s.buf) { const [b, d] = s.buf[k]; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); } };
    return s;
  }
  // smoke: world-fixed puffs (launch clouds, trail, oxygen venting)
  const smoke = makeSys(2600), puffs = [];
  const GZ = MS && MS.ground != null ? MS.ground : -2.7;
  function puff(p, v, life, s0, s1, warm) { if (puffs.length >= smoke.max) puffs.shift(); puffs.push({ p, v, age: 0, life, s0, s1, warm, r: Math.random() }); }
  function stepSmoke(dt) {
    let q = 0;
    for (let i = puffs.length - 1; i >= 0; i--) { const P = puffs[i]; P.age += dt; if (P.age > P.life) puffs.splice(i, 1); }
    for (const P of puffs) {
      P.v = mul(P.v, Math.exp(-dt * 0.9));
      P.v[2] += 0.25 * dt;                                     // warm smoke rises a little
      P.p = add(P.p, mul(P.v, dt));
      if (P.p[2] < GZ + 0.45) {                                // hits the pad: spreads sideways
        P.p[2] = GZ + 0.45; const h = [P.p[0], P.p[1], 0], hl = len(h) || 1;
        const spd = Math.max(3.5, Math.abs(P.v[2]) * 0.8); P.v = [h[0] / hl * spd, h[1] / hl * spd, 0.7];
      }
      const a = P.age / P.life, alpha = Math.min(1, P.age / 0.35) * Math.pow(1 - a, 1.3) * 0.32;
      const g = 0.62 + 0.3 * P.r, w = Math.max(0, 1 - P.age / 0.9) * P.warm;
      smoke.pos.set(P.p, q * 3);
      smoke.col.set([g + w * 0.4, g + w * 0.05, g - w * 0.35, alpha], q * 4);
      smoke.sz[q] = P.s0 + (P.s1 - P.s0) * Math.sqrt(a);
      q++;
    }
    smoke.n = q; smoke.upload();
  }
  // heat haze (A/C mission): warm shimmer that turns into drifting cool sparkles when the cold front passes
  const heat = makeSys(1100), hp = [];
  if (MS && MS.type === 'ac') {
    const [Wr, Dr, Hr] = MS.room;
    for (let i = 0; i < heat.max; i++) hp.push({ p: [0.2 + Math.random() * (Wr - 0.4), (Math.random() - 0.5) * (Dr - 0.4), Math.random() * Hr],
      ph: Math.random() * 6.28, cold: 0, r: Math.random() });
  }
  function stepHeat(dt) {
    if (!hp.length) return;
    const [Wr, Dr, Hr] = MS.room, O = MS.outlet;
    let q = 0;
    for (const P of hp) {
      const d = len(sub(P.p, O));
      if (st.front > 0 && d < st.front) P.cold = Math.min(1, P.cold + dt * 1.5);
      if (st.phase === 'idle') P.cold = 0;
      const wob = Math.sin(T * 1.7 + P.ph) * 0.12;
      if (P.cold < 0.5) { P.p[2] += (0.22 + 0.2 * P.r) * dt; if (P.p[2] > Hr) P.p[2] = 0.05; }
      else { P.p[2] -= (0.1 + 0.08 * P.r) * dt; if (P.p[2] < 0.05) P.p[2] = Hr - 0.05; }
      const x = P.p[0] + wob * 0.3, y = P.p[1] + Math.cos(T * 1.3 + P.ph) * 0.08;
      heat.pos.set([x, y, P.p[2]], q * 3);
      const warm = [1.0, 0.42 + 0.2 * P.r, 0.12], cold = [0.55, 0.85, 1.0];
      const c = [0, 1, 2].map((k) => warm[k] + (cold[k] - warm[k]) * P.cold);
      const tw = P.cold > 0.5 ? 0.45 + 0.55 * Math.max(0, Math.sin(T * 4 + P.ph * 3)) : 0.55 + 0.45 * Math.sin(T * 2 + P.ph);
      const edge = st.front > 0 ? Math.max(0, 1 - Math.abs(st.front - d) / 0.45) : 0;          // glowing cold front
      heat.col.set([c[0] + edge * 0.3, c[1] + edge * 0.15, c[2] + edge * 0.1, st.heat * (tw * (P.cold > 0.5 ? 0.7 : 0.55) + edge * 1.4)], q * 4);
      heat.sz[q] = (P.cold > 0.5 ? 0.07 : 0.16 + 0.1 * P.r) * (1 + edge * 1.6);
      q++;
    }
    heat.n = q; heat.upload();
  }

  // ------------------------------------------------------------------ labels
  const labels = (S.labels || []).map((L) => {
    const d = document.createElement('div');
    d.className = 'lab' + (L.big ? ' big' : '');
    d.innerHTML = L.text; d.style.borderColor = L.color; d.style.color = L.color;
    labelBox.appendChild(d);
    return Object.assign({}, L, { el: d });
  });

  // ------------------------------------------------------------------ camera + controls
  const views = S.views; let viewName = Object.keys(views)[0];
  const cam = Object.assign({}, views[viewName]); let goal = Object.assign({}, cam);
  let auto = true, showLabels = true, dragging = 0, lx = 0, ly = 0, idle = 0;
  function setView(n) { viewName = n; goal = Object.assign({}, views[n]); document.querySelectorAll('.vbtn').forEach((b) => b.classList.toggle('on', b.dataset.v === n)); }
  const bar = document.getElementById('bar');
  Object.keys(views).forEach((n) => { const b = document.createElement('button'); b.className = 'vbtn'; b.dataset.v = n; b.textContent = n; b.onclick = () => setView(n); bar.appendChild(b); });
  const ba = document.createElement('button'); ba.className = 'vbtn tog on'; ba.textContent = 'Auto-rotate';
  ba.onclick = () => { auto = !auto; ba.classList.toggle('on', auto); }; bar.appendChild(ba);
  const bl = document.createElement('button'); bl.className = 'vbtn tog on'; bl.textContent = 'Labels';
  bl.onclick = () => { showLabels = !showLabels; bl.classList.toggle('on', showLabels); labelBox.style.display = showLabels ? '' : 'none'; }; bar.appendChild(bl);
  setView(viewName);
  canvas.addEventListener('pointerdown', (e) => { dragging = e.button === 2 || e.shiftKey ? 2 : 1; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId); idle = 0; });
  canvas.addEventListener('pointerup', () => { dragging = 0; });
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; idle = 0;
    if (dragging === 1) { goal.yaw -= dx * 0.008; goal.pitch = Math.max(-1.45, Math.min(1.45, goal.pitch + dy * 0.008)); }
    else { const [r, u] = camAxes(goal); const k = goal.dist * 0.0016; goal.target = add(goal.target, add(mul(r, -dx * k), mul(u, dy * k))); }
  });
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); goal.dist = Math.max(0.6, Math.min(140, goal.dist * Math.exp(e.deltaY * 0.0012))); idle = 0; }, { passive: false });
  canvas.addEventListener('dblclick', () => setView(viewName));
  function eyeOf(c) { return add(c.target, mul([Math.cos(c.pitch) * Math.cos(c.yaw), Math.cos(c.pitch) * Math.sin(c.yaw), Math.sin(c.pitch)], c.dist)); }
  function camAxes(c) { const f = norm(sub(c.target, eyeOf(c))), r = norm(cross(f, [0, 0, 1])); return [r, cross(r, f)]; }

  // ------------------------------------------------------------------ mission panel, countdown, telemetry, finale
  const el = (tag, cls, html, parent) => { const d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; (parent || wrap).appendChild(d); return d; };
  let panel, big, hud, fin, thermo;
  if (MS) {
    panel = el('div', 'mpanel');
    const rocket = MS.type === 'rocket';
    const name = rocket ? 'FINAL MISSION · LAUNCH' : 'FINAL MISSION · HEAT-WAVE RESCUE';
    if (MS.armed) {
      panel.innerHTML = `<div class="mk">${name}</div><div class="ms">Design approved: all 8 standards met</div>`;
      const go = el('button', 'gobtn', rocket ? 'LAUNCH' : 'START THE HEAT WAVE', panel);
      go.onclick = () => startMission();
    } else {
      const dots = Array.from({ length: 8 }, (_, i) => `<i class="${i < MS.nMet ? 'on' : ''}"></i>`).join('');
      panel.innerHTML = `<div class="mk">🔒 ${name}</div><div class="ms">Meet all 8 performance standards to unlock (${MS.nMet} of 8)</div><div class="dots">${dots}</div>`;
      panel.classList.add('locked');
    }
    big = el('div', 'bigtxt', '');
    hud = el('div', 'hud', ''); hud.style.display = 'none';
    fin = el('div', 'final', ''); fin.style.display = 'none';
    if (!rocket) { thermo = el('div', 'thermo', '<div class="tt">ROOM</div><div class="tube"><div class="fill"></div></div><div class="tv">22 °C</div>'); thermo.style.display = 'none'; }
  }
  function startMission() {
    st.phase = 'run'; st.tl = 0; st.done = false; st.lift = 0; st.vel = 0; st.front = -1; puffs.length = 0;
    panel.style.display = 'none'; fin.style.display = 'none'; auto = false; ba.classList.remove('on');
    if (MS.type === 'rocket') { st.flameK = 0; goal = { target: [0, 0, 5.5], dist: 36, yaw: cam.yaw, pitch: 0.1 }; }
    else { goal = Object.assign({}, views[Object.keys(views)[0]]); thermo.style.display = ''; hud.style.display = ''; }
  }
  function finish(html) {
    st.done = true; fin.innerHTML = html; fin.style.display = '';
    const again = el('button', 'gobtn small', 'Replay', fin); again.onclick = () => startMission();
    const back = el('button', 'gobtn small ghost', 'Back to the design view', fin); back.onclick = () => resetMission();
  }
  function resetMission() {
    st.phase = 'idle'; st.lift = 0; st.vel = 0; st.flameK = MS.type === 'rocket' ? 0 : 1; st.power = 1; st.heat = 0; st.front = -1;
    puffs.length = 0; fin.style.display = 'none'; hud.style.display = 'none'; big.textContent = ''; panel.style.display = '';
    if (thermo) thermo.style.display = 'none'; setView(Object.keys(views)[0]);
  }
  const ease = (x) => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
  function stepMission(dt) {
    if (!MS) return;
    const nozzle = MS.nozzle || [0, 0, -1.6];
    if (MS.type === 'rocket') {
      if (st.phase === 'idle') {                                       // oxygen vents while it waits on the pad
        if (Math.random() < dt * 10) puff([MS.vent[0], MS.vent[1] + (Math.random() - 0.5) * 0.2, MS.vent[2]], [1.2 + Math.random(), (Math.random() - 0.5) * 0.6, -0.4], 2.5, 0.25, 1.4, 0);
        return;
      }
      st.tl += dt; const tl = st.tl;
      const cd = 5 - Math.floor(tl);
      if (tl < 5) big.innerHTML = `<span class="tminus">T−${cd}</span>` + (tl > 3.4 ? '<span class="cap">IGNITION</span>' : '');
      else if (tl < 7.5) big.innerHTML = '<span class="lift">LIFTOFF</span>';
      else big.textContent = '';
      st.flameK = tl < 3.4 ? 0 : tl < 5 ? ease((tl - 3.4) / 1.6) : 1 + Math.min(0.35, (tl - 5) * 0.05);
      if (tl > 5.3) { const a = 2.0 + 0.25 * (tl - 5.3); st.vel += a * dt; st.lift += st.vel * dt; }
      st.shake = tl > 3.4 ? Math.max(0, 1 - Math.max(0, tl - 8) / 4) * 0.09 : 0;
      st.alt = Math.min(1, st.lift / 220);
      if (st.flameK > 0.25) {                                          // exhaust smoke: pad clouds, then a trail
        const n = Math.floor(dt * (st.lift < 8 ? 190 : 110) + Math.random());
        const ex = add(nozzle, [0, 0, st.lift]);
        for (let i = 0; i < n; i++) {
          const a = Math.random() * 6.283, r = Math.random() * 0.7;
          const p = add(ex, [Math.cos(a) * r, Math.sin(a) * r, -0.3 - Math.random() * 0.6]);
          if (st.lift < 8) puff(p, [Math.cos(a) * 2.2, Math.sin(a) * 2.2, -9 - Math.random() * 4], 5 + Math.random() * 4, 2.2, 11, 1);
          else puff(p, [Math.cos(a) * 0.6, Math.sin(a) * 0.6, -0.6 - Math.random() * 0.8], 7 + Math.random() * 4, 1.6, 7 + st.lift * 0.02, 1);
        }
      }
      if (tl > 5) {                                                    // camera follows the rocket
        goal.target = [0, 0, st.lift + 1.0]; cam.target = [cam.target[0], cam.target[1], goal.target[2] - 0.4];
        goal.dist = Math.min(70, 38 + st.lift * 0.12); goal.pitch = Math.max(-0.12, 0.1 - st.lift * 0.002);
        goal.yaw += dt * 0.05;
      }
      if (tl > 3) { hud.style.display = '';
        hud.innerHTML = `<b>T+${Math.max(0, tl - 5).toFixed(1)} s</b> · ALT ${(st.lift * 0.09).toFixed(2)} km · SPEED ${(st.vel * 110).toFixed(0)} km/h` +
          `<br><span>Feed diffusers: ${MS.V1} → ${MS.V2} m/s · Cp ${MS.Cp} · propellant reaching the injector at higher pressure</span>`; }
      if (tl > 18 && !st.done) finish(`<div class="fk">MISSION SUCCESS</div><div class="fs">Your diffusers slowed the propellant from <b>${MS.V1}</b> to <b>${MS.V2} m/s</b> and recovered <b>Cp = ${MS.Cp}</b> of its dynamic pressure, so the injector got a steady, high-pressure feed.</div>`);
    } else {
      if (st.phase === 'idle') { st.power = 1; st.heat = 0; return; }
      st.tl += dt; const tl = st.tl;
      if (tl < 3.0) {                                                  // heat wave: A/C off, room heats up
        st.power = Math.max(0, 1 - tl / 0.8); st.heat = ease(tl / 2.2); st.temp = 22 + 13 * ease(tl / 2.6); st.front = -1;
        big.innerHTML = tl > 0.4 ? '<span class="warn">HEAT WAVE · 35 °C OUTSIDE</span>' : '';
      } else {                                                          // A/C on: cool front spreads from the outlet
        st.power = ease((tl - 3) / 1.2); st.front = Math.max(0, (tl - 3.6) * 1.15);
        st.temp = 35 - 13 * ease((tl - 4) / 9); st.heat = 1;
        big.innerHTML = tl < 6 ? '<span class="cool">A/C ON · YOUR DIFFUSER ENGAGED</span>' : '';
      }
      st.cool = Math.max(0, Math.min(1, (35 - st.temp) / 13));
      const f = thermo.querySelector('.fill'), v = thermo.querySelector('.tv');
      f.style.height = (20 + 70 * (st.temp - 18) / 20) + '%';
      f.style.background = st.temp > 28 ? 'linear-gradient(0deg,#ff7a2f,#ff3b3b)' : 'linear-gradient(0deg,#2f9bff,#45C4C9)';
      v.textContent = st.temp.toFixed(1) + ' °C';
      hud.innerHTML = `<b>${st.temp > 28 ? 'ROOM OVERHEATING' : st.temp > 23 ? 'COOLING…' : 'COMFORTABLE'}</b> · outlet air ${MS.V2} m/s (quiet, no drafts)` +
        `<br><span>Duct ${MS.V1} m/s → diffuser → ${MS.V2} m/s · fan pressure saved: Cp ${MS.Cp}</span>`;
      if (tl > 13.5 && !st.done) finish(`<div class="fk cool">COMFORT ACHIEVED</div><div class="fs">The room dropped from <b>35 °C</b> to <b>22 °C</b>. Your diffuser slowed the air from <b>${MS.V1}</b> to <b>${MS.V2} m/s</b>, so it spreads quietly with no drafts, and recovered <b>Cp = ${MS.Cp}</b> of its dynamic pressure, so the fan works less.</div>`);
    }
  }

  // ------------------------------------------------------------------ resize
  let W = 1, H = 1, DPR = 1;
  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 2); W = wrap.clientWidth; H = wrap.clientHeight;
    canvas.width = W * DPR; canvas.height = H * DPR; over.width = W * DPR; over.height = H * DPR;
    canvas.style.width = over.style.width = W + 'px'; canvas.style.height = over.style.height = H + 'px';
  }
  window.addEventListener('resize', resize); resize();

  const bgvao = gl.createVertexArray(); gl.bindVertexArray(bgvao);
  const bgb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bgb);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const bgl = gl.getAttribLocation(BG.p, 'aP'); gl.enableVertexAttribArray(bgl); gl.vertexAttribPointer(bgl, 2, gl.FLOAT, false, 0, 0);

  // ------------------------------------------------------------------ draw
  const sky = hex(S.sky || '#2a3a5a'), gnd = hex(S.ground || '#141a24'), fog = hex(S.fog || '#0b1020'), rim = hex(S.rim || '#7fb8ff');
  const warmRim = [1.0, 0.55, 0.3], gridCool = [0.27, 0.77, 0.79], gridWarm = [1.0, 0.45, 0.2];
  const mix3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  let last = performance.now(), T = 0;
  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000); last = now; T += dt; idle += dt;
    stepMission(dt);
    if (auto && !dragging && idle > 1.2) goal.yaw += dt * 0.12;
    const k = 1 - Math.exp(-dt * 6);
    cam.yaw += (goal.yaw - cam.yaw) * k; cam.pitch += (goal.pitch - cam.pitch) * k; cam.dist += (goal.dist - cam.dist) * k;
    cam.target = add(cam.target, mul(sub(goal.target, cam.target), k));
    let eye = eyeOf(cam);
    let tgt = cam.target;
    if (st.shake > 0) { const j = [(Math.random() - 0.5), (Math.random() - 0.5), (Math.random() - 0.5)]; eye = add(eye, mul(j, st.shake * cam.dist * 0.04)); tgt = add(tgt, mul(j, st.shake * 0.3)); }
    const VP = mmul(perspective(0.75, W / H, Math.max(0.05, cam.dist * 0.01), cam.dist * 30 + 400), lookAt(eye, tgt, [0, 0, 1]));
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const heatK = MS && MS.type === 'ac' && st.phase === 'run' ? st.heat * (1 - st.cool) : 0;
    // background
    gl.disable(gl.DEPTH_TEST); gl.useProgram(BG.p); gl.bindVertexArray(bgvao);
    gl.uniformMatrix4fv(BG.u.uIVP, false, inv(VP)); gl.uniform1f(BG.u.uSpace, S.space ? 1 : 0); gl.uniform1f(BG.u.uTime, T);
    gl.uniform1f(BG.u.uAlt, st.alt); gl.uniform1f(BG.u.uStars, 1 + st.alt * 1.5);
    gl.uniform3fv(BG.u.uHor, S.horizon ? hex(S.horizon) : [0, 0, 0]);
    gl.uniform3fv(BG.u.uTop, hex(S.bgTop)); gl.uniform3fv(BG.u.uBot, mix3(hex(S.bgBot), [0.25, 0.07, 0.02], heatK * 0.8)); gl.drawArrays(gl.TRIANGLES, 0, 3);
    // meshes: opaque, then transparent far -> near, then additive (glow), then flame
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.useProgram(MESH.p);
    const U = MESH.u;
    const lift = [0, 0, st.lift];
    const flick = st.flameK > 0 ? st.flameK * (0.85 + 0.3 * Math.random()) : 0;
    gl.uniformMatrix4fv(U.uVP, false, VP); gl.uniform3fv(U.uCam, eye); gl.uniform3fv(U.uFog, fog); gl.uniform1f(U.uFogD, S.fogD || 0.01);
    gl.uniform3fv(U.uRim, mix3(rim, warmRim, heatK)); gl.uniform3fv(U.uSky, sky); gl.uniform3fv(U.uGnd, gnd); gl.uniform1f(U.uTime, T);
    gl.uniform3fv(U.uLift, lift); gl.uniform1f(U.uFlameK, Math.max(st.flameK, 0.0001));
    gl.uniform3fv(U.uGlowP, add(MS && MS.nozzle ? MS.nozzle : [0, 0, -1.6], [0, 0, st.lift - 1.5]));
    gl.uniform1f(U.uGlowI, MS && MS.type === 'rocket' ? flick * 1.6 : 0);
    gl.uniform3fv(U.uGridC, mix3(gridCool, gridWarm, heatK));
    const draw = (M) => {
      if (M.arm && st.phase === 'run' && st.tl > 3.0) return;               // umbilical arms swing away at ignition
      if (M.flame && st.flameK <= 0.001) return;
      if (M.tex && !(textures[M.tex] && textures[M.tex].ready)) return;
      gl.uniform1f(U.uUseTex, M.tex ? 1 : 0);
      if (M.tex) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, textures[M.tex].tex); gl.uniform1i(U.uTex, 0);
        gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -2); } else gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.uniform3fv(U.uCol, M.col); gl.uniform3fv(U.uEmi, M.emiC);
      gl.uniform1f(U.uEmiS, (M.emi || 0) * (M.power ? st.power : 1) * (M.hot ? heatK : 1));
      gl.uniform1f(U.uOp, M.opacity == null ? 1 : M.opacity); gl.uniform1f(U.uMetal, M.metal || 0); gl.uniform1f(U.uGlass, M.glass || 0);
      gl.uniform1f(U.uPulse, M.pulse ? 1 : 0); gl.uniform1f(U.uStripes, M.stripes || 0); gl.uniform1f(U.uGrid, M.grid || 0);
      gl.uniform1f(U.uFlame, M.flame ? 1 : 0); gl.uniform1f(U.uFlameLen, M.flameLen || 1); gl.uniform3fv(U.uFlameTop, M.p0 || [0, 0, 0]);
      if (M.spin) M.ang = (M.ang || 0) + M.spin * st.power * dt;
      gl.uniform3fv(U.uSpinC, M.spinC || [0, 0, 0]); gl.uniform1f(U.uSpin, M.spin ? M.ang : 0);
      gl.uniform1f(U.uRocketM, M.rocket ? 1 : 0);
      gl.bindVertexArray(M.vao); gl.drawElements(gl.TRIANGLES, M.n, gl.UNSIGNED_INT, 0);
    };
    gl.disable(gl.BLEND); gl.depthMask(true);
    meshes.filter((M) => !M.flame && !M.additive && (M.opacity == null || M.opacity >= 1) && !M.glass).forEach(draw);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    meshes.filter((M) => !M.flame && !M.additive && ((M.opacity != null && M.opacity < 1) || M.glass))
      .map((M) => [len(sub(add(M.center, M.rocket ? lift : [0, 0, 0]), eye)), M]).sort((a, b) => b[0] - a[0]).forEach((x) => draw(x[1]));
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
    meshes.filter((M) => M.additive && !M.flame).forEach(draw);
    gl.blendFunc(gl.ONE, gl.ONE);
    meshes.filter((M) => M.flame).forEach(draw);
    // particles: flow (additive), smoke (soft, normal blend), heat haze (additive)
    gl.useProgram(PART.p);
    gl.uniformMatrix4fv(PART.u.uVP, false, VP); gl.uniform1f(PART.u.uScale, H * DPR * 0.5);
    stepSmoke(dt);
    if (smoke.n) { gl.bindVertexArray(smoke.vao); gl.uniform1f(PART.u.uCore, 0); gl.uniform1f(PART.u.uMaxS, 480);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.drawArrays(gl.POINTS, 0, smoke.n); }
    stepParticles(dt);
    gl.bindVertexArray(pvao); gl.uniform1f(PART.u.uCore, 1); gl.uniform1f(PART.u.uMaxS, 48);
    gl.blendFunc(gl.ONE, gl.ONE); gl.drawArrays(gl.POINTS, 0, nPart);
    if (hp.length && st.heat > 0.001) { stepHeat(dt); gl.bindVertexArray(heat.vao); gl.uniform1f(PART.u.uMaxS, 40); gl.drawArrays(gl.POINTS, 0, heat.n); }
    gl.depthMask(true); gl.disable(gl.BLEND);
    // labels + leader lines (hidden while the missions play)
    octx.setTransform(DPR, 0, 0, DPR, 0, 0); octx.clearRect(0, 0, W, H);
    const showL = showLabels && st.phase === 'idle';
    for (const L of labels) {
      if (!showL) { L.el.style.display = 'none'; continue; }
      const p = L.rocket ? add(L.pos, lift) : L.pos, c = [VP[0] * p[0] + VP[4] * p[1] + VP[8] * p[2] + VP[12], VP[1] * p[0] + VP[5] * p[1] + VP[9] * p[2] + VP[13],
        VP[3] * p[0] + VP[7] * p[1] + VP[11] * p[2] + VP[15]];
      if (c[2] <= 0) { L.el.style.display = 'none'; continue; }
      const x = (c[0] / c[2] * 0.5 + 0.5) * W, y = (1 - (c[1] / c[2] * 0.5 + 0.5)) * H;
      const lx2 = x + L.dx, ly2 = y + L.dy;
      L.el.style.display = ''; L.el.style.left = lx2 + 'px'; L.el.style.top = ly2 + 'px';
      L.el.style.transform = `translate(${L.dx < 0 ? '-100%' : '0'}, -50%)`;
      octx.strokeStyle = L.color; octx.globalAlpha = 0.85; octx.lineWidth = L.big ? 1.6 : 1.1;
      octx.beginPath(); octx.moveTo(x, y); octx.lineTo(lx2, ly2); octx.stroke();
      octx.globalAlpha = 1; octx.fillStyle = L.color; octx.beginPath(); octx.arc(x, y, L.big ? 3.5 : 2.5, 0, 6.2832); octx.fill();
    }
    requestAnimationFrame(frame);
  }
  stepParticles(0.0);
  requestAnimationFrame(frame);
  window.__mission = { start: () => startMission(), state: st };   // used by the automated screenshot test
})();
