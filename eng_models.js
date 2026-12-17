// ===== ENDEAVOUR ENGINE: models (stack, launch pad, crew, turbopump) ================================
// Stack frame (metres): Z along the stack (nose up on the pad), external tank centred on the Z axis with its
// bottom at Z = 0, orbiter on the +X side (belly facing the tank), solid rocket boosters at Y = +/-6.2.
// Real sizes: ET 46.9 m x 8.4 m, SRB 45.5 m x 3.71 m, orbiter 37.2 m long with a 23.8 m wingspan.
const COL = {
  foam: hexc('#c0662a'), foam2: hexc('#b25e2c'), inter: hexc('#a9673e'), white: hexc('#ecebe6'), off: hexc('#d9d4c6'),
  tile: hexc('#1d1d20'), rcc: hexc('#3b3b3f'), glass: hexc('#0b0d12'), metal: hexc('#8d9096'), dark: hexc('#2a2b2f'),
  bell: hexc('#55575c'), copper: hexc('#8a5a3a'), grey: hexc('#9aa0a6'), red: hexc('#8e2c22'),
};

// ---------------------------------------------------------------------------------- external tank
function buildET(mb) {
  const R = 4.2, prof = [];
  // aft dome, LH2 barrel, intertank, LOX barrel, LOX ogive and nose spike
  for (let k = 0; k <= 8; k++) { const a = k / 8 * Math.PI / 2; prof.push([1.6 * (1 - Math.cos(a)), R * Math.sin(a) + 0.001]); }
  prof.push([29.0, R], [29.6, R + 0.03], [36.0, R + 0.03], [36.6, R]);
  for (let k = 0; k <= 14; k++) { const s = k / 14; prof.push([36.6 + s * 9.3, R * Math.sqrt(Math.max(0, 1 - Math.pow(s, 1.6))) * (1 - 0.06 * s) + 0.25 * s]); }
  prof.push([46.2, 0.18], [46.9, 0.05]);
  mb.lathe([0, 0, 0], [0, 0, 1], prof, (i, j, p) => {
    const z = p[2];
    if (z > 29.4 && z < 36.2) { const rib = 0.5 + 0.5 * Math.cos(Math.atan2(p[1], p[0]) * 36); return V3.lerp(COL.inter, COL.foam2, rib * 0.5); }
    const v = 0.93 + 0.07 * Math.sin(z * 1.7 + j * 0.3);
    return V3.mul(z > 36 ? COL.foam : COL.foam2, v);
  }, 64);
  // LOX feed line and pressurisation line running down the right side
  mb.lathe([3.0, -4.05, 1.5], [0, 0, 1], [[0, 0.22], [34.5, 0.22]], COL.foam, 12);
  mb.lathe([1.3, -4.3, 4.0], [0, 0, 1], [[0, 0.12], [40.0, 0.12]], COL.foam2, 10);
  // forward bipod and aft attach struts toward the orbiter
  mb.beam([4.1, 1.2, 37.4], [6.1, 0.4, 34.8], 0.3, COL.metal); mb.beam([4.1, -1.2, 37.4], [6.1, -0.4, 34.8], 0.3, COL.metal);
  mb.beam([4.0, 2.2, 3.6], [6.2, 2.0, 3.8], 0.45, COL.metal); mb.beam([4.0, -2.2, 3.6], [6.2, -2.0, 3.8], 0.45, COL.metal);
}

// ---------------------------------------------------------------------------------- solid rocket booster
function buildSRB(mb, y) {
  const R = 1.855, o = [0, y, 0], prof = [];
  prof.push([-1.2, 2.6], [0.0, 2.6], [0.4, 2.55], [3.2, R + 0.04], [3.6, R]);   // aft skirt
  for (const z of [7, 14.5, 22, 29.5, 36.5]) prof.push([z - 0.15, R], [z, R + 0.035], [z + 0.15, R]); // field joints
  prof.push([38.0, R], [38.4, R + 0.02]);
  for (let k = 0; k <= 10; k++) { const s = k / 10; prof.push([38.4 + s * 6.2, (R + 0.02) * Math.pow(1 - s, 0.62) * (1 - 0.5 * s) + 0.25 * (1 - s) + 0.05]); }
  prof.push([44.9, 0.05]);
  mb.lathe(o, [0, 0, 1], prof, (i, j, p) => {
    const z = p[2];
    if (z < 0.5) return COL.grey;
    const joint = Math.abs(((z % 7.5) + 7.5) % 7.5 - 7.0) < 0.2 && z < 37 ? 0.85 : 1.0;
    return V3.mul(COL.white, joint * (0.96 + 0.04 * Math.sin(j)));
  }, 48);
  // nozzle (partly hidden by the skirt) and the forward attach strut to the tank
  mb.lathe([0, y, -1.0], [0, 0, -1], [[0, 0.9], [0.5, 1.1], [1.6, 1.55], [2.3, 1.9]], COL.dark, 32);
  mb.beam([0, y - Math.sign(y) * 1.8, 38.0], [0, Math.sign(y) * 4.0, 38.8], 0.35, COL.metal);
  mb.beam([0, y - Math.sign(y) * 1.8, 5.2], [0, Math.sign(y) * 4.0, 5.6], 0.35, COL.metal);
}

