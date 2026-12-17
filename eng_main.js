// ===== ENDEAVOUR ENGINE: scene, real trajectory, cameras, effects, HUD ===============================
(function () {
  const S = SCENE;                                        // written by shuttle3d.py
  const wrap = document.getElementById('wrap'), canvas = document.getElementById('gl'), labelBox = document.getElementById('labels');
  const over = document.getElementById('over'), octx = over.getContext('2d');
  gl = canvas.getContext('webgl2', { antialias: true, premultipliedAlpha: false, alpha: false });
  if (!gl) { document.getElementById('nogl').style.display = 'flex'; return; }
  const $ = (id) => document.getElementById(id);

  // ---------------------------------------------------------------- programs
  const LIT = prog(LIT_VS, LIT_FS), PLUME = prog(PLUME_VS, PLUME_FS), PART = prog(PART_VS, PART_FS);
  const SKY = prog(FULL_VS, SKY_FS), ATMO = prog(FULL_VS, ATMO_FS), EARTH = prog(EARTH_VS, EARTH_FS), DOT = prog(DOT_VS, DOT_FS);
  const GROUND = prog(LIT_VS, `#version 300 es
    precision highp float; in vec3 vW; in vec3 vN; in vec3 vC; in vec2 vUV; out vec4 o;
    uniform vec3 uCam, uSun, uSunC, uSky, uFogC, uOff; uniform float uFogD, uAlpha, uTime;
    ${NOISE}
    float seg(vec2 p, vec2 a, vec2 b){ vec2 pa=p-a, ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0); return length(pa-ba*h); }
    void main(){
      vec3 w=vW+uOff; vec2 p=w.xy;                     // absolute East-North-Up metres, origin = Pad 39A
      float coast=1650.0+0.32*p.y+90.0*sin(p.y*0.0011)+40.0*fbm(vec3(p.y*0.004,0.0,1.0));
      float sea=smoothstep(coast-8.0,coast+8.0,p.x);
      float beach=smoothstep(coast-80.0,coast-10.0,p.x)*(1.0-sea);
      // lagoons (Banana River to the west/south-west, Mosquito Lagoon to the north) and marsh ponds
      float big=fbm(vec3(p*0.00016,7.0))+0.55*smoothstep(-2500.0,-9000.0,p.x)+0.5*smoothstep(7000.0,14000.0,p.y)-0.25*smoothstep(-1500.0,600.0,p.x);
      float lag=smoothstep(0.74,0.77,big);
      float pond=smoothstep(0.6,0.63,fbm(vec3(p*0.0011,3.0)))*(1.0-smoothstep(-200.0,400.0,p.x-coast+1200.0));
      float ditch=smoothstep(6.0,2.0,abs(fract((p.x*0.7+p.y*0.7)/420.0)-0.5)*420.0)*smoothstep(0.55,0.6,fbm(vec3(p*0.0005,9.0)));
      float water=max(max(lag,pond*0.95),ditch*0.6)*(1.0-sea);
      // marsh / scrub colours like the aerial photos: green, olive, rust
      float n1=fbm(vec3(p*0.0009,1.0)), n2=fbm(vec3(p*0.004,2.0)), n3=fbm(vec3(p*0.00035,4.0));
      vec3 c=mix(vec3(0.23,0.29,0.15),vec3(0.36,0.35,0.20),n1);
      c=mix(c,vec3(0.44,0.30,0.19),smoothstep(0.48,0.72,n3)*0.85);
      c=mix(c,vec3(0.18,0.25,0.13),smoothstep(0.5,0.8,n2)*0.5);
      c=mix(c,vec3(0.84,0.79,0.64),beach);
      // man-made: crawlerway to the VAB, roads, the Shuttle Landing Facility runway, pad hardstand
      vec2 vab=vec2(-4600.0,-2400.0);
      float crawl=smoothstep(36.0,26.0,seg(p,vec2(0.0,-120.0),vab));
      float road=smoothstep(10.0,6.0,min(min(seg(p,vec2(-6500.0,-20000.0),vec2(-6500.0,20000.0)),seg(p,vec2(-6500.0,-2600.0),vec2(-300.0,-320.0))),
                 min(seg(p,vec2(-6500.0,3500.0),vec2(-200.0,300.0)),seg(p,vec2(-3000.0,-20000.0),vec2(1200.0,8000.0)))));
      vec2 rc=vec2(-8900.0,800.0), rd=vec2(0.5,-0.866);
      float rw=smoothstep(48.0,44.0,abs(dot(p-rc,vec2(-rd.y,rd.x))))*smoothstep(2290.0,2280.0,abs(dot(p-rc,rd)));
      float lot=smoothstep(420.0,380.0,max(abs(p.x-vab.x),abs(p.y-vab.y)))+smoothstep(330.0,300.0,length(p))*0.85;
      c=mix(c,vec3(0.62,0.61,0.57),clamp(crawl+road*0.75+lot*0.7,0.0,1.0));
      c=mix(c,vec3(0.80,0.80,0.77),rw);
      vec3 V=normalize(uCam-vW), H=normalize(uSun+V);
      vec3 ocean=mix(vec3(0.03,0.16,0.26),vec3(0.07,0.3,0.4),fbm(vec3(p*0.003,uTime*0.05)));
      ocean=mix(ocean,vec3(0.55,0.7,0.72),smoothstep(coast+60.0,coast+8.0,p.x)*0.6);           // surf line
      vec3 lagc=mix(vec3(0.10,0.17,0.21),vec3(0.16,0.24,0.27),fbm(vec3(p*0.002,5.0)));
      c=mix(c,lagc,water);
      c=mix(c,ocean,sea);
      vec2 g2=vec2(fbm(vec3(p*0.05,uTime))-0.5,fbm(vec3(p.yx*0.05,uTime))-0.5);
      float glint=pow(max(dot(normalize(vec3(0.0,0.0,1.0)+0.08*vec3(g2,0.0)),H),0.0),220.0);
      c=pow(c,vec3(2.2))*2.3;
      c=c*(uSky*0.55+uSunC*max(uSun.z,0.0))+uSunC*glint*(sea+water)*1.2;
      float f=1.0-exp(-length(uCam-vW)*uFogD); c=mix(c,uFogC,f);
      c=tone(c);
      o=vec4(c,uAlpha); }`);
  const WIN = prog(LIT_VS, `#version 300 es
    precision highp float; in vec2 vUV; in vec3 vW; out vec4 o; uniform float uAlt, uTime, uOrbit;
    ${NOISE}
    void main(){ vec2 q=vUV-0.5; if(length(q)>0.5) discard;
      vec3 sky=mix(vec3(0.45,0.66,0.95),vec3(0.01,0.02,0.06),smoothstep(5.0,60.0,uAlt));
      vec3 c=sky;
      if(uOrbit>0.5){ float e=q.y+0.18+0.15*q.x*q.x; vec3 earth=mix(vec3(0.05,0.2,0.45),vec3(0.95),smoothstep(0.5,0.75,fbm(vec3(q*6.0+vec2(uTime*0.02,0.0),1.0))));
        c=mix(vec3(0.0,0.0,0.01),earth,smoothstep(0.0,-0.01,e)); c+=vec3(0.3,0.55,1.0)*exp(-abs(e)*60.0)*0.8;
        vec2 st=floor(q*90.0); float r=fract(sin(dot(st,vec2(12.9,78.2)))*43758.5); c+=step(0.985,r)*step(0.02,e)*0.8; }
      o=vec4(pow(c,vec3(1.0/1.1)),1.0); }`);
  const FULLQ = upload((() => { const m = new MB(); m.v([-1, -1, 0], [0, 0, 1], [0, 0, 0]); m.v([3, -1, 0], [0, 0, 1], [0, 0, 0]); m.v([-1, 3, 0], [0, 0, 1], [0, 0, 0]); m.t(0, 1, 2); return m; })());

  // ---------------------------------------------------------------- textures
  const T = {};
  const blankTex = texFromCanvas((() => { const c = document.createElement('canvas'); c.width = c.height = 2; return c; })());
  let logoImg = null;
  function addDecal(name, cv) { T[name] = texFromCanvas(cv); }
  addDecal('name', decalCanvas('name')); addDecal('us', decalCanvas('us')); addDecal('tag', decalCanvas('tag'));
  if (S.logo) { logoImg = new Image(); logoImg.onload = () => addDecal('usc', decalCanvas('usc', logoImg)); logoImg.src = S.logo; }
  let hasDay = 0, hasNight = 0;
  loadTex(S.earthDay || [], (t) => { if (t) { T.day = t; hasDay = 1; } else if ($('texnote')) $('texnote').style.display = 'block'; });
  loadTex(S.earthNight || [], (t) => { if (t) { T.night = t; hasNight = 1; } });

  // ---------------------------------------------------------------- meshes
  const mk = (fn) => { const m = new MB(); fn(m); return upload(m); };
  let nozzles = [];
  const MESH = {
    et: mk(buildET), srbL: mk((m) => buildSRB(m, 6.2)), srbR: mk((m) => buildSRB(m, -6.2)),
    orb: mk((m) => { nozzles = buildOrbiter(m); }),
  };
  const dn = new MB(), du = new MB(); buildDecals(dn, du); MESH.name = upload(dn); MESH.us = upload(du);
  const pad = new MB(), wtr = new MB(); buildPad(pad, wtr); MESH.pad = upload(pad); MESH.wtr = upload(wtr);
  MESH.vab = mk((m) => {                                   // Vehicle Assembly Building, 4.6 km west-south-west of the pad
    const o = [-4600, -2400, -16];
    m.box([o[0] - 109, o[1] - 79, o[2]], [o[0] + 109, o[1] + 79, o[2] + 160], (n) => n[2] > 0.5 ? [0.55, 0.56, 0.56] : [0.86, 0.86, 0.84]);
    m.box([o[0] - 109, o[1] - 160, o[2]], [o[0] + 60, o[1] - 79, o[2] + 64], [0.82, 0.82, 0.8]);
    for (const x of [-70, -25, 25, 70]) m.box([o[0] + x - 9, o[1] + 79, o[2]], [o[0] + x + 9, o[1] + 80, o[2] + 140], [0.55, 0.57, 0.6]);
    m.box([o[0] - 60, o[1] - 80.5, o[2] + 70], [o[0] - 10, o[1] - 79.5, o[2] + 105], [0.15, 0.2, 0.45]);   // flag field
    for (let k = 0; k < 7; k++) m.box([o[0] - 10 + 0, o[1] - 80.6, o[2] + 70 + k * 5], [o[0] + 50, o[1] - 79.4, o[2] + 72.5 + k * 5], [0.7, 0.12, 0.14]);
  });
  MESH.ground = mk((m) => { const P = []; for (let i = 0; i <= 40; i++) { const r = Math.pow(i / 40, 2.2) * 90000, row = []; for (let j = 0; j < 72; j++) { const a = j / 72 * 6.2832; row.push([r * Math.cos(a), r * Math.sin(a), -16.6]); } P.push(row); } m.grid(P, () => [1, 1, 1], true); });
  MESH.earth = mk((m) => {
    const nu = 256, nv = 128, P = [];
    for (let i = 0; i <= nv; i++) { const lat = 90 - 180 * i / nv, row = []; for (let j = 0; j <= nu; j++) { const lon = -180 + 360 * j / nu, la = lat * Math.PI / 180, lo = lon * Math.PI / 180; row.push([Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)]); } P.push(row); }
    m.grid(P, () => [1, 1, 1], false, (i, j) => [j / nu, i / nv]);
  });
  MESH.plume = mk((m) => { const prof = []; for (let k = 0; k <= 24; k++) prof.push([k / 24, 1]); const P = prof.map(([s]) => { const row = []; for (let j = 0; j < 28; j++) { const a = j / 28 * 6.2832; row.push([Math.cos(a), Math.sin(a), -s]); } return row; }); m.grid(P, () => [1, 1, 1], true, (i, j) => [j / 28, i / 24]); });

  // ---------------------------------------------------------------- the real flight (tables from Python)
  const TR = S.traj;                                       // [t s, z km, v mph]
  const DR = [[-60, 0], [0, 0], [30, 0.35], [62, 7.5], [90, 22], [123, 48], [180, 120], [234, 220], [302, 400], [364, 620], [430, 950], [509, 1450], [600, 2150]];
  const GAM = [[-60, 90], [11, 90], [18, 88], [40, 74], [62, 62], [90, 50], [123, 40], [180, 24], [234, 14], [302, 5], [364, 1], [430, 0], [509, 0], [600, 0]];
  const AZ = S.azimuth * Math.PI / 180, HD = [Math.sin(AZ), Math.cos(AZ), 0], UP = [0, 0, 1], RE = 6371.0;
  function atm(zk) { const A = S.atm; const i = clamp(zk / A.dz, 0, A.P.length - 1.001), k = Math.floor(i), f = i - k; return { P: Math.exp(Math.log(A.P[k] + 1e-12) * (1 - f) + Math.log(A.P[k + 1] + 1e-12) * f), T: A.T[k] * (1 - f) + A.T[k + 1] * f }; }
  function throttle(t) {
    if (t < -6.6) return 0; if (t < -3.0) return smooth(-6.6, -3.0, t) * 1.0; if (t < 0) return 1.0;
    if (t < 34) return 1.045; if (t < 49) return 0.72; if (t < 460) return 1.045; if (t < 509) return mix(1.045, 0.67, smooth(460, 500, t));
    return t < 510 ? 0.67 * (510 - t) : 0;
  }
  function srbThrust(t) { if (t < 0 || t > 124) return 0; return (t < 50 ? 1.0 - 0.25 * smooth(20, 50, t) + 0.25 * smooth(50, 70, t) : 1.0) * (1 - smooth(105, 123.5, t)); }
  function state(t) {
    const z = t <= 0 ? 0 : interp(TR, t, 1), s = t <= 0 ? 0 : interp(DR, t), g = interp(GAM, t) * Math.PI / 180, ph = s / RE;
    const ul = V3.add(V3.mul(HD, Math.sin(ph)), V3.mul(UP, Math.cos(ph))), hl = V3.sub(V3.mul(HD, Math.cos(ph)), V3.mul(UP, Math.sin(ph)));
    const pos = V3.mul(V3.sub(V3.mul(ul, RE + z), V3.mul(UP, RE)), 1000);
    let a = V3.norm(V3.add(V3.mul(hl, Math.cos(g)), V3.mul(ul, Math.sin(g)))), X;
    if (t < 18) {
      X = rotAxis([0, 1, 0], UP, -AZ * smooth(11, 18, t));                 // roll program
      if (t > -6.6 && t < 0.5) { const tw = 0.011 * Math.sin(Math.PI * clamp((t + 6.6) / 6.6, 0, 1)); a = V3.norm(rotAxis(a, V3.cross(a, X), -tw)); } // "twang"
      X = V3.norm(V3.sub(X, V3.mul(a, V3.dot(X, a))));
    } else {
      X = V3.sub(V3.mul(hl, Math.sin(g)), V3.mul(ul, Math.cos(g)));       // heads-down: orbiter under the tank
      X = rotAxis(X, a, Math.PI * smooth(345, 375, t));                     // roll to heads-up for the TDRS link
    }
    const Y = V3.cross(a, X), v = t <= 0 ? 0 : interp(TR, t, 2) * 0.44704, A = atm(z);
    return { t, z, s, pos, a, X, Y, ul, v, P: A.P, Tk: A.T, thr: throttle(t), srb: srbThrust(t) };
  }

  // ---------------------------------------------------------------- particles (deterministic: a function of time only)
  const MAXP = 9000, pbuf = new Float32Array(MAXP * 9), pvao = gl.createVertexArray(), pvbo = gl.createBuffer();
  gl.bindVertexArray(pvao); gl.bindBuffer(gl.ARRAY_BUFFER, pvbo); gl.bufferData(gl.ARRAY_BUFFER, pbuf.byteLength, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 36, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 36, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 36, 24); gl.bindVertexArray(null);
  const trailT = []; for (let t = 0; t < 123; t += (t < 25 ? 0.05 : 0.11)) trailT.push(t);
  let trailCache = null;
  function wind(z) { return [4 + 26 * smooth(0, 12, z) - 18 * smooth(14, 25, z), 2, 0]; }
  function collectSmoke(st, out, sunUp, rel, kindAdd) {
    // SRB exhaust: hot gas + aluminium-oxide particles -> the thick white trail (world-fixed)
    if (!trailCache) trailCache = trailT.map((te) => state(te));
    for (let k = 0; k < trailCache.length; k++) {
      const e = trailCache[k], age = st.t - e.t; if (age < 0) break;
      for (const sg of [1, -1]) {
        const base = V3.add(e.pos, V3.add(V3.mul(e.Y, 6.2 * sg), V3.mul(e.a, -6 - 30 * Math.min(1, e.t / 20 + 0.3))));
        const w = wind(e.z), sp = 1 + e.z / 9;
        const p = V3.add(base, V3.add(V3.mul(w, age), [rnd(k * 3 + sg) * 8 * sp - 4, rnd(k * 5 + sg) * 8 * sp - 4, Math.min(age, 30) * 0.15]));
        let size = (9 + 7 * Math.pow(age, 0.55)) * sp * (1 + 0.5 * rnd(k + sg));
        let alpha = 0.55 * Math.exp(-age / (150 / sp)) * (e.t < 118 ? 1 : 0.4);
        if (e.z > 40) alpha *= 0.4;
        const lit = 0.62 + 0.45 * sunUp, warm = Math.exp(-age * 0.9) * (e.z < 3 ? 1.3 : 0.8);
        const c = V3.add(V3.mul([0.95, 0.94, 0.92], lit), [warm * 0.75, warm * 0.38, warm * 0.05]);
        if (age < 1.5) alpha *= 1.2;
        out.push([V3.sub(p, rel), alpha, size, k * 0.37 + sg, c]);
      }
    }
  }
  function collectSteam(st, out, rel) {
    // sound-suppression water flashing to wet steam (and SSME start-up steam) around the pad
    for (let k = 0; k < 900; k++) {
      const te = -6.8 + k * 0.022, age = st.t - te; if (age < 0) break;
      const side = k % 3 === 0 ? 0 : (k % 3 === 1 ? 1 : -1);
      const dir = side === 0 ? [1, 0.25 * (rnd(k) - 0.5), 0] : [0.15 * (rnd(k) - 0.5), side, 0];
      const sp = 35 + 25 * rnd(k * 7), dist = sp * 6 * (1 - Math.exp(-age / 6));
      const p = [dir[0] * (dist + 15) + (side === 0 ? 8 : 0), dir[1] * (dist + 12), -14 + 2.5 * age + 6 * rnd(k * 11)];
      const size = 14 + 9 * Math.pow(age, 0.6) * (0.6 + rnd(k * 13));
      const alpha = 0.6 * smooth(0, 0.4, age) * Math.exp(-Math.max(0, age - 8) / 30);
      out.push([V3.sub(p, rel), alpha, size, k * 0.71, [0.97, 0.97, 0.97]]);
    }
  }
  function collectPuffs(st, out, rel, M, list, t0, color, n, spread, life, grow) {
    // short bursts: separation motors, RCS jets (stack-frame emitters, world-fixed puffs)
    for (const em of list) for (let k = 0; k < n; k++) {
      const te = t0 + k * 0.02, age = st.t - te; if (age < 0 || age > life) continue;
      const e = stAt(te), Me = stackM(e, em.part);
      const p0 = xformP(Me, em.p), d = V3.norm(xformV(Me, em.d));
      const p = V3.add(V3.add(p0, V3.mul(d, spread * age * (1 + rnd(k)))), V3.mul(e.a, -0)), pr = V3.sub(V3.add(p, V3.sub(e.pos, st.pos)), [0, 0, 0]);
      out.push([V3.sub(V3.add(pr, st.pos), rel), 0.7 * Math.exp(-age / (life * 0.4)), 1.5 + grow * age, k * 0.13 + em.p[2], color]);
    }
  }
  const stCache = new Map();
  function stAt(t) { const k = Math.round(t * 50); if (!stCache.has(k)) { if (stCache.size > 4000) stCache.clear(); stCache.set(k, state(k / 50)); } return stCache.get(k); }

  // ---------------------------------------------------------------- stack placement (relative to the orbiter / ET)
  function stackM(st, part) {
    // returns model matrix in near-pass coordinates (origin = stack origin at time st.t)
    let o = [0, 0, 0], X = st.X, Y = st.Y, Z = st.a;
    if ((part === 'srbL' || part === 'srbR') && st.t > 123.4) {
      const d = st.t - 123.4, sg = part === 'srbL' ? 1 : -1;
      const off = V3.add(V3.mul(Y, sg * (2.5 * d + 0.25 * d * d)), V3.add(V3.mul(Z, -0.5 * 8.5 * d * d - 2 * d), V3.mul(X, -0.6 * d)));
      const ang = sg * (0.04 * d + 0.012 * d * d);
      const Z2 = rotAxis(Z, X, ang), Y2 = rotAxis(Y, X, ang);
      const pivot = V3.mul(Z, 22), pv2 = V3.add(V3.mul(Y, sg * 6.2), pivot);
      o = V3.add(off, V3.sub(pv2, V3.add(V3.mul(Y2, sg * 6.2), V3.mul(Z2, 22))));
      Y = Y2; Z = Z2;
    }
    if (part === 'et' && st.t > 527) {
      const d = st.t - 527, ang = 0.012 * d;
      o = V3.add(V3.mul(X, -1.25 * d - 0.01 * d * d), V3.mul(Z, -0.1 * d));
      const Z2 = rotAxis(Z, Y, ang), X2 = rotAxis(X, Y, ang); Z = Z2; X = X2;
    }
    return frameM(X, Y, Z, o);
  }

  // ---------------------------------------------------------------- cameras
  const cam = { mode: 'auto', yaw: 0.6, pitch: 0.25, dist: 140, target: [0, 0, 20], fov: 50 };
  function autoCam(st, wall) {
    let id = camId; const a = st.a, X = st.X, Y = st.Y, u = st.ul;
    if (id === 'full') id = st.t < 100 ? 'climb' : st.t < 150 ? 'srb' : st.t < 480 ? 'plume' : 'et';
    const ground = (eyeAbs, fov) => ({ eye: V3.sub(eyeAbs, st.pos), tgt: V3.mul(a, 24), up: UP, fov });
    if (id === 'pad') { const r = 125, an = 0.55 + wall * 0.045; return { eye: [r * Math.cos(an), r * Math.sin(an), 18 + 10 * Math.sin(wall * 0.05)], tgt: [0, 0, 22], up: UP, fov: 48 }; }
    if (id === 'engines') { const k = smooth(-17, 2, st.t); return { eye: V3.lerp([95, -70, -6], [70, -55, -10], k), tgt: V3.lerp([4, 0, 10], [4, 0, 4], k), up: UP, fov: 46 }; }
    if (id === 'climb') {
      if (st.t < 8) return ground([620, -540, -8], mix(26, 22, smooth(0, 8, st.t)));
      const g = ground([620, -540, -8], 22);
      const ch = { eye: V3.add(V3.add(V3.mul(Y, 85), V3.mul(a, -40)), V3.mul(X, 30)), tgt: V3.mul(a, 18), up: u, fov: 52 };
      const air = { eye: V3.add(V3.add(V3.mul(a, 74), V3.mul(Y, 34)), V3.mul(X, -24)), tgt: V3.mul(a, 6), up: V3.norm(V3.add(V3.mul(X, 1), V3.mul(Y, -0.3))), fov: 60 };
      const k = smooth(8, 16, st.t), k2 = smooth(18, 26, st.t) * (1 - smooth(70, 84, st.t));
      const b = { eye: V3.lerp(g.eye, ch.eye, k), tgt: V3.lerp(g.tgt, ch.tgt, k), up: V3.norm(V3.lerp(UP, u, k)), fov: mix(g.fov, ch.fov, k) };
      return { eye: V3.lerp(b.eye, air.eye, k2), tgt: V3.lerp(b.tgt, air.tgt, k2), up: V3.norm(V3.lerp(b.up, air.up, k2)), fov: mix(b.fov, air.fov, k2) };
    }
    if (id === 'srb') return { eye: V3.add(V3.mul(X, -95), V3.add(V3.mul(a, -38), V3.mul(Y, 12))), tgt: V3.mul(a, 16), up: a, fov: 55 };
    if (id === 'plume') {
      const c1 = { eye: V3.add(V3.mul(a, -62), V3.add(V3.mul(X, -22), V3.mul(Y, 18))), tgt: V3.mul(a, 22), up: V3.mul(X, -1), fov: 58 };
      const dv = DOTS[1].d, side = V3.norm(V3.cross(dv, st.ul));   // look past the stack toward Venus and the Sun
      const c2 = { eye: V3.add(V3.add(V3.mul(dv, -85), V3.mul(st.ul, 6)), V3.mul(side, 14)), tgt: V3.mul(dv, 60), up: st.ul, fov: 62 };
      const k = smooth(225, 250, st.t) * (1 - smooth(292, 306, st.t));
      return { eye: V3.lerp(c1.eye, c2.eye, k), tgt: V3.lerp(c1.tgt, c2.tgt, k), up: V3.norm(V3.lerp(c1.up, c2.up, k)), fov: mix(c1.fov, c2.fov, k) };
    }
    if (id === 'et') return { eye: V3.add(V3.mul(Y, 62), V3.add(V3.mul(X, 26), V3.mul(a, 6))), tgt: V3.add(V3.mul(a, 20), V3.mul(X, -6)), up: u, fov: 55 };
    return { eye: [120, 60, 30], tgt: [0, 0, 20], up: UP, fov: 50 };
  }
  // mouse: drag rotates (switches to free camera), wheel zooms, double-click returns to the cinematic camera
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointerup', () => { drag = null; });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) return;
    if (cam.mode === 'auto') { cam.mode = 'free'; syncFree(); }
    cam.yaw -= (e.clientX - drag[0]) * 0.006; cam.pitch = clamp(cam.pitch + (e.clientY - drag[1]) * 0.005, -1.45, 1.45); drag = [e.clientX, e.clientY];
    $('camb').classList.remove('on');
  });
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (cam.mode === 'auto') { cam.mode = 'free'; syncFree(); } cam.dist = clamp(cam.dist * Math.exp(e.deltaY * 0.001), MODE === 'ascent' ? 25 : 0.6, MODE === 'ascent' ? 900 : 12); }, { passive: false });
  canvas.addEventListener('dblclick', () => { cam.mode = 'auto'; $('camb').classList.add('on'); });
  let lastAuto = null;
  function syncFree() {
    if (!lastAuto) return; const d = V3.sub(lastAuto.eye, lastAuto.tgt);
    cam.dist = V3.len(d); cam.target = lastAuto.tgt; cam.yaw = Math.atan2(d[1], d[0]); cam.pitch = Math.asin(clamp(d[2] / cam.dist, -1, 1)); cam.fov = lastAuto.fov;
  }
  function freeCam(base) {
    const c = Math.cos(cam.pitch);
    return { eye: V3.add(cam.target, V3.mul([c * Math.cos(cam.yaw), c * Math.sin(cam.yaw), Math.sin(cam.pitch)], cam.dist)), tgt: cam.target, up: UP, fov: cam.fov };
  }

  // ---------------------------------------------------------------- labels (HTML) projected from 3-D
  const labels = [];
  let labelMode = 'ascent';
  function label(id, text, cls) { const d = document.createElement('div'); d.className = 'lab ' + (cls || ''); d.innerHTML = text; d.style.display = 'none'; labelBox.appendChild(d); const L = { id, d, p: null, mode: labelMode }; labels.push(L); return L; }
  let showLabels = S.labels !== false;
  function placeLabels(VP, W, H) {
    octx.clearRect(0, 0, over.width, over.height);
    for (const L of labels) {
      if (!L.p || !showLabels || L.hide || L.mode !== MODE) { L.d.style.display = 'none'; continue; }
      const p = L.p, c = [VP[0] * p[0] + VP[4] * p[1] + VP[8] * p[2] + VP[12], VP[1] * p[0] + VP[5] * p[1] + VP[9] * p[2] + VP[13], VP[3] * p[0] + VP[7] * p[1] + VP[11] * p[2] + VP[15]];
      if (c[2] <= 0.1) { L.d.style.display = 'none'; continue; }
      const x = (c[0] / c[2] * 0.5 + 0.5) * W, y = (1 - (c[1] / c[2] * 0.5 + 0.5)) * H;
      if (x < -50 || x > W + 50 || y < -20 || y > H + 20) { L.d.style.display = 'none'; continue; }
      const ox = L.off ? L.off[0] : 26, oy = L.off ? L.off[1] : -26;
      L.d.style.display = 'block'; L.d.style.left = (x + ox) + 'px'; L.d.style.top = (y + oy) + 'px';
      L.d.style.transform = ox < 0 ? 'translate(-100%,-50%)' : 'translate(0,-50%)';
      const dpr = over.width / W; octx.strokeStyle = 'rgba(255,255,255,0.75)'; octx.lineWidth = 1.2 * dpr;
      octx.beginPath(); octx.moveTo(x * dpr, y * dpr); octx.lineTo((x + ox * 0.92) * dpr, (y + oy) * dpr); octx.stroke();
      octx.fillStyle = '#fff'; octx.beginPath(); octx.arc(x * dpr, y * dpr, 2.6 * dpr, 0, 7); octx.fill();
    }
  }

  // ---------------------------------------------------------------- sky objects (Earth-fixed unit vectors -> ENU)
  const la = S.site[0] * Math.PI / 180, lo = S.site[1] * Math.PI / 180;
  const E_ = [-Math.sin(lo), Math.cos(lo), 0], N_ = [-Math.sin(la) * Math.cos(lo), -Math.sin(la) * Math.sin(lo), Math.cos(la)], U_ = [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)];
  const ecef2enu = (v) => [V3.dot(v, E_), V3.dot(v, N_), V3.dot(v, U_)];
  const ROT = [E_[0], N_[0], U_[0], E_[1], N_[1], U_[1], E_[2], N_[2], U_[2]];     // mat3 column-major: ECEF -> ENU
  const SUN = V3.norm(ecef2enu(S.sky.Sun.v));
  const DOTS = []; const dotMB = new MB();
  const DCOL = { Mercury: [0.85, 0.8, 0.72], Venus: [1.0, 0.98, 0.9], Mars: [1.0, 0.55, 0.35], Jupiter: [1.0, 0.92, 0.78], Saturn: [0.98, 0.86, 0.6], Moon: [0.95, 0.94, 0.9] };
  const DSZ = { Mercury: 13, Venus: 24, Mars: 15, Jupiter: 20, Saturn: 15, Moon: 44 };
  for (const n of ['Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Moon']) {
    const d = V3.norm(ecef2enu(S.sky[n].v)); DOTS.push({ n, d, el: S.sky[n].elong });
    dotMB.v(V3.mul(d, 1), [DSZ[n], n === 'Moon' ? 1 : 0, 0], DCOL[n]);
  }
  for (let i = 0; i < DOTS.length; i++) dotMB.i.push(i);
  const dotVAO = (() => { const m = upload(dotMB); return m; })();
  const dotPos = new Float32Array(DOTS.length * 3); const dotBuf = gl.createBuffer();

  // ---------------------------------------------------------------- timeline control (driven by the game, or by the page buttons)
  const EVENTS = S.events;
  let MODE = S.mode || 'ascent', simT = S.t0 !== undefined ? S.t0 : -540, playing = S.autoplay !== false, speed = 1, wallT = 0, lastEvt = '';
  let target = S.t1 !== undefined ? S.t1 : null, rate = S.rate || 1, arrive = null, camId = S.cam || 'pad', holdLabel = null, hudOn = true;
  const btn = (id, f) => { const b = $(id); if (b) b.onclick = f; };
  btn('play', () => { playing = !playing; if (target !== null && simT >= target - 0.01) { simT = S.t0; playing = true; } $('play').textContent = playing ? '❚❚' : '▶'; });
  btn('replay', () => { simT = S.t0; playing = true; if ($('play')) $('play').textContent = '❚❚'; });
  btn('camb', () => { cam.mode = 'auto'; $('camb').classList.add('on'); });
  btn('labb', () => { showLabels = !showLabels; $('labb').classList.toggle('on', showLabels); });
  document.querySelectorAll('.spd').forEach((b) => b.onclick = () => { speed = +b.dataset.s; document.querySelectorAll('.spd').forEach((q) => q.classList.toggle('on', q === b)); });
  const scrub = $('scrub');
  if (scrub) { scrub.min = S.t0; scrub.max = S.t1; scrub.step = 0.1; scrub.oninput = () => { simT = +scrub.value; playing = false; if ($('play')) $('play').textContent = '▶'; }; }
  function fmtT(t) { const s = t < 0 ? 'T−' : 'T+', a = Math.abs(t); return s + String(Math.floor(a / 60)).padStart(2, '0') + ':' + (a % 60).toFixed(1).padStart(4, '0'); }
  function hud(st) {
    const hb = document.querySelector('.hud'); if (hb) hb.style.display = MODE === 'ascent' && hudOn ? 'grid' : 'none';
    if (MODE !== 'ascent' || !$('met')) return;
    $('met').textContent = holdLabel || fmtT(st.t);
    $('alt').textContent = st.z < 1 ? (st.z * 1000).toFixed(0) + ' m' : st.z.toFixed(1) + ' km';
    $('altft').textContent = Math.round(st.z * 3280.84).toLocaleString() + ' ft';
    $('vel').textContent = Math.round(st.v * 3.6).toLocaleString() + ' km/h';
    $('pout').textContent = st.P >= 1 ? st.P.toFixed(1) + ' kPa' : st.P >= 0.001 ? (st.P * 1000).toFixed(1) + ' Pa' : st.P.toExponential(1) + ' kPa';
    $('tout').textContent = (st.Tk - 273.15).toFixed(0) + ' °C';
    $('dp').textContent = (101.3 - st.P).toFixed(1) + ' kPa';
    $('thr').textContent = st.t < -6.6 ? 'off' : Math.round(st.thr * 100) + ' %';
    $('srbs').textContent = st.t < 0 ? 'on pad' : st.t < 123.4 ? (st.srb > 0.05 ? 'burning' : 'tail-off') : 'jettisoned';
    $('ets').textContent = st.t < 527 ? (st.t < 509 ? 'feeding engines' : 'MECO: empty') : 'jettisoned';
    const pf = clamp(Math.log10(Math.max(st.P, 1e-9) / 1e-9) / Math.log10(101.325 / 1e-9), 0, 1);
    $('pbar').style.width = (pf * 100).toFixed(1) + '%';
    let cur = null; for (const e of EVENTS) if (st.t >= e[0] && st.t < e[0] + 6) cur = e;
    if (cur && cur[1] !== lastEvt) { lastEvt = cur[1]; const b = $('evt'); b.innerHTML = '<b>' + fmtT(cur[0]) + '</b> ' + cur[1]; b.classList.remove('show'); void b.offsetWidth; b.classList.add('show'); }
    let nxt = null; for (const e of EVENTS) if (e[0] > st.t) { nxt = e; break; }
    $('next').innerHTML = nxt ? 'Next: <b>' + nxt[1] + '</b> in ' + (nxt[0] - st.t).toFixed(0) + ' s' : '';
    if (scrub) scrub.value = st.t;
  }

  // ---------------------------------------------------------------- labels for the ascent
  const LB = {};
  {
    LB.orb = label('orb', '<b>Orbiter Endeavour</b> (OV-105)<br><span>crew cabin: 14.7 psia, Kaylin &amp; Junie aboard</span>');
    LB.et = label('et', '<b>External tank</b><br><span>LH₂ −253 °C + LOX −183 °C (compressed liquids)</span>', 'warm');
    LB.srb = label('srb', '<b>Solid rocket booster</b><br><span>123 s burn, dropped at ~45 km</span>');
    LB.ssme = label('ssme', '<b>3 × RS-25 main engines</b><br><span>turbopumps with diffusers inside</span>', 'cy');
    LB.plume = label('plume', '<b>Exhaust: superheated H₂O vapor</b><br><span>~3,300 °C in the chamber, nearly invisible</span>', 'cy');
    LB.srbp = label('srbp', '<b>SRB exhaust</b><br><span>hot gas + Al₂O₃ particles → white smoke</span>', 'warm');
    LB.steam = label('steam', '<b>Wet steam cloud</b><br><span>sound-suppression water boiled by the exhaust</span>');
    LB.tower = label('tower', '<b>Fixed service structure</b>');
    LB.wt = label('wt', '<b>Water tower</b><br><span>~300,000 gal for sound suppression</span>');
    LB.sea = label('sea', '<b>Atlantic Ocean</b>');
    LB.sun = label('sun', '<b>Sun</b>', 'gold');
    DOTS.forEach((d) => { LB[d.n] = label(d.n, '<b>' + d.n + '</b><br><span>' + (d.n === 'Moon' ? 'one day before full Moon (17 May 2011)' : d.el.toFixed(0) + '° from the Sun') + '</span>', 'gold'); });
    LB.limb = label('limb', '<b>Earth\'s limb</b><br><span>the thin blue line is the atmosphere</span>', 'cy');
  }

  // ---------------------------------------------------------------- cabin + pump scenes (always built; rebuilt live when a design changes)
  const CAB = { orbit: true, alt: 350, x0: 2.2, y0: -0.6, z0: 1.85 }, PUMP = {};
  {
    const room = new MB();
    room.box([-2.2, -1.9, -0.05], [2.2, 1.9, 0.0], [0.62, 0.62, 0.6]);                                     // floor
    room.box([-2.2, -1.9, 2.3], [2.2, 1.9, 2.36], [0.86, 0.85, 0.82]);                                    // ceiling
    room.box([-2.2, -1.95, 0], [2.2, -1.9, 2.3], [0.8, 0.79, 0.74]);                                      // locker wall
    for (let i = 0; i < 9; i++) for (let j = 0; j < 4; j++) {                                              // middeck lockers
      const x0 = -2.0 + i * 0.45, z0 = 0.25 + j * 0.5;
      room.box([x0, -1.9, z0], [x0 + 0.42, -1.86, z0 + 0.46], [0.9, 0.89, 0.85]);
      room.box([x0 + 0.17, -1.86, z0 + 0.19], [x0 + 0.25, -1.84, z0 + 0.27], [0.25, 0.25, 0.27]);
    }
    room.box([-2.25, -1.9, 0], [-2.2, 1.9, 2.3], [0.74, 0.73, 0.69]);                                     // side wall with hatch
    room.lathe([-2.19, 0.3, 1.25], [1, 0, 0], [[0, 0.62], [0.06, 0.62], [0.06, 0.5]], [0.55, 0.56, 0.58], 40);
    room.box([2.2, -1.9, 0], [2.25, 1.9, 2.3], [0.74, 0.73, 0.69]);                                       // vent wall
    for (const x of [-1.2, 0, 1.2]) room.box([x - 0.45, -0.2, 2.27], [x + 0.45, 0.2, 2.3], [0.9, 0.9, 0.9]); // light panels
    const lights = new MB(); for (const x of [-1.2, 0, 1.2]) lights.box([x - 0.4, -0.16, 2.265], [x + 0.4, 0.16, 2.27], [1, 1, 1]);
    const win = new MB(); win.quad([-2.17, 0.3 + 0.5, 1.25 - 0.5], [0, -1.0, 0], [0, 0, 1.0], [1, 1, 1]);
    const kb = new MB(), kh = new MB(); buildKaylin(kb, kh, 'float', 'sweat');
    const ka = new MB(), kah = new MB(); buildKaylin(ka, kah, 'seat', 'aces');
    const logo = new MB(); buildChestLogo(logo); const patch = new MB(); buildShoulderPatch(patch);
    const jb = new MB(), jf = new MB(); buildJunie(jb, jf, true);
    const js = new MB(), jsf = new MB(); buildJunie(js, jsf, false);
    const tag = new MB(); tag.quad([0.02, 0.172, 0.305], [-0.04, 0, 0], [0, 0, 0.04], [1, 1, 1]);
    const seat = new MB(), sc = [0.25, 0.27, 0.3];
    seat.box([-0.32, -0.3, 0.36], [0.32, 0.38, 0.44], sc); seat.box([-0.32, -0.3, 0.44], [0.32, -0.2, 1.45], sc);
    seat.box([-0.06, -0.3, 0.0], [0.06, 0.2, 0.36], [0.5, 0.52, 0.55]);
    seat.box([0.56, -0.3, 0.36], [1.06, 0.3, 0.42], sc); seat.box([0.56, -0.3, 0.42], [1.06, -0.2, 0.95], sc);
    seat.box([0.75, -0.3, 0.0], [0.87, 0.2, 0.36], [0.5, 0.52, 0.55]);
    seat.box([-0.2, 0.09, 0.6], [-0.16, 0.13, 1.05], [0.1, 0.1, 0.11]); seat.box([0.16, 0.09, 0.6], [0.2, 0.13, 1.05], [0.1, 0.1, 0.11]);
    Object.assign(CAB, { room: upload(room), lights: upload(lights), win: upload(win), kb: upload(kb), kh: upload(kh), ka: upload(ka), kah: upload(kah),
      logo: upload(logo), patch: upload(patch), jb: upload(jb), jf: upload(jf), js: upload(js), jsf: upload(jsf), tag: upload(tag), seat: upload(seat) });
  }
  function setVent(d) {
    const vent = new MB(), D1 = d.D1, D2 = d.D2, L = Math.min(d.L, 1.2), x0 = CAB.x0, y0 = CAB.y0, z0 = CAB.z0;
    vent.lathe([x0, y0, z0], [-1, 0, 0], [[0, D1 / 2 + 0.01], [0.25, D1 / 2 + 0.01]], [0.75, 0.76, 0.78], 32);
    const prof = []; for (let k = 0; k <= 16; k++) { const s = k / 16; prof.push([0.25 + s * L, (D1 / 2 + (D2 - D1) / 2 * (d.shape === 'curved' ? Math.pow(s, 0.6) : s)) + 0.006]); }
    vent.lathe([x0, y0, z0], [-1, 0, 0], prof, d.sep ? [0.95, 0.3, 0.45] : [0.0, 0.75, 0.9], 36);
    vent.lathe([x0 - 0.25 - L, y0, z0], [-1, 0, 0], [[0, D2 / 2 + 0.006], [0.02, D2 / 2 + 0.006]], [0.3, 0.3, 0.32], 36);
    if (CAB.vent) { gl.deleteVertexArray(CAB.vent.vao); }
    CAB.vent = upload(vent); CAB.d = Object.assign({}, d, { L });
    if (LBC.vent) LBC.vent.d.innerHTML = '<b>Your cabin-air diffuser</b><br><span>V₁ ' + d.V1.toFixed(1) + ' → V₂ ' + d.V2.toFixed(1) + ' m/s · ΔP ' + d.dP.toFixed(0) + ' Pa</span>';
  }
  function setPump(d) {
    const a = new MB(), r = new MB(), c = new MB(); const g = buildPump(a, r, c, d);
    for (const k of ['stat', 'rot', 'cas']) if (PUMP[k]) gl.deleteVertexArray(PUMP[k].vao);
    Object.assign(PUMP, { stat: upload(a), rot: upload(r), cas: upload(c), r1: g.r1, r2: g.r2, d });
  }
  const LBC = {}, LBP = {};
  labelMode = 'cabin';
  LBC.kay = label('kay', '<b>' + S.crew.name + '</b><br><span>Mission Specialist · Diffuser Engineer</span>', 'gold');
  LBC.jun = label('jun', '<b>' + S.crew.dog + '</b><br><span>Mini goldendoodle · Morale Officer</span>', 'gold');
  LBC.vent = label('vent', '<b>Your cabin-air diffuser</b>', 'cy');
  LBC.fan = label('fan', '<b>Cabin fan</b><br><span>1,400 lb/h ≈ 0.176 kg/s of air</span>');
  LBC.hatch = label('hatch', '<b>Side hatch window</b>');
  LBC.press = label('press', '<b>Cabin air</b><br><span>14.7 psia = 101.3 kPa · 21 % O₂, 79 % N₂</span>');
  labelMode = 'pump';
  LBP.imp = label('imp', '<b>Impeller</b><br><span>spins at 35,360 rpm, throws LH₂ outward fast</span>', 'warm');
  LBP.dif = label('dif', '<b>Vaned diffuser (your design)</b><br><span>channels widen → LH₂ slows → pressure rises</span>', 'cy');
  LBP.eye = label('eye', '<b>Inlet eye</b><br><span>LH₂ in (compressed liquid, −253 °C)</span>');
  LBP.vol = label('vol', '<b>Volute / casing</b><br><span>collects the high-pressure flow</span>');
  labelMode = 'ascent';
  setVent(S.cabin && S.cabin.diff ? S.cabin.diff : { D1: 0.1, D2: 0.134, L: 0.17, V1: 18.7, V2: 10.4, dP: 110, sep: true, shape: 'conical' });
  setPump(S.pump || { AR: 1.6, theta: 12, sep: true });
  if (S.cabin) { CAB.orbit = S.cabin.phase === 'orbit'; CAB.alt = S.cabin.alt; }
  if (MODE !== 'ascent') { cam.target = MODE === 'pump' ? [0, 0, 0] : [0.2, 0, 1.0]; cam.dist = MODE === 'pump' ? 1.3 : 3.6; cam.yaw = MODE === 'pump' ? -1.1 : 1.2; cam.pitch = MODE === 'pump' ? 0.75 : 0.12; }

  // ---------------------------------------------------------------- draw helpers
  function useLit(VP, eye, env) {
    gl.useProgram(LIT.p); const u = LIT.u;
    gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uCam, eye); gl.uniform3fv(u.uSun, env.sun); gl.uniform3fv(u.uSunC, env.sunC);
    gl.uniform3fv(u.uSky, env.sky); gl.uniform3fv(u.uGnd, env.gnd); gl.uniform3fv(u.uFogC, env.fogC); gl.uniform1f(u.uFogD, env.fogD);
    gl.uniform1f(u.uTone, 1); gl.uniform1f(u.uTime, wallT); gl.uniform3fv(u.uGlowP, env.glowP || [0, 0, -1000]); gl.uniform3fv(u.uGlowC, env.glowC || [1, 0.6, 0.3]);
    gl.uniform1f(u.uGlowI, env.glowI || 0); gl.uniform1f(u.uShade, env.shade || 1);
    gl.activeTexture(gl.TEXTURE0); gl.uniform1i(u.uTex, 0);
  }
  function drawLit(m, M, o) {
    o = o || {}; const u = LIT.u;
    gl.uniformMatrix4fv(u.uM, false, M); gl.uniform1f(u.uSpec, o.spec || 0.25); gl.uniform1f(u.uEmi, o.emi || 0); gl.uniform1f(u.uAlpha, o.alpha || 1);
    gl.uniform1f(u.uFur, o.fur || 0); gl.uniform1f(u.uWave, o.wave || 0); gl.uniform3fv(u.uWaveO, o.waveO || [0, 0, 0]); gl.uniform3fv(u.uWaveD, o.waveD || [0, 0, -1]);
    gl.uniform3fv(u.uTint, o.tint || [1, 1, 1]);
    if (o.tex) { gl.bindTexture(gl.TEXTURE_2D, o.tex); gl.uniform1f(u.uUseTex, 1); } else { gl.bindTexture(gl.TEXTURE_2D, blankTex); gl.uniform1f(u.uUseTex, 0); }
    gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_INT, 0);
  }
  function drawPlume(VP, eye, M, kind, len, wide, I, diam, seed, neck) {
    gl.useProgram(PLUME.p); const u = PLUME.u;
    gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniformMatrix4fv(u.uM, false, M); gl.uniform3fv(u.uCam, eye);
    gl.uniform1f(u.uLen, len); gl.uniform1f(u.uWide, wide); gl.uniform1f(u.uNeck, neck || 0); gl.uniform1f(u.uTime, wallT); gl.uniform1f(u.uKind, kind);
    gl.uniform1f(u.uI, I); gl.uniform1f(u.uDiam, diam || 6); gl.uniform1f(u.uSeed, seed || 0);
    gl.bindVertexArray(MESH.plume.vao); gl.drawElements(gl.TRIANGLES, MESH.plume.n, gl.UNSIGNED_INT, 0);
  }
  function drawParticles(VP, list, H, fov, additive) {
    if (!list.length) return;
    const n = Math.min(list.length, MAXP);
    for (let i = 0; i < n; i++) { const q = list[i], o = i * 9; pbuf[o] = q[0][0]; pbuf[o + 1] = q[0][1]; pbuf[o + 2] = q[0][2]; pbuf[o + 3] = q[1]; pbuf[o + 4] = q[2]; pbuf[o + 5] = q[3]; pbuf[o + 6] = q[4][0]; pbuf[o + 7] = q[4][1]; pbuf[o + 8] = q[4][2]; }
    gl.useProgram(PART.p); gl.uniformMatrix4fv(PART.u.uVP, false, VP); gl.uniform1f(PART.u.uScale, H / (2 * Math.tan(fov / 2)));
    gl.bindVertexArray(pvao); gl.bindBuffer(gl.ARRAY_BUFFER, pvbo); gl.bufferSubData(gl.ARRAY_BUFFER, 0, pbuf, 0, n * 9);
    gl.blendFunc(gl.ONE, additive ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA); gl.drawArrays(gl.POINTS, 0, n);
  }

  // ---------------------------------------------------------------- frame
  let W = 0, H = 0;
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 1.6), w = wrap.clientWidth, h = wrap.clientHeight;
    if (w !== W || h !== H) { W = w; H = h; canvas.width = over.width = Math.round(w * dpr); canvas.height = over.height = Math.round(h * dpr); canvas.style.width = over.style.width = w + 'px'; canvas.style.height = over.style.height = h + 'px'; }
  }
  let prev = performance.now();
  function frame(now) {
    const dt = Math.min(0.1, (now - prev) / 1000); prev = now; wallT += dt;
    resize();
    if (playing && target !== null && simT < target) {
      let slow = 1; for (const w of (S.slow || [])) if (simT > w[0] && simT < w[1]) slow = w[2];
      simT += dt * speed * rate * slow;
      if (simT >= target) { simT = target; if ($('play') && S.t1 !== undefined) { playing = false; $('play').textContent = '▶'; } const f = arrive; arrive = null; if (f) setTimeout(f, 0); }
    }
    gl.viewport(0, 0, canvas.width, canvas.height);
    try {
      if (MODE === 'ascent') drawAscent(); else if (MODE === 'cabin') drawCabin(); else drawPump();
    } catch (e) { console.error(e); $('err').textContent = String(e); $('err').style.display = 'block'; return; }
    requestAnimationFrame(frame);
  }

  function drawAscent() {
    const st = state(simT), asp = canvas.width / canvas.height;
    let c = autoCam(st, wallT);
    if (camId !== 'pad') { const dr = 0.22 * Math.sin(wallT * 0.11), ax = c.up; c = Object.assign({}, c, { eye: V3.add(c.tgt, rotAxis(V3.sub(c.eye, c.tgt), ax, dr)) }); }
    lastAuto = c;
    if (cam.mode === 'free') c = freeCam(c);
    const eye = c.eye, fov = c.fov * Math.PI / 180;
    const sunUp = clamp(V3.dot(SUN, st.ul) * 3 + 0.2, 0, 1);
    // ---- far pass (km): stars, planets, Earth, atmosphere
    const camK = V3.mul(V3.add(st.pos, eye), 0.001), tgtK = V3.mul(V3.add(st.pos, c.tgt), 0.001);
    const VK = lookAt(camK, tgtK, c.up), PK = persp(fov, asp, 0.05, 4e5), VPK = mmul(PK, VK);
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.disable(gl.BLEND);
    gl.useProgram(SKY.p); gl.uniformMatrix4fv(SKY.u.uIVP, false, minv(mmul(PK, lookAt([0, 0, 0], V3.sub(tgtK, camK), c.up))));
    gl.uniform3fv(SKY.u.uSun, SUN); gl.uniform1f(SKY.u.uStars, smooth(15, 60, st.z) * 0.9 + 0.1); gl.uniform1f(SKY.u.uTime, wallT);
    gl.bindVertexArray(FULLQ.vao); gl.drawElements(gl.TRIANGLES, 3, gl.UNSIGNED_INT, 0);
    // planets and the Moon (at 'infinity' = 2e5 km)
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    DOTS.forEach((d, i) => { const p = V3.add(camK, V3.mul(d.d, 2e5)); dotPos.set(p, i * 3); });
    gl.useProgram(DOT.p); gl.uniformMatrix4fv(DOT.u.uVP, false, VPK); gl.bindVertexArray(dotVAO.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, dotBuf); gl.bufferData(gl.ARRAY_BUFFER, dotPos, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.POINTS, 0, DOTS.length);
    // the Earth
    gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT);
    const EC = [0, 0, -RE - 0.0166];
    gl.useProgram(EARTH.p); const eu = EARTH.u;
    gl.uniformMatrix4fv(eu.uVP, false, VPK); gl.uniformMatrix3fv(eu.uRot, false, ROT); gl.uniform3fv(eu.uEC, EC); gl.uniform1f(eu.uR, RE);
    gl.uniform3fv(eu.uSun, SUN); gl.uniform3fv(eu.uCamK, camK); gl.uniform1f(eu.uTime, wallT); gl.uniform1f(eu.uHasDay, hasDay); gl.uniform1f(eu.uHasNight, hasNight);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T.day || blankTex); gl.uniform1i(eu.uDay, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, T.night || blankTex); gl.uniform1i(eu.uNight, 1); gl.activeTexture(gl.TEXTURE0);
    gl.bindVertexArray(MESH.earth.vao); gl.drawElements(gl.TRIANGLES, MESH.earth.n, gl.UNSIGNED_INT, 0);
    // atmosphere over everything far
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.SRC_ALPHA);
    gl.useProgram(ATMO.p); gl.uniformMatrix4fv(ATMO.u.uIVP, false, minv(VPK)); gl.uniform3fv(ATMO.u.uCamK, camK); gl.uniform3fv(ATMO.u.uSun, SUN);
    gl.uniform3fv(ATMO.u.uEC, EC); gl.uniform1f(ATMO.u.uR, RE); gl.uniform1f(ATMO.u.uRa, RE + 100); gl.uniform1f(ATMO.u.uI, 22.0);
    gl.bindVertexArray(FULLQ.vao); gl.drawElements(gl.TRIANGLES, 3, gl.UNSIGNED_INT, 0);

    // ---- near pass (m): ground, pad, stack, plumes, smoke
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.BLEND);
    const V = lookAt(eye, c.tgt, c.up), P = persp(fov, asp, 0.5, 2.5e5), VP = mmul(P, V);
    const dens = Math.exp(-st.z / 8);
    const env = { sun: SUN, sunC: V3.mul([1.0, 0.96, 0.9], 2.2), sky: V3.add(V3.mul([0.35, 0.5, 0.75], dens * 0.9), [0.1, 0.11, 0.14]), gnd: V3.mul([0.25, 0.33, 0.48], 0.75 + 0.3 * dens),
      fogC: V3.mul([0.55, 0.68, 0.85], dens), fogD: 0.00006 * dens, glowP: V3.add(V3.mul(st.a, -8), [0, 0, 0]), glowI: (st.srb + st.thr * 0.4) * (st.z < 2 ? 1 : 0.3), glowC: [1.0, 0.62, 0.3] };
    const gnd = st.z < 25;
    if (gnd) {
      gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(GROUND.p); const g = GROUND.u;
      gl.uniformMatrix4fv(g.uVP, false, VP); gl.uniformMatrix4fv(g.uM, false, frameM([1, 0, 0], [0, 1, 0], [0, 0, 1], V3.mul(st.pos, -1)));
      gl.uniform3fv(g.uCam, eye); gl.uniform3fv(g.uSun, SUN); gl.uniform3fv(g.uSunC, env.sunC); gl.uniform3fv(g.uSky, env.sky); gl.uniform3fv(g.uFogC, env.fogC);
      gl.uniform1f(g.uFogD, 0.00004 + 0.00004 * smooth(0, 10, st.z)); gl.uniform1f(g.uAlpha, 1 - smooth(6, 22, st.z)); gl.uniform1f(g.uTime, wallT); gl.uniform3fv(g.uOff, st.pos);
      gl.uniform1f(g.uFur, 0); gl.uniform1f(g.uWave, 0);
      gl.bindVertexArray(MESH.ground.vao); gl.drawElements(gl.TRIANGLES, MESH.ground.n, gl.UNSIGNED_INT, 0);
      gl.disable(gl.BLEND);
      if (st.z < 12) {
        useLit(VP, eye, env);
        const padX = [0, 1, 0], padY = [-1, 0, 0];               // pad built in the stack frame at its pre-roll heading
        const Mp = frameM(padX, padY, UP, V3.mul(st.pos, -1));
        drawLit(MESH.pad, Mp, { spec: 0.1 }); drawLit(MESH.wtr, Mp, { spec: 0.2 });
      }
      if (st.z < 20) { useLit(VP, eye, env); drawLit(MESH.vab, frameM([1, 0, 0], [0, 1, 0], [0, 0, 1], V3.mul(st.pos, -1)), { spec: 0.1 }); }
    }
    useLit(VP, eye, env);
    const Mo = stackM(st, 'orb');
    drawLit(MESH.orb, Mo, { spec: 0.35 });
    drawLit(MESH.et, stackM(st, 'et'), { spec: 0.15 });
    if (st.t < 170) { drawLit(MESH.srbL, stackM(st, 'srbL'), { spec: 0.3 }); drawLit(MESH.srbR, stackM(st, 'srbR'), { spec: 0.3 }); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -2);
    drawLit(MESH.name, Mo, { tex: T.name, spec: 0.2 }); drawLit(MESH.us, Mo, { tex: T.us, spec: 0.2 });
    gl.disable(gl.POLYGON_OFFSET_FILL);

    // smoke / steam (alpha), sorted far to near
    const parts = [];
    if (st.t > -7 && st.t < 200) collectSteam(st, parts, st.pos);
    if (st.t < -2) for (let k = 0; k < 140; k++) {               // LOX boil-off venting at the tank nose, and frost vapour
      const ph = (rnd(k) + wallT * 0.07 * (0.6 + rnd(k * 3))) % 1;
      const p = xformP(Mo, [ph * 6 + rnd(k * 5) * 3 - 1.5, rnd(k * 7) * 4 - 2, 45.5 - ph * 9 + rnd(k * 9) * 2]);
      parts.push([p, 0.32 * (1 - ph), 2.5 + ph * 7, k * 0.21, [0.97, 0.97, 0.98]]);
    }
    if (st.t > -16 && st.t < 8) for (let k = 0; k < 220; k++) {   // "rainbird" water spray onto the launch platform deck
      const ph = (rnd(k) + wallT * 0.55) % 1, an = (k % 16) / 16 * 6.2832, r0 = 24;
      const base = [r0 * Math.cos(an), r0 * Math.sin(an), -1.0], inward = [-Math.cos(an), -Math.sin(an), 0];
      const pa = V3.add(base, V3.add(V3.mul(inward, 13 * ph), [rnd(k * 3) * 2 - 1, rnd(k * 5) * 2 - 1, 9 * ph * (1 - ph) * 2]));
      parts.push([V3.sub(pa, st.pos), 0.3 * smooth(-16, -15, st.t), 1.4 + 2 * ph, k * 0.3, [0.92, 0.95, 1.0]]);
    }
    if (st.t > 0) collectSmoke(st, parts, sunUp, st.pos);
    if (st.t > 123.3 && st.t < 140) {
      const bsm = []; for (const part of ['srbL', 'srbR']) { const sg = part === 'srbL' ? 1 : -1; bsm.push({ part, p: [0, sg * 6.2 - sg * 1.0, 43.0], d: [0, -sg, -0.3] }, { part, p: [0, sg * 6.2 - sg * 1.6, 1.0], d: [0, -sg, -0.6] }); }
      collectPuffs(st, parts, st.pos, null, bsm, 123.4, [0.95, 0.9, 0.85], 40, 25, 10, 6);
    }
    if (st.t > 527 && st.t < 570) collectPuffs(st, parts, st.pos, null, [{ part: 'orb', p: [XB + 3.5, 1.5, ZN - 2], d: [1, 0.3, 0] }, { part: 'orb', p: [XB + 3.5, -1.5, ZN - 2], d: [1, -0.3, 0] }, { part: 'orb', p: [XB + 3.8, 2.2, ZAFT + 2], d: [1, 0.5, 0] }, { part: 'orb', p: [XB + 3.8, -2.2, ZAFT + 2], d: [1, -0.5, 0] }], 527.5, [0.9, 0.9, 0.95], 30, 6, 3, 2);
    if (st.t > 36 && st.t < 60) {                              // vapour cone around the stack in the transonic region
      const I = smooth(36, 42, st.t) * (1 - smooth(52, 60, st.t));
      for (let k = 0; k < 260; k++) { const an = rnd(k) * 6.283, zz = 14 + rnd(k * 3) * 26, rr = 6 + (zz - 14) * 0.22 + rnd(k * 5) * 2;
        const p = xformP(Mo, [Math.cos(an) * rr + 2, Math.sin(an) * rr * 1.3, zz]); parts.push([p, 0.22 * I, 5 + rnd(k) * 4, k * 0.3, [1, 1, 1]]); }
    }
    parts.forEach((q) => { q.dd = V3.dot(V3.sub(q[0], eye), V3.sub(q[0], eye)); });
    parts.sort((a, b) => b.dd - a.dd);
    // plumes (additive) drawn before the smoke so the smoke can partly hide the flames
    gl.blendFunc(gl.ONE, gl.ONE);
    const pf = clamp(Math.log10(Math.max(st.P, 1e-7) * 1e4) / 6.0, 0, 1);  // 1 at sea level, 0 in vacuum
    if (st.thr > 0.01) nozzles.forEach((nz, i) => {
      const p0 = xformP(Mo, nz), Mz = frameM(V3.mul(st.X, 1.2), V3.mul(st.Y, 1.2), st.a, p0);
      const I = clamp(st.thr, 0, 1.1) * (st.t < -5.5 ? smooth(-6.6, -5.5, st.t) : 1);
      drawPlume(VP, eye, Mz, 0, (10 + 22 * st.thr) * (1 + (1 - pf) * 1.8), mix(9, 0.95, pf), I * mix(0.55, 1.1, pf), mix(1.5, 7, pf), i * 3.1, pf * 0.6);
    });
    if (st.srb > 0.01) for (const part of ['srbL', 'srbR']) {
      const Ms = stackM(st, part), p0 = xformP(Ms, [0, part === 'srbL' ? 6.2 : -6.2, -3.3]);
      const Mz = frameM(V3.mul(st.X, 1.9), V3.mul(st.Y, 1.9), st.a, p0);
      drawPlume(VP, eye, Mz, 1, (55 + 40 * (1 - pf)) * (0.6 + 0.4 * st.srb), mix(5, 1.25, pf), 1.25 * st.srb, 6, part === 'srbL' ? 1 : 2);
    }
    if (st.t > 123.3 && st.t < 124.6) for (const part of ['srbL', 'srbR']) {        // 8 booster separation motors each end
      const sg = part === 'srbL' ? 1 : -1, Ms = stackM(st, part);
      for (const [zz, dz] of [[43, -0.3], [1, -0.6]]) for (let k = 0; k < 4; k++) {
        const p0 = xformP(Ms, [(k - 1.5) * 0.6, sg * (6.2 - 1.7), zz]), d = V3.norm(xformV(Ms, [0, -sg, dz]));
        const X2 = V3.norm(V3.cross(d, [0, 0, 1])), Y2 = V3.cross(d, X2); drawPlume(VP, eye, frameM(V3.mul(X2, 0.35), V3.mul(Y2, 0.35), V3.mul(d, -1), p0), 2, 14, 5, 1.6, 3, k);
      }
    }
    gl.depthMask(false);
    drawParticles(VP, parts, canvas.height, fov, false);
    gl.depthMask(true); gl.disable(gl.BLEND);

    // labels
    {
      const a = st.a, Mo2 = Mo;
      LB.orb.p = xformP(Mo2, [XB + 3.8, 0, ZN - 8]); LB.et.p = xformP(stackM(st, 'et'), [0, -4.2, 40]); LB.et.off = [-30, -20];
      LB.srb.p = st.t < 170 ? xformP(stackM(st, 'srbR'), [0, -6.2 - 1.8, 30]) : null; LB.srb.off = [-30, 10];
      LB.ssme.p = xformP(Mo2, [XB + 2.0, 0, ZAFT - 2.5]);
      LB.plume.p = st.thr > 0.2 ? xformP(Mo2, [XB + 1.6, 0, ZAFT - 18]) : null; LB.plume.off = [30, 30];
      LB.srbp.p = st.srb > 0.1 ? xformP(stackM(st, 'srbL'), [0, 6.2, -25]) : null; LB.srbp.off = [-30, 20];
      LB.steam.p = st.t > -5 && st.t < 40 && st.z < 2 ? V3.sub([60, 90, -5], st.pos) : null;
      LB.tower.p = st.z < 3 ? V3.sub([0, 14, 50], st.pos) : null; LB.wt.p = st.z < 3 ? V3.sub([-140, -170, 60], st.pos) : null;
      LB.sea.p = st.z < 30 ? V3.sub([6000 + st.z * 800, 2000, -16], st.pos) : null;
      const sunP = V3.add(eye, V3.mul(SUN, 5e4)); LB.sun.p = sunP;
      DOTS.forEach((d) => { const oc = V3.sub(camK, EC), b = V3.dot(oc, d.d), cc = V3.dot(oc, oc) - RE * RE, hidden = b < 0 && b * b - cc > 0;
        LB[d.n].p = st.z > 25 && !hidden ? V3.add(eye, V3.mul(d.d, 5e4)) : null; LB[d.n].off = d.n === 'Mercury' ? [-46, 34] : d.n === 'Mars' ? [46, 40] : d.n === 'Venus' ? [-50, -34] : [46, -38]; });
      // a point on the horizon in the downrange direction
      const hz = Math.sqrt(2 * RE * Math.max(st.z, 0.01)) * 1000, dip = Math.sqrt(2 * Math.max(st.z, 0.01) / RE);
      const hl = V3.norm(V3.sub(HD, V3.mul(st.ul, V3.dot(HD, st.ul)))), hdir = V3.norm(V3.sub(V3.mul(hl, Math.cos(dip)), V3.mul(st.ul, Math.sin(dip))));
      LB.limb.p = st.z > 60 ? V3.add(eye, V3.mul(hdir, Math.min(hz, 4e4))) : null;
      placeLabels(VP, W, H); hud(st);
    }
  }

  function drawCabin() {
    const C = CAB, asp = canvas.width / canvas.height;
    let c = cam.mode === 'auto' ? (() => { const an = 1.15 + 0.25 * Math.sin(wallT * 0.12); return { eye: [0.2 + 3.4 * Math.cos(an) * 0.6, 3.0 * Math.sin(an), 1.35 + 0.15 * Math.sin(wallT * 0.2)], tgt: [0.35, -0.1, 1.05], up: UP, fov: 52 }; })() : freeCam();
    lastAuto = c;
    const shake = C.orbit ? [0, 0, 0] : [Math.sin(wallT * 37) * 0.004, Math.cos(wallT * 41) * 0.004, Math.sin(wallT * 29) * 0.003];
    const eye = V3.add(c.eye, shake), fov = c.fov * Math.PI / 180;
    const V = lookAt(eye, c.tgt, c.up), P = persp(fov, asp, 0.03, 60), VP = mmul(P, V);
    gl.clearColor(0.05, 0.05, 0.06, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    const env = { sun: V3.norm([0.2, 0.5, 1.0]), sunC: [1.05, 1.03, 1.0], sky: [0.62, 0.62, 0.62], gnd: [0.32, 0.3, 0.28], fogC: [0, 0, 0], fogD: 0, shade: 1.0, glowI: 0 };
    useLit(VP, eye, env);
    const I4 = M4();
    drawLit(C.room, I4, { spec: 0.05 }); drawLit(C.lights, I4, { emi: 2.5 }); drawLit(C.vent, I4, { spec: 0.6, emi: 0.15 });
    if (!C.orbit) drawLit(C.seat, I4, { spec: 0.1 });
    // Kaylin: floating (slow drift + rotation) in orbit, strapped in her seat on ascent
    const fl = C.orbit ? [Math.sin(wallT * 0.4) * 0.05, Math.cos(wallT * 0.33) * 0.04, 1.05 + Math.sin(wallT * 0.5) * 0.05] : [0, -0.05, 0.52];
    const tilt = C.orbit ? 0.15 * Math.sin(wallT * 0.3) : 0;
    const Mk = frameM([Math.cos(tilt), 0, Math.sin(tilt)], [0, 1, 0], [-Math.sin(tilt), 0, Math.cos(tilt)], fl);
    drawLit(C.orbit ? C.kb : C.ka, Mk, { spec: 0.15 });
    drawLit(C.orbit ? C.kh : C.kah, Mk, { spec: 0.35, wave: C.orbit ? 0.06 : 0.004, waveO: [0, 0, 0.75], waveD: [0, 0, -1] });
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -2);
    if (T.usc) drawLit(C.orbit ? C.logo : C.patch, Mk, { tex: T.usc, spec: 0.1 });
    gl.disable(gl.POLYGON_OFFSET_FILL);
    // Junie: in orbit she floats near the vent; on ascent she rides in a padded seat
    const jp = C.orbit ? [0.95 + Math.sin(wallT * 0.45) * 0.08, -0.25 + Math.cos(wallT * 0.37) * 0.05, 1.25 + Math.sin(wallT * 0.6) * 0.06] : [0.8, -0.05, 0.43];
    const ja = C.orbit ? -0.9 + 0.3 * Math.sin(wallT * 0.25) : -0.25;
    const Mj = frameM([Math.cos(ja), Math.sin(ja), 0], [-Math.sin(ja), Math.cos(ja), 0], [0, 0, 1], jp);
    const breeze = clamp(C.d.V2 / 12, 0.02, 0.6) * (C.orbit ? 1 : 0.2);
    drawLit(C.orbit ? C.jf : C.jsf, Mj, { fur: 0.005, spec: 0.08, wave: 0.03 * breeze, waveO: [0, 0, 0], waveD: [0, 0, 1] });
    drawLit(C.orbit ? C.jb : C.js, Mj, { spec: 0.7 });
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -2); drawLit(C.tag, Mj, { tex: T.tag }); gl.disable(gl.POLYGON_OFFSET_FILL);
    // the hatch window
    gl.useProgram(WIN.p); gl.uniformMatrix4fv(WIN.u.uVP, false, VP); gl.uniformMatrix4fv(WIN.u.uM, false, I4); gl.uniform1f(WIN.u.uAlt, C.orbit ? 350 : state(simT).z); gl.uniform1f(WIN.u.uTime, wallT); gl.uniform1f(WIN.u.uOrbit, C.orbit ? 1 : 0);
    gl.uniform1f(WIN.u.uFur, 0); gl.uniform1f(WIN.u.uWave, 0);
    gl.bindVertexArray(C.win.vao); gl.drawElements(gl.TRIANGLES, C.win.n, gl.UNSIGNED_INT, 0);
    // air leaving the vent: particles coloured by speed, slowing through the diffuser
    const parts = [], d = C.d, L = d.L, sep = d.sep;
    for (let k = 0; k < 520; k++) {
      const ph = (rnd(k) + wallT * (0.25 + 0.1 * rnd(k * 3))) % 1;
      const x = ph * (0.25 + L + 1.6);                         // distance from the wall
      let r, v;
      if (x < 0.25) { r = d.D1 / 2; v = d.V1; } else if (x < 0.25 + L) { const s = (x - 0.25) / L; r = d.D1 / 2 + (d.D2 - d.D1) / 2 * s; v = d.V1 * Math.pow(d.D1 / 2 / r, 2); } else { r = d.D2 / 2 * (1 + (x - 0.25 - L) * 0.5); v = d.V2 * Math.exp(-(x - 0.25 - L) * 1.2); }
      const an = rnd(k * 7) * 6.283, rr = Math.sqrt(rnd(k * 11)) * r * 0.92;
      const back = sep && x > 0.25 + L * 0.4 && x < 0.25 + L && rr > r * 0.6;
      const p = [C.x0 - x, C.y0 + Math.cos(an) * rr, C.z0 + Math.sin(an) * rr];
      const col = back ? [1, 0.2, 0.8] : turbo(clamp(v / d.V1, 0, 1));
      parts.push([p, 0.85 * (x > 0.25 + L ? Math.exp(-(x - 0.25 - L) * 1.0) : 1), 0.016, k * 0.1, col]);
    }
    gl.enable(gl.BLEND); gl.depthMask(false); drawParticles(VP, parts, canvas.height, fov, true); gl.depthMask(true); gl.disable(gl.BLEND);
    // labels
    LBC.kay.p = xformP(Mk, [0, 0.0, 0.86]); LBC.jun.p = xformP(Mj, [0, 0.15, 0.58]); LBC.jun.off = [26, -30];
    LBC.vent.p = [C.x0 - 0.25 - L, C.y0, C.z0 + d.D2 / 2]; LBC.vent.off = [-30, -40];
    LBC.fan.p = [C.x0 - 0.1, C.y0, C.z0 - 0.06]; LBC.fan.off = [-20, 46];
    LBC.hatch.p = [-2.17, 0.3, 1.75]; LBC.hatch.off = [30, -20];
    LBC.press.p = [-1.2, -1.85, 0.7]; LBC.press.off = [-30, 10];
    placeLabels(VP, W, H);
  }

  function drawPump() {
    const Pm = PUMP, asp = canvas.width / canvas.height;
    let c = cam.mode === 'auto' ? (() => { const an = -1.1 + wallT * 0.12; return { eye: [1.15 * Math.cos(an), 1.15 * Math.sin(an), 0.95], tgt: [0, 0, -0.02], up: UP, fov: 45 }; })() : freeCam();
    lastAuto = c;
    const fov = c.fov * Math.PI / 180, V = lookAt(c.eye, c.tgt, c.up), P = persp(fov, asp, 0.02, 50), VP = mmul(P, V);
    gl.clearColor(0.02, 0.03, 0.06, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    const env = { sun: V3.norm([0.4, -0.5, 1]), sunC: [1.6, 1.55, 1.5], sky: [0.35, 0.42, 0.55], gnd: [0.12, 0.12, 0.16], fogC: [0, 0, 0], fogD: 0, shade: 1, glowI: 0 };
    useLit(VP, c.eye, env);
    const ang = wallT * 4.0, Mr = frameM([Math.cos(ang), Math.sin(ang), 0], [-Math.sin(ang), Math.cos(ang), 0], [0, 0, 1], [0, 0, 0]);
    drawLit(Pm.rot, Mr, { spec: 0.8 }); drawLit(Pm.stat, M4(), { spec: 0.6, emi: 0.12 });
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    drawLit(Pm.cas, M4(), { alpha: 0.18, spec: 0.9 }); gl.depthMask(true);
    // LH2 particles: axial inlet -> impeller (fast, swirling) -> diffuser (slowing) -> volute
    const parts = [], d = Pm.d, r1 = Pm.r1, r2 = Pm.r2;
    for (let k = 0; k < 900; k++) {
      const ph = (rnd(k) + wallT * 0.22) % 1, a0 = rnd(k * 3) * 6.283; let p, v, back = false;
      if (ph < 0.25) { const s = ph / 0.25; p = [Math.cos(a0) * 0.05 * rnd(k * 5), Math.sin(a0) * 0.05 * rnd(k * 5), -0.28 + 0.28 * s]; v = 0.25; }
      else if (ph < 0.55) { const s = (ph - 0.25) / 0.3, r = 0.06 + (r1 - 0.06) * s, a = a0 + s * 2.6 + ang; p = [r * Math.cos(a), r * Math.sin(a), 0.004]; v = 0.3 + 0.7 * s; }
      else if (ph < 0.9) { const s = (ph - 0.55) / 0.35, r = r1 + (r2 - r1) * s, a = a0 + 2.6 + s * 0.6 + ang * 0.0; p = [r * Math.cos(a), r * Math.sin(a), 0.004]; v = Math.pow(r1 / r, 2);
        if (d.sep && s > 0.35 && rnd(k * 9) < 0.35) { back = true; } }
      else { const s = (ph - 0.9) / 0.1, r = r2 * 1.12, a = a0 + 3.2 + s * 1.5; p = [r * Math.cos(a), r * Math.sin(a), 0.004]; v = Math.pow(r1 / r2, 2) * 0.9; }
      parts.push([p, 0.9, 0.022, k * 0.1, back ? [1, 0.2, 0.85] : turbo(v)]);
    }
    gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); drawParticles(VP, parts, canvas.height, fov, true); gl.depthMask(true); gl.disable(gl.BLEND);
    LBP.imp.p = [r1 * 0.7, 0, 0.03]; LBP.imp.off = [30, -40];
    LBP.dif.p = [-(r1 + r2) / 2, 0.05, 0.03]; LBP.dif.off = [-30, -30];
    LBP.eye.p = [0, 0, -0.25]; LBP.eye.off = [30, 30];
    LBP.vol.p = [0, -r2 * 1.25, 0.05]; LBP.vol.off = [-30, 30];
    placeLabels(VP, W, H);
  }
  function turbo(x) {
    x = clamp(x, 0, 1);
    return [0.13572138 + x * (4.6153926 + x * (-42.66032258 + x * (132.13108234 + x * (-152.94239396 + x * 59.28637943)))),
      0.09140261 + x * (2.19418839 + x * (4.84296658 + x * (-14.18503333 + x * (4.27729857 + x * 2.82956604)))),
      0.1066733 + x * (12.64194608 + x * (-60.58204836 + x * (110.36276771 + x * (-89.90310912 + x * 27.34824973))))].map((v) => clamp(v, 0, 1));
  }
  // ---------------------------------------------------------------- API for the game (eng_game.js)
  window.SIM = {
    setMode(m) { MODE = m; cam.mode = 'auto'; if (m === 'cabin') { cam.target = [0.2, 0, 1.0]; cam.dist = 3.6; cam.yaw = 1.2; cam.pitch = 0.12; } if (m === 'pump') { cam.target = [0, 0, 0]; cam.dist = 1.3; cam.yaw = -1.1; cam.pitch = 0.75; } hud(state(simT)); },
    mode: () => MODE,
    setT(t) { simT = t; target = t; arrive = null; },
    playTo(t, r, cb) { target = t; rate = r || 1; arrive = cb || null; playing = true; },
    setCam(id) { camId = id; cam.mode = 'auto'; },
    setHold(txt) { holdLabel = txt; },
    setCabin(orbit) { CAB.orbit = orbit; },
    setVent, setPump,
    labels(on) { showLabels = on; }, labelsOn: () => showLabels,
    resetCam() { cam.mode = 'auto'; },
    hud(on) { hudOn = on; },
    t: () => simT, state: () => state(simT), cam,
  };
  window.__sim = { setT: (t) => { simT = t; target = t; playing = false; }, state: () => state(simT), cam };
  if (S.mode !== 'ascent') { document.querySelectorAll('.asc').forEach((e) => e.style.display = 'none'); }
  requestAnimationFrame(frame);
})();