// ---------------------------------------------------------------------------------- the orbiter
// u = distance back from the nose tip; belly plane at X = XB; fuselage centred at Y = 0.
const XB = 5.4, ZN = 37.6, ZAFT = ZN - 32.8;
function orbP(u, x, y) { return [XB + x, y, ZN - u]; }
function buildOrbiter(mb) {
  // fuselage stations: u, half-width W, height H (belly to top), boxiness
  const st = [[0.0, 0.05, 0.10, 2.0], [0.35, 0.55, 0.75, 2.0], [1.0, 1.05, 1.35, 2.2], [2.2, 1.6, 2.1, 2.4], [3.8, 2.05, 2.85, 2.6],
    [5.2, 2.3, 3.5, 2.8], [6.4, 2.45, 4.05, 3.0], [7.6, 2.55, 4.15, 3.2], [8.8, 2.62, 3.85, 3.6], [10.2, 2.65, 3.72, 4.0],
    [18.0, 2.66, 3.72, 4.2], [26.0, 2.68, 3.72, 4.2], [28.5, 2.72, 3.7, 4.4], [32.8, 2.75, 3.6, 4.6]];
  const nj = 44, P = [];
  for (const [u, W, H, e] of st) {
    const row = [], hc = H * 0.5 + (u < 3 ? (1 - u / 3) * 0.4 : 0);   // nose sits slightly low (droop)
    for (let j = 0; j < nj; j++) {
      const th = j / nj * Math.PI * 2, c = Math.cos(th), s = Math.sin(th);
      const ee = s < 0 ? e * 1.6 : e;                      // flatter belly
      const xr = Math.sign(s) * Math.pow(Math.abs(s), 2 / ee) * (s < 0 ? hc : H - hc);
      const yr = Math.sign(c) * Math.pow(Math.abs(c), 2 / ee) * W;
      row.push(orbP(u, hc + xr - (s < 0 ? 0 : 0), yr));
    }
    P.push(row);
  }
  const colF = (i, j, p, n) => {
    const u = ZN - p[2], up = n[0];               // +X is the top of the orbiter
    if (u < 0.9) return COL.rcc;                  // reinforced carbon-carbon nose cap
    if (up < -0.35) return COL.tile;              // black HRSI tiles under the belly
    if (u > 4.6 && u < 7.4 && up > 0.25 && Math.abs(p[1]) < 1.9 && p[0] - XB > 2.9) {
      const k = Math.floor((p[1] + 1.9) / 0.63); return (u > 5.0 && u < 6.9 && (p[1] + 1.9) % 0.63 > 0.07) ? COL.glass : COL.tile;
    }
    if (u < 4.6 && up < 0.2) return COL.tile;     // dark chine around the nose
    if (u > 10.2 && u < 28.3 && up > 0.85 && Math.abs(Math.abs(p[1]) - 0.0) < 0.05) return COL.grey; // bay door seam
    const blanket = 0.95 + 0.05 * Math.sin(u * 3.1) * Math.sin(p[1] * 4.7);
    return V3.mul(up > 0.6 ? COL.off : COL.white, blanket);
  };
  mb.grid(P, colF, true);
  // aft bulkhead cap
  const capC = orbP(32.8, 1.8, 0); const last = P[P.length - 1], b0 = mb.count;
  mb.v(capC, [0, 0, -1], COL.dark); last.forEach((p) => mb.v(p, [0, 0, -1], COL.dark));
  for (let j = 0; j < nj; j++) mb.t(b0, b0 + 1 + j, b0 + 1 + (j + 1) % nj);
  // double-delta wings (planform in the Y-Z plane at the belly), thick at the root
  for (const sg of [1, -1]) {
    const pts = [[2.55, 11.0], [4.95, 20.6], [11.9, 31.2], [11.9, 32.2], [2.7, 33.0]].map(([y, u]) => orbP(u, 0.55, sg * y));
    const edge = (i) => (i === 0 || i === 1) ? COL.rcc : (i === 3 ? COL.tile : COL.white);
    mb.slab(sg > 0 ? pts : pts.slice().reverse(), [1, 0, 0], 0.55, COL.white, COL.tile, (i) => edge(sg > 0 ? i : 3 - i));
    // elevons (slightly darker trailing panels)
    const ev = [[3.0, 32.15], [11.6, 31.95], [11.6, 32.3], [3.0, 32.95]].map(([y, u]) => orbP(u, 0.85, sg * y));
    mb.slab(ev, [1, 0, 0], 0.08, COL.off, COL.tile, COL.grey);
  }
  // vertical tail with rudder / speed brake
  const tail = [[25.6, 3.7], [31.3, 11.6], [33.4, 11.6], [34.0, 3.6]].map(([u, h]) => orbP(u, h, 0));
  mb.slab(tail, [0, 1, 0], 0.38, COL.white, COL.white, (i) => i === 0 ? COL.rcc : COL.white);
  const rud = [[32.0, 4.4], [33.25, 11.3], [33.9, 11.3], [34.0, 4.4]].map(([u, h]) => orbP(u, h, 0));
  mb.slab(rud, [0, 1, 0], 0.42, COL.off, COL.off, COL.grey);
  // OMS pods
  for (const sg of [1, -1]) {
    mb.lathe(orbP(27.0, 3.55, sg * 1.75), [0, 0, -1], [[0, 0.05], [0.6, 0.6], [1.5, 0.95], [5.0, 1.05], [6.1, 0.95]],
      (i, j, p, n) => (n[0] < -0.2 ? COL.tile : COL.white), 24);
    mb.lathe(orbP(33.1, 3.55, sg * 1.75), [0, 0, -1], [[0, 0.25], [0.6, 0.38], [1.3, 0.48]], COL.dark, 16);
  }
  // body flap
  mb.box([XB - 0.1, -3.4, ZAFT - 2.2], [XB + 0.3, 3.4, ZAFT], COL.tile);
  // three RS-25 main engines: #1 high on the centreline, #2 and #3 lower and outboard
  const eng = [[XB + 2.85, 0], [XB + 1.0, 1.35], [XB + 1.0, -1.35]];
  for (const [x, y] of eng) {
    mb.lathe([x, y, ZAFT + 0.2], [0, 0, -1], [[0, 0.72], [0.6, 0.6], [0.9, 0.34], [1.15, 0.36], [1.8, 0.62], [2.6, 0.88], [3.4, 1.06], [4.1, 1.18], [4.15, 1.2]],
      (i, j, p, n) => (i >= 3 ? V3.mul(COL.bell, 0.9 + 0.1 * Math.cos(j * 2.4)) : COL.dark), 40);
  }
  return eng.map(([x, y]) => [x, y, ZAFT + 0.2 - 4.15]);           // nozzle exit centres
}

// ---------------------------------------------------------------------------------- decals (canvas textures)
function decalCanvas(kind, logo) {
  const cv = document.createElement('canvas');
  if (kind === 'name') {
    cv.width = 1024; cv.height = 256; const c = cv.getContext('2d');
    c.clearRect(0, 0, 1024, 256);
    // US flag
    const fx = 30, fy = 58, fw = 210, fh = 140;
    for (let k = 0; k < 13; k++) { c.fillStyle = k % 2 ? '#ffffff' : '#b22234'; c.fillRect(fx, fy + k * fh / 13, fw, fh / 13 + 0.5); }
    c.fillStyle = '#3c3b6e'; c.fillRect(fx, fy, fw * 0.4, fh * 7 / 13);
    c.fillStyle = '#fff'; for (let r = 0; r < 5; r++) for (let q = 0; q < 6; q++) { c.beginPath(); c.arc(fx + 8 + q * 13.4, fy + 8 + r * 14, 2.6, 0, 7); c.fill(); }
    c.fillStyle = '#121212'; c.font = 'italic 600 150px Georgia, "Times New Roman", serif'; c.textBaseline = 'middle';
    c.fillText('Endeavour', 280, 132);
  } else if (kind === 'us') {
    cv.width = 1024; cv.height = 160; const c = cv.getContext('2d');
    c.fillStyle = '#151515'; c.font = '700 112px Helvetica, Arial, sans-serif'; c.textBaseline = 'middle'; c.textAlign = 'center';
    c.fillText('United States', 512, 84);
  } else if (kind === 'usc' && logo) {
    cv.width = logo.width; cv.height = logo.height; cv.getContext('2d').drawImage(logo, 0, 0);
  } else if (kind === 'tag') {
    cv.width = 256; cv.height = 256; const c = cv.getContext('2d');
    c.fillStyle = '#e8b923'; c.beginPath(); c.arc(128, 128, 120, 0, 7); c.fill();
    c.fillStyle = '#7a1414'; c.font = '700 64px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('JUNIE', 128, 132);
  }
  return cv;
}
function buildDecals(mbName, mbUS) {
  // "Endeavour" + flag on both sides of the forward fuselage, "United States" on the left wing
  for (const sg of [1, -1]) {
    const u0 = 9.4, L = 7.6, h = 1.9;
    const o = orbP(sg > 0 ? u0 + L : u0, 1.25, sg * 2.69);
    mbName.quad(o, [0, 0, sg > 0 ? L : -L], [h, 0, 0], [1, 1, 1], sg < 0);
  }
  const o = orbP(29.0, 0.84, -9.6);
  mbUS.quad(o, [0, 6.4, 0], [0, 0, 5.6 * 0.18], [1, 1, 1], true);
}

// ---------------------------------------------------------------------------------- Launch Complex 39A
function buildPad(mb, mbW) {
  const G = -16.0, T = -1.3;                   // ground (pad deck) and the top of the mobile launcher platform
  // mobile launcher platform (49 x 41 m, 7.6 m tall) on six pedestals, with the SRB and SSME exhaust holes
  mb.box([-22, -24.5, T - 7.6], [26, 24.5, T], (n) => n[2] > 0.5 ? hexc('#7c7e80') : hexc('#6c6f72'));
  for (const [x, y] of [[-18, -20], [-18, 20], [22, -20], [22, 20], [2, -20], [2, 20]]) mb.box([x - 2, y - 2, G], [x + 2, y + 2, T - 7.6], hexc('#777777'));
  mb.box([-2.6, -9.0, T - 0.05], [2.6, -3.4, T + 0.05], hexc('#1e1e1e')); mb.box([-2.6, 3.4, T - 0.05], [2.6, 9.0, T + 0.05], hexc('#1e1e1e'));
  mb.box([5.0, -3.4, T - 0.05], [11.0, 3.4, T + 0.05], hexc('#1e1e1e'));
  for (const [x, y] of [[-1.6, -6.2], [1.6, -6.2], [-1.6, 6.2], [1.6, 6.2]]) mb.box([x - 0.4, y - 0.4, T], [x + 0.4, y + 0.4, T + 0.3], hexc('#555555'));
  // tail service masts beside the orbiter's engines
  mb.box([12, -11, T], [15, -8, T + 9], hexc('#8a8d90')); mb.box([12, 8, T], [15, 11, T + 9], hexc('#8a8d90'));
  // pad deck (hardstand) and the flame trench running north-south under the platform
  mb.box([-140, -140, G - 1], [140, 140, G], hexc('#9b9b95'));
  mb.box([-12, -150, G - 0.6], [12, 150, G + 0.05], hexc('#55534f'));
  // fixed service structure: lattice tower with lightning mast (west of the stack)
  const tx = -14, ty = 0, w = 10, lv = 22, H = 75;
  const tc = hexc('#9b3a22'), tg = hexc('#7d7f81');
  for (const [x, y] of [[0, 0], [w, 0], [0, w], [w, w]]) mb.beam([tx + x - w / 2, ty + y - w / 2, G], [tx + x - w / 2, ty + y - w / 2, G + H], 0.7, tc);
  for (let k = 0; k <= lv; k++) {
    const z = G + k * H / lv, x0 = tx - w / 2, y0 = ty - w / 2;
    mb.beam([x0, y0, z], [x0 + w, y0, z], 0.35, tc); mb.beam([x0, y0 + w, z], [x0 + w, y0 + w, z], 0.35, tc);
    mb.beam([x0, y0, z], [x0, y0 + w, z], 0.35, tc); mb.beam([x0 + w, y0, z], [x0 + w, y0 + w, z], 0.35, tc);
    if (k < lv) { const z2 = z + H / lv; mb.beam([x0, y0, z], [x0 + w, y0, z2], 0.22, tc); mb.beam([x0 + w, y0 + w, z], [x0, y0 + w, z2], 0.22, tc);
      mb.beam([x0, y0, z], [x0, y0 + w, z2], 0.22, tc); mb.beam([x0 + w, y0 + w, z], [x0 + w, y0, z2], 0.22, tc); }
    if (k % 4 === 2) mb.box([x0 - 0.5, y0 - 0.5, z - 0.2], [x0 + w + 0.5, y0 + w + 0.5, z + 0.25], tg);
  }
  mb.beam([tx, ty, G + H], [tx, ty, G + H + 24], 0.9, hexc('#d9d9d9'));
  mb.lathe([tx, ty, G + H + 24], [0, 0, 1], [[0, 0.5], [2.5, 0.05]], hexc('#d9d9d9'), 8);
  // crew access arm (swung back) and the gaseous-oxygen vent arm (retracted)
  mb.box([tx + 5, ty - 1.5, 30], [tx + 12, ty + 1.5, 32.5], tg);
  mb.box([tx + 5, ty + 4.5, 49], [tx + 10, ty + 6.5, 50.5], tg);
  // rotating service structure, rolled back
  mb.box([-40, 18, G], [-22, 40, 42], (n) => n[2] > 0.5 ? hexc('#8e8f8c') : hexc('#a2a39f'));
  // the 300,000-gallon sound-suppression water tower (about 88 m tall), north-west of the pad
  const wx = -170, wy = 140;
  for (const [x, y] of [[-6, -6], [6, -6], [-6, 6], [6, 6]]) mbW.beam([wx + x, wy + y, G], [wx + x * 0.45, wy + y * 0.45, G + 74], 0.9, hexc('#c8c8c4'));
  mbW.lathe([wx, wy, G + 74], [0, 0, 1], [[0, 0.3], [1.5, 6.5], [8.0, 7.0], [11.0, 6.2], [13.5, 0.3]], hexc('#e8e6df'), 32);
}

// ---------------------------------------------------------------------------------- crew: Kaylin and Junie
// Human scale (metres). Origin at the hip centre; +Y faces forward (toward the viewer), +Z up.
const SKIN = hexc('#f3d0bb'), SKIN2 = hexc('#e9b9a3'), HAIR = hexc('#5a3823'), HAIR2 = hexc('#6d4529'), USCRED = hexc('#9d1a1f'), USCGOLD = hexc('#ffcc00'),
  JEANS = hexc('#3a5276'), SHOE = hexc('#f2f2ef'), ORANGE = hexc('#ee6b1f'), DOG = hexc('#6e3b1f'), DOG2 = hexc('#8c5232'), DOG3 = hexc('#55301a');
// smooth capsule between a and b (radii r0 -> r1), round ends
function capsule(mb, a, b, r0, r1, col, seg) {
  const d = V3.sub(b, a), L = V3.len(d), prof = [];
  for (let k = 0; k <= 5; k++) { const t = -Math.PI / 2 + k / 5 * Math.PI / 2; prof.push([r0 + Math.sin(t) * r0, Math.cos(t) * r0 + 1e-4]); }
  for (let k = 1; k < 6; k++) { const s = k / 6; prof.push([r0 + (L - r0 - r1) * s, mix(r0, r1, s)]); }
  for (let k = 0; k <= 5; k++) { const t = k / 5 * Math.PI / 2; prof.push([L - r1 + Math.sin(t) * r1, Math.cos(t) * r1 + 1e-4]); }
  mb.lathe(V3.sub(a, V3.mul(V3.norm(d), 0)), d, prof.map(([s0, r]) => [s0 - 0, r]), col, seg || 18);
}
// lofted body: rows of [z, rx, ry, cy] ellipses
function loft(mb, rows, col, nj) {
  nj = nj || 36; const P = rows.map(([z, rx, ry, cy]) => { const row = []; for (let j = 0; j < nj; j++) { const a = j / nj * 6.2832; row.push([rx * Math.cos(a), (cy || 0) + ry * Math.sin(a), z]); } return row; });
  mb.grid(P, typeof col === 'function' ? col : () => col, true);
  const cap = (row, z, up) => { const b = mb.count; mb.v([0, 0, z], [0, 0, up], typeof col === 'function' ? col(0, 0, [0, 0, z], [0, 0, up]) : col); row.forEach((p) => mb.v(p, [0, 0, up], typeof col === 'function' ? col(0, 0, p, [0, 0, up]) : col)); for (let j = 0; j < row.length; j++) up > 0 ? mb.t(b, b + 1 + j, b + 1 + (j + 1) % row.length) : mb.t(b, b + 1 + (j + 1) % row.length, b + 1 + j); };
  cap(P[0], rows[0][0], -1); cap(P[P.length - 1], rows[rows.length - 1][0], 1);
}
function hairSheet(mb, a0, a1, z0, len, flare, back) {
  const ni = 14, nj = 22, P = [];
  for (let i = 0; i <= ni; i++) {
    const t = i / ni, z = z0 - t * len, row = [];
    for (let j = 0; j <= nj; j++) {
      const a = (a0 + (a1 - a0) * j / nj) * Math.PI / 180;
      let R = 0.1 + flare * smooth(0.25, 0.75, t) + 0.004 * Math.sin(j * 2.1);
      const sy = Math.sin(a) < 0 ? 1.18 : 1.0;                       // fuller at the back of the head
      row.push([Math.cos(a) * R * (1 + 0.25 * smooth(0.4, 0.9, t) * Math.abs(Math.cos(a))), Math.sin(a) * R * sy - (back ? 0.03 * smooth(0.3, 1, t) : 0), z]);
    }
    P.push(row);
  }
  mb.grid(P, (i, j) => V3.mul(j % 3 === 0 ? HAIR2 : HAIR, 0.92 + 0.1 * Math.sin(j * 1.7 + i * 0.3)), false);
}
function buildKaylin(mbBody, mbHair, pose, suit) {
  const aces = suit === 'aces', top = aces ? ORANGE : USCRED, pants = aces ? ORANGE : JEANS, shoe = aces ? hexc('#2a2a2c') : SHOE;
  const fl = pose === 'float';
  // torso (loose sweatshirt) with ribbed waistband, hood bunched behind the neck
  loft(mbBody, [[0.02, 0.15, 0.105], [0.06, 0.155, 0.11], [0.14, 0.15, 0.105], [0.26, 0.165, 0.112], [0.37, 0.178, 0.118], [0.45, 0.18, 0.108], [0.5, 0.15, 0.09], [0.535, 0.09, 0.07], [0.55, 0.06, 0.055]],
    (i, j, p, n) => V3.mul(top, 0.88 + 0.12 * Math.max(n[2], 0) + 0.04 * Math.sin(p[2] * 60)), 40);
  loft(mbBody, [[0.0, 0.153, 0.108], [0.05, 0.158, 0.113]], V3.mul(top, 0.78), 40);
  if (!aces) { mbBody.ellip([0, -0.085, 0.53], [0.12, 0.05, 0.045], V3.mul(top, 0.82), 20, 10); mbBody.ellip([0, 0.098, 0.15], [0.1, 0.02, 0.05], V3.mul(top, 0.84), 16, 8);
    for (const sx of [-1, 1]) capsule(mbBody, [sx * 0.03, 0.09, 0.52], [sx * 0.035, 0.112, 0.38], 0.005, 0.005, hexc('#f2f2f2'), 6); }       // hoodie drawstrings
  else { mbBody.lathe([0, 0, 0.535], [0, 0, 1], [[0, 0.105], [0.035, 0.11], [0.05, 0.095]], hexc('#8d8f94'), 24);                   // helmet neck ring
    mbBody.box([0.05, 0.1, 0.36], [0.12, 0.118, 0.4], hexc('#ffffff')); }
  mbBody.lathe([0, 0, 0.53], [0, 0, 1], [[0, 0.046], [0.08, 0.043]], SKIN, 16);                                                    // neck
  // head and face
  mbBody.ellip([0, 0.006, 0.697], [0.088, 0.096, 0.112], (i, j, p, n) => (n[1] > 0.55 && Math.abs(p[0]) > 0.035 && p[2] < 0.687 && p[2] > 0.657 ? V3.lerp(SKIN, hexc('#f4b6a8'), 0.45) : SKIN), 32, 24,
    (q) => 1 - 0.1 * smooth(0.0, -0.9, q[2]) * (1 - Math.abs(q[1])));
  mbBody.ellip([0, 0.097, 0.676], [0.009, 0.01, 0.013], SKIN2, 10, 8);                                                            // nose
  for (const sx of [-1, 1]) {
    const ex = sx * 0.035;
    mbBody.ellip([ex, 0.083, 0.705], [0.02, 0.01, 0.0135], hexc('#fbfbfb'), 16, 10);                                              // eye white
    mbBody.ellip([ex, 0.0905, 0.704], [0.0115, 0.004, 0.0118], hexc('#6a4428'), 14, 10);                                         // hazel-brown iris
    mbBody.ellip([ex, 0.0935, 0.704], [0.0055, 0.002, 0.0058], hexc('#0b0807'), 10, 8);                                          // pupil
    mbBody.ellip([ex + 0.004, 0.095, 0.709], [0.0022, 0.0012, 0.0022], hexc('#ffffff'), 6, 4);                                   // catch-light
    mbBody.ellip([ex, 0.085, 0.718], [0.022, 0.009, 0.0035], hexc('#2b1a12'), 14, 6);                                            // lash line
    mbBody.ellip([ex + sx * 0.002, 0.084, 0.736], [0.021, 0.008, 0.0035], HAIR, 12, 6);                                         // brow
    mbBody.ellip([sx * 0.087, 0.0, 0.690], [0.011, 0.02, 0.026], SKIN2, 8, 6);                                                     // ear
  }
  for (let k = 0; k <= 6; k++) { const u = (k / 6 - 0.5) * 2, x = u * 0.021, z = 0.643 + 0.006 * u * u; mbBody.ellip([x, 0.091 - 0.004 * u * u, z], [0.0055, 0.004, 0.0035], hexc('#c4646a'), 8, 6); } // smile
  // hair: straight, medium brown, worn down past the shoulders, side-swept fringe
  mbHair.ellip([0, -0.006, 0.708], [0.096, 0.104, 0.12], (i, j) => V3.mul(HAIR, 0.9 + 0.12 * Math.sin(j * 2.3)), 34, 22,
    (q) => (q[1] > 0.25 && q[2] < 0.42 ? 0.78 : (q[1] > 0.6 && q[2] < 0.6 ? 0.86 : 1.0)));
  mbHair.ellip([0.022, 0.068, 0.762], [0.07, 0.04, 0.03], HAIR2, 18, 10, null, [[Math.cos(0.25), 0, -Math.sin(0.25)], [0, 1, 0], [Math.sin(0.25), 0, Math.cos(0.25)]]);
  hairSheet(mbHair, 160, 380, 0.712, fl ? 0.26 : 0.36, fl ? 0.08 : 0.05, true);
  // arms (sleeves, ribbed cuffs, hands) and legs (jeans, sneakers), posed
  const A = fl ? [[0.31, 0.08, 0.37], [0.36, 0.22, 0.46]] : [[0.22, 0.09, 0.28], [0.13, 0.27, 0.17]];
  for (const sx of [-1, 1]) {
    const sh = [sx * 0.175, 0, 0.465], el = [sx * A[0][0], A[0][1], A[0][2]], ha = [sx * A[1][0], A[1][1], A[1][2]];
    mbBody.ellip(sh, [0.062, 0.058, 0.058], top, 16, 12);
    capsule(mbBody, sh, el, 0.056, 0.05, top); capsule(mbBody, el, ha, 0.05, 0.044, top);
    const dh = V3.norm(V3.sub(ha, el));
    capsule(mbBody, V3.sub(ha, V3.mul(dh, 0.015)), V3.add(ha, V3.mul(dh, 0.01)), 0.046, 0.046, V3.mul(top, 0.8), 14);
    mbBody.ellip(V3.add(ha, V3.mul(dh, 0.05)), [0.028, 0.035, 0.045], aces ? hexc('#ececea') : SKIN, 12, 10, null,
      [V3.norm(V3.cross(dh, [0, 0, 1])), V3.norm(V3.cross(V3.norm(V3.cross(dh, [0, 0, 1])), dh)), dh]);
  }
  const Lg = fl ? [[0.11, 0.2, -0.25], [0.09, 0.08, -0.53], [-0.1, 0.1, -0.29], [-0.11, -0.02, -0.57]] : [[0.1, 0.42, 0.03], [0.1, 0.46, -0.37], [-0.1, 0.42, 0.03], [-0.1, 0.46, -0.37]];
  for (let k = 0; k < 2; k++) {
    const hp = [k ? -0.085 : 0.085, 0, 0.03], kn = Lg[k * 2], ft = Lg[k * 2 + 1];
    capsule(mbBody, hp, kn, 0.074, 0.062, pants); capsule(mbBody, kn, ft, 0.062, 0.05, pants);
    mbBody.ellip(V3.add(ft, [0, 0.045, -0.035]), [0.048, 0.11, 0.045], (i, j, p, n) => n[2] < -0.5 ? V3.mul(shoe, 0.7) : shoe, 16, 10);
  }
  mbBody.ellip([0, 0, 0.03], [0.158, 0.112, 0.09], pants, 20, 12);
}
function buildChestLogo(mb) { mb.quad([0.08, 0.1155, 0.375], [-0.16, 0, 0], [0, 0.0, 0.066], [1, 1, 1]); }                     // USC logo on the chest
function buildShoulderPatch(mb) { mb.quad([-0.19, 0.035, 0.42], [-0.005, 0.07, 0], [0, 0, 0.029], [1, 1, 1]); }

function buildJunie(mb, mbFur, floatPose) {
  // Junie: mini goldendoodle with a curly auburn (red-brown) coat, long shaggy ears, black nose, pink tongue.
  // Sitting on the ground (as in her photo); legs splayed and ears floating when weightless.
  const C1 = hexc('#8a3c1a'), C2 = hexc('#ad5c2c'), C3 = hexc('#64290f'), C4 = hexc('#c47338');
  const tone = (k) => { const r = rnd(k * 1.37 + 0.11); return r > 0.82 ? C4 : r > 0.5 ? C2 : r > 0.12 ? C1 : C3; };
  const base = (i, j) => V3.mul(rnd(i * 31 + j * 7) > 0.5 ? C1 : C3, 0.7 + 0.12 * rnd(i * 13 + j * 3));   // under-coat, darker so gaps read as shadow
  const curls = (o, r, n, seed, scale, skip, B) => {
    for (let k = 0; k < n; k++) {
      const u = rnd(seed + k * 3.1) * 2 - 1, an = rnd(seed + k * 7.7) * 6.283, sq = Math.sqrt(1 - u * u);
      const q = [sq * Math.cos(an), sq * Math.sin(an), u];
      if (skip && skip(q)) continue;
      let l = [q[0] * r[0] * 0.98, q[1] * r[1] * 0.98, q[2] * r[2] * 0.98];
      if (B) l = V3.add(V3.add(V3.mul(B[0], l[0]), V3.mul(B[1], l[1])), V3.mul(B[2], l[2]));
      const rr = (0.0065 + 0.006 * rnd(seed + k)) * (scale || 1), p = V3.add(o, l);
      mbFur.ellip(p, [rr, rr * (0.8 + 0.4 * rnd(k)), rr], V3.mul(tone(seed + k * 5), 0.95 + 0.1 * rnd(k)), 6, 4);
    }
  };
  const F = floatPose;
  // haunches + body (sitting upright like the photo)
  const hO = [0, -0.07, 0.12], hR = [0.13, 0.13, 0.11];
  mbFur.ellip(hO, hR, base, 24, 16); curls(hO, hR, 700, 11);
  const bO = [0, 0.03, 0.27], bR = [0.105, 0.11, 0.165];
  mbFur.ellip(bO, bR, base, 24, 18); curls(bO, bR, 760, 23);
  // head: round and fluffy, shaggy fringe over the eyes, fuller muzzle
  const hd = [0, 0.13, 0.47], hdR = [0.1, 0.095, 0.095];
  mbFur.ellip(hd, hdR, base, 24, 18); curls(hd, hdR, 330, 47, 1.0, (q) => q[1] > 0.55 && q[2] < 0.35 && q[2] > -0.6);
  const top = [0, 0.15, 0.545], topR = [0.085, 0.075, 0.045];
  mbFur.ellip(top, topR, base, 18, 12); curls(top, topR, 150, 133, 1.05);
  for (let k = 0; k < 14; k++) {                                                     // fringe tufts hanging over the eyes
    const x = (k / 13 - 0.5) * 0.15; mbFur.ellip([x, 0.2 + 0.01 * Math.cos(x * 20), 0.515 - 0.012 * Math.abs(Math.sin(k * 1.7))], [0.017, 0.012, 0.024], V3.mul(tone(k * 9), 0.95), 8, 6);
  }
  const mz = [0, 0.215, 0.425], mzR = [0.058, 0.06, 0.05];
  mbFur.ellip(mz, mzR, (i, j) => V3.mul(tone(i * 5 + j), 1.05), 18, 12);
  curls(mz, mzR, 90, 91, 0.75, (q) => q[1] > 0.75 && q[2] > -0.2);
  // ears: long, curly, hanging beside the face (lifted outward when weightless)
  for (const sx of [-1, 1]) {
    const tilt = F ? 0.95 : 0.15, c = Math.cos(tilt), s2 = Math.sin(tilt);
    const B = [[c, 0, sx * s2], [0, 1, 0], [-sx * s2, 0, c]];
    const eo = V3.add([sx * 0.098, 0.13, 0.49], V3.mul(B[2], -0.085));
    mbFur.ellip(eo, [0.036, 0.042, 0.1], base, 14, 12, null, B); curls(eo, [0.036, 0.042, 0.1], 300, 200 + sx * 17, 0.95, null, B);
    // eyes peeking out from the fringe, a little shine
    mb.ellip([sx * 0.04, 0.205, 0.478], [0.014, 0.01, 0.0135], hexc('#0d0907'), 12, 8);
    mb.ellip([sx * 0.04 + 0.004, 0.214, 0.484], [0.004, 0.0025, 0.004], hexc('#ffffff'), 6, 4);
    // front legs and paws, hind feet
    const ft = F ? [sx * 0.1, 0.2, 0.08] : [sx * 0.055, 0.12, 0.02];
    capsule(mbFur, [sx * 0.055, 0.08, 0.24], ft, 0.04, 0.038, base); curls(V3.lerp([sx * 0.055, 0.08, 0.24], ft, 0.5), [0.042, 0.042, 0.11], 220, 300 + sx * 11, 0.85);
    mbFur.ellip(ft, [0.038, 0.05, 0.026], base, 10, 8); curls(ft, [0.038, 0.05, 0.026], 60, 350 + sx, 0.7);
    const hf = F ? [sx * 0.12, -0.2, 0.02] : [sx * 0.11, 0.05, 0.025];
    mbFur.ellip(hf, [0.042, 0.075, 0.03], base, 12, 8); curls(hf, [0.042, 0.075, 0.03], 100, 380 + sx * 3, 0.75);
  }
  mb.ellip([0, 0.272, 0.44], [0.024, 0.018, 0.018], hexc('#141010'), 14, 10);          // big black nose
  mb.ellip([0, 0.283, 0.446], [0.006, 0.003, 0.004], hexc('#5a5555'), 6, 4);
  mb.ellip([0, 0.255, 0.392], [0.02, 0.014, 0.019], hexc('#e27a90'), 12, 8);           // pink tongue out
  mb.ellip([0, 0.258, 0.405], [0.026, 0.01, 0.006], hexc('#3a1a12'), 10, 6);           // mouth
  // fluffy tail
  const tl = F ? [[0, -0.18, 0.15], [0, -0.3, 0.2], [0, -0.38, 0.28]] : [[0, -0.18, 0.08], [0, -0.3, 0.05], [0, -0.38, 0.07]];
  for (let k = 0; k < 2; k++) capsule(mbFur, tl[k], tl[k + 1], 0.034, 0.03, base);
  curls(V3.lerp(tl[0], tl[2], 0.5), [0.06, 0.12, 0.06], 240, 400, 0.9);
  mb.lathe([0, 0.085, 0.36], [0, 0.45, 0.6], [[0, 0.075], [0.026, 0.075]], USCRED, 20);   // red collar
}

// ---------------------------------------------------------------------------------- HPFTP cut-away
// One stage of a centrifugal pump: inlet eye, impeller (spins), vaned diffuser ring, volute/casing (half).
function buildPump(mbStat, mbRot, mbCase, d) {
  const r1 = 0.30, r2 = r1 * Math.sqrt(Math.max(1.05, d.AR)), z = 0;   // diffuser inlet / exit radius from the player's area ratio
  // impeller: hub disc + 8 backswept blades
  mbRot.lathe([0, 0, -0.06], [0, 0, 1], [[0, 0.06], [0.004, r1 * 0.98], [0.02, r1 * 0.98], [0.024, 0.06]], hexc('#b8bcc4'), 48);
  for (let k = 0; k < 8; k++) {
    const pts = []; for (let s = 0; s <= 6; s++) { const r = 0.06 + (r1 * 0.96 - 0.06) * s / 6, a = k / 8 * 6.283 + s * 0.12; pts.push([r * Math.cos(a), r * Math.sin(a)]); }
    for (let s = 0; s < 6; s++) mbRot.beam([pts[s][0], pts[s][1], 0.0], [pts[s + 1][0], pts[s + 1][1], 0.0], 0.012, hexc('#d0d4da'));
  }
  mbRot.lathe([0, 0, -0.3], [0, 0, 1], [[0, 0.04], [0.6, 0.04]], hexc('#9aa6b2'), 16);                // shaft
  // vaned diffuser: wedge-shaped passages that widen by the player's angle
  const nv = 11, th = d.theta * Math.PI / 180;
  for (let k = 0; k < nv; k++) {
    const a0 = k / nv * 6.283;
    const pts = [[r1 * 1.04, a0], [r2, a0 + 0.22 + th * 0.4]].map(([r, a]) => [r * Math.cos(a), r * Math.sin(a), 0]);
    mbStat.slab([V3.add(pts[0], [0, 0, 0]), pts[1], V3.add(pts[1], [0.012 * Math.cos(a0), 0.012 * Math.sin(a0), 0]), V3.add(pts[0], [0.01 * Math.cos(a0 + 1.5), 0.01 * Math.sin(a0 + 1.5), 0])],
      [0, 0, 1], 0.05, hexc('#4fb3c8'), hexc('#3b8fa0'), hexc('#5cc6db'));
  }
  // half casing (shroud) as translucent glass, and the volute ring
  mbCase.lathe([0, 0, -0.04], [0, 0, 1], [[0, r2 * 1.25], [0.08, r2 * 1.25]], hexc('#9fb4c8'), 48);
  mbCase.lathe([0, 0, -0.2], [0, 0, 1], [[0, 0.14], [0.16, 0.14], [0.16, 0.06]], hexc('#9fb4c8'), 32);
  mbStat.lathe([0, 0, 0.026], [0, 0, 1], [[0, r2 * 1.02], [0.006, r2 * 1.02]], hexc('#33363c'), 48);
  return { r1, r2 };
}
