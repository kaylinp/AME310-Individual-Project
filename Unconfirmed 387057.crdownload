// ===== MISSION ENDEAVOUR: the game layer (runs on top of the 3-D scene) ===============================
// Flow per stage: the real flight plays and slows into a HOLD; a briefing card (with an animated visual) and
// Mission Control's questions appear over the moving scene; answer them (and approve the design in stages 1 and 6);
// press GO and watch the event happen; the next stage starts automatically.
(function () {
  const G = GAME, SIM = window.SIM, root = document.getElementById('game');
  if (!SIM || !root) return;
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; };
  const fmt = (x, d) => (Math.abs(x) >= 1000 ? x.toLocaleString(undefined, { maximumFractionDigits: d === undefined ? 0 : d }) : x.toFixed(d === undefined ? 2 : d));
  const store = { get(k, d) { try { const v = localStorage.getItem('me_' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('me_' + k, JSON.stringify(v)); } catch (e) { /* no storage here: fine */ } } };

  // ------------------------------------------------------------------ diffuser model (same equations as diffuser_model.py)
  const SH = G.shapes;
  function sepOf(shape, th) {
    const s = SH[shape], st = (th > s.onset ? 1 : 0) + (th > s.full ? 1 : 0);
    return { st, fac: s.k * Math.max(0.2, 1 - 0.05 * Math.max(0, th - s.onset)), risk: clamp((th - 0.6 * s.onset) / (s.full - 0.6 * s.onset), 0, 1) };
  }
  function halfSizes(shape, D1, D2) { if (SH[shape].c === 4) { const a1 = Math.sqrt(Math.PI) * D1 / 2; return [a1 / 2, a1 / 2 * D2 / D1]; } return [D1 / 2, D2 / 2]; }
  function lengthOf(shape, D1, D2, th) { let h1 = D1 / 2, h2 = D2 / 2; if (SH[shape].c === 4) { h1 *= Math.sqrt(Math.PI) / 2; h2 *= Math.sqrt(Math.PI) / 2; } return (h2 - h1) / Math.tan(th * Math.PI / 180); }
  function wallR(s, x) {
    const [R1, R2] = halfSizes(s.shape, s.D1, s.D2), xi = clamp(x / s.L, 0, 1), inside = x >= 0 && x <= s.L ? 1 : 0;
    if (s.shape === 'curved') { const cpi = 1 - Math.pow(R1 / R2, 4), b = 1 - cpi * xi; return [R1 * Math.pow(b, -0.25), R1 * 0.25 * cpi / s.L * Math.pow(b, -1.25) * inside]; }
    return [R1 + (R2 - R1) * xi, (R2 - R1) / s.L * inside];
  }
  function profileAt(s, x, e) {      // flow_field.py: velocity across the duct at axial position x, e in [-1, 1]
    const sh = SH[s.shape], [, R2] = halfSizes(s.shape, s.D1, s.D2), [R, dR] = wallR(s, x);
    const xi = clamp(x / s.L, 0, 1), rho = s.rho1 + (s.rho2 - s.rho1) * xi;
    const sev = clamp((s.theta - sh.onset) / (sh.full - sh.onset), 0, 1), Rs = wallR(s, s.xSep)[0];
    let Rj = Rs + (R - Rs) * (1 - 0.7 * sev); Rj = Rj + (R2 - Rj) * clamp((x - s.L) / (2 * s.D2), 0, 1); if (x <= s.xSep) Rj = R;
    const Vm = s.mdot / (rho * sh.c * (Rj * Rj - 0.5 / Math.PI * sev * (R * R - Rj * Rj)));
    const r = e * R, a = Math.abs(r) / Rj;
    let u = a <= 1 ? Vm / 0.817 * Math.pow(Math.max(0, 1 - a), 1 / 7) : -0.25 * sev * Vm * Math.sin(Math.PI * (Math.abs(r) - Rj) / Math.max(R - Rj, 1e-12));
    return { u, v: u * e * dR, r, R, Rj };
  }
  function dmodel(inp) {
    const s = Object.assign({}, inp), air = inp.fluid === 'air', cp = 1.004, cv = 0.717, Rg = cp - cv, k = cp / cv;
    s.A1 = Math.PI * s.D1 * s.D1 / 4; s.A2 = Math.PI * s.D2 * s.D2 / 4; s.AR = s.A2 / s.A1; s.L = lengthOf(s.shape, s.D1, s.D2, s.theta);
    s.rho1 = air ? s.P1 / (Rg * s.T1) : G.fluids[inp.fluid].rho; s.mdot = s.rho1 * s.A1 * s.V1;
    const sp = sepOf(s.shape, s.theta); s.sep = sp.st; s.risk = sp.risk; s.etaEff = s.eta * sp.fac; s.onset = SH[s.shape].onset;
    s.xSep = s.L * Math.min(1, Math.max(0.1, Math.pow(s.onset / s.theta, 2)));
    const qd = 0.5 * s.rho1 * s.V1 * s.V1 / 1000;
    const gas = (V) => { const dKE = (s.V1 * s.V1 - V * V) / 2000, T2 = s.T1 + dKE / cp, T2s = s.T1 + s.etaEff * dKE / cp, P2 = s.P1 * Math.pow(T2s / s.T1, k / (k - 1)), r2 = P2 / (Rg * T2); return { A: s.mdot / (r2 * V), T2, P2, r2 }; };
    if (air) {
      let lo = 1e-3 * s.V1, hi = s.V1, flo = gas(lo).A - s.A2, fhi = gas(hi).A - s.A2;
      s.ok = flo * fhi < 0;
      for (let i = 0; i < 90 && s.ok; i++) { const m = 0.5 * (lo + hi), fm = gas(m).A - s.A2; if (fm * flo > 0) { lo = m; flo = fm; } else { hi = m; } }
      s.V2 = 0.5 * (lo + hi); const g = gas(s.V2); s.T2 = g.T2; s.P2 = g.P2; s.rho2 = g.r2;
      const P0 = (P, T, V) => P * Math.pow(1 + V * V / (2000 * cp * T), k / (k - 1)); s.P01 = P0(s.P1, s.T1, s.V1); s.P02 = P0(s.P2, s.T2, s.V2);
    } else {
      const f = G.fluids[inp.fluid]; s.ok = true; s.V2 = s.V1 / s.AR; s.rho2 = f.rho;
      const dKE = (s.V1 * s.V1 - s.V2 * s.V2) / 2000; s.P2 = s.P1 + f.rho * s.etaEff * dKE; s.T2 = s.T1 + (1 - s.etaEff) * dKE / f.c;
      s.P01 = s.P1 + f.rho * s.V1 * s.V1 / 2000; s.P02 = s.P2 + f.rho * s.V2 * s.V2 / 2000;
    }
    s.Cp = (s.P2 - s.P1) / qd; s.KEin = s.mdot * s.V1 * s.V1 / 2000; s.KElost = s.mdot * (1 - s.etaEff) * (s.V1 * s.V1 - s.V2 * s.V2) / 2000;
    s.lossP = (s.P01 - s.P02) / qd; s.velRed = 1 - s.V2 / s.V1; s.lossE = s.KElost / s.KEin;
    // outlet uniformity from the exit profile (as in diffuser_model.py)
    const n = 401; let A = 0, ub = 0, dev = 0; const us = [], rs = [];
    for (let i = 0; i < n; i++) { const e = i / (n - 1), q = profileAt(s, s.L, e); us.push(q.u); rs.push(q.r); }
    const trap = (f) => { let t = 0; for (let i = 1; i < n; i++) t += 0.5 * (f(i) + f(i - 1)) * (rs[i] - rs[i - 1]); return t; };
    A = Math.PI * rs[n - 1] * rs[n - 1]; ub = trap((i) => us[i] * 2 * Math.PI * rs[i]) / A; dev = trap((i) => Math.abs(us[i] - ub) * 2 * Math.PI * rs[i]);
    s.uniform = 1 - dev / (2 * A * ub);
    return s;
  }
  function rate(s, std) {
    const st = (v, t, up) => (!isFinite(v) ? 2 : up ? (v >= t ? 0 : v >= 0.9 * t ? 1 : 2) : (v <= t ? 0 : v <= 1.1 * t ? 1 : 2));
    const R = [
      ['Velocity reduction', (100 * s.velRed).toFixed(0) + ' %', '≥ ' + std.velRed + ' %', st(100 * s.velRed, std.velRed, true)],
      ['Pressure recovery Cp', s.Cp.toFixed(3), '≥ ' + std.Cp.toFixed(2), st(s.Cp, std.Cp, true)],
      ['Efficiency', (100 * s.etaEff).toFixed(0) + ' %', '≥ ' + std.eta + ' %', st(100 * s.etaEff, std.eta, true)],
      ['Total-pressure loss', (100 * s.lossP).toFixed(1) + ' %', '≤ ' + std.lossP + ' %', st(100 * s.lossP, std.lossP, false)],
      ['Energy loss', (100 * s.lossE).toFixed(1) + ' %', '≤ ' + std.lossE + ' %', st(100 * s.lossE, std.lossE, false)],
      ['Outlet uniformity', s.uniform.toFixed(2), '≥ ' + std.uniform.toFixed(2), st(s.uniform, std.uniform, true)],
      ['Length', s.L.toFixed(3) + ' m', '≤ ' + std.L + ' m', st(s.L, std.L, false)],
      ['Flow state', ['ATTACHED', 'STARTING TO SEPARATE', 'SEPARATED'][s.sep], '≤ ' + s.onset + '° wall angle', s.sep],
    ];
    return { R, n: R.filter((r) => r[3] === 0).length };
  }

  // ------------------------------------------------------------------ small canvas helpers for the visuals
  function turbo(x) {
    x = clamp(x, 0, 1);
    const c = [0.13572138 + x * (4.6153926 + x * (-42.66032258 + x * (132.13108234 + x * (-152.94239396 + x * 59.28637943)))),
      0.09140261 + x * (2.19418839 + x * (4.84296658 + x * (-14.18503333 + x * (4.27729857 + x * 2.82956604)))),
      0.1066733 + x * (12.64194608 + x * (-60.58204836 + x * (110.36276771 + x * (-89.90310912 + x * 27.34824973))))];
    return 'rgb(' + c.map((v) => Math.round(clamp(v, 0, 1) * 255)).join(',') + ')';
  }
  function txt(c, s, x, y, col, size, al, bold) { c.fillStyle = col || '#dfe7f5'; c.font = (bold ? '700 ' : '500 ') + (size || 11) + 'px Archivo, Inter, Arial, sans-serif'; c.textAlign = al || 'left'; c.fillText(s, x, y); }
  function chartFrame(c, w, h, xl, yl) {
    c.strokeStyle = 'rgba(255,255,255,0.18)'; c.lineWidth = 1; c.beginPath(); c.moveTo(40, 12); c.lineTo(40, h - 26); c.lineTo(w - 10, h - 26); c.stroke();
    txt(c, xl, (w + 30) / 2, h - 8, '#9fb0cc', 10, 'center'); c.save(); c.translate(11, (h - 14) / 2); c.rotate(-Math.PI / 2); txt(c, yl, 0, 0, '#9fb0cc', 10, 'center'); c.restore();
  }
  const ATM = G.atm;
  function atmAt(z) { const i = clamp(z / ATM.dz, 0, ATM.P.length - 1.001), k = Math.floor(i), f = i - k; const P = Math.exp(Math.log(ATM.P[k] + 1e-12) * (1 - f) + Math.log(ATM.P[k + 1] + 1e-12) * f), T = ATM.T[k] * (1 - f) + ATM.T[k + 1] * f; return { P, T, rho: P / (0.287 * T) }; }

  // A side view of a diffuser with particles coloured by speed, the velocity profile at the exit and any backflow
  function drawDiffuser(c, w, h, s, t, opts) {
    opts = opts || {};
    const L = Math.max(s.L, 1e-6), [R1, R2] = halfSizes(s.shape, s.D1, s.D2), pre = 0.3 * L, post = 0.45 * L;
    const sx = (w - 40) / (L + pre + post), sy = Math.min(sx, (h * 0.36) / R2), cx = 20 + pre * sx, cy = h * 0.5;
    const X = (x) => cx + x * sx, Y = (r) => cy - r * sy;
    // walls
    c.fillStyle = 'rgba(69,196,201,0.07)'; c.beginPath();
    const N = 40; c.moveTo(X(-pre), Y(R1));
    for (let i = 0; i <= N; i++) { const x = i / N * L; c.lineTo(X(x), Y(wallR(s, x)[0])); }
    c.lineTo(X(L + post), Y(R2)); c.lineTo(X(L + post), Y(-R2));
    for (let i = N; i >= 0; i--) { const x = i / N * L; c.lineTo(X(x), Y(-wallR(s, x)[0])); }
    c.lineTo(X(-pre), Y(-R1)); c.closePath(); c.fill();
    c.strokeStyle = s.sep ? '#ff6b8a' : '#7fe3ea'; c.lineWidth = 2.5;
    for (const sg of [1, -1]) { c.beginPath(); c.moveTo(X(-pre), Y(sg * R1)); for (let i = 0; i <= N; i++) { const x = i / N * L; c.lineTo(X(x), Y(sg * wallR(s, x)[0])); } c.lineTo(X(L + post), Y(sg * R2)); c.stroke(); }
    // particles
    const np = 150;
    for (let k = 0; k < np; k++) {
      const e = (rnd(k) * 2 - 1) * 0.96, spd = 0.12 + 0.05 * rnd(k * 3);
      let ph = (rnd(k * 7) + t * spd) % 1; const x = -pre + ph * (L + pre + post);
      const q = profileAt(s, x, e), v = q.u;
      if (v < 0) { const xb = Math.min(L + post, Math.max(s.xSep, x)); c.fillStyle = '#ff4fd8'; c.beginPath(); c.arc(X(xb - ((t * 0.15 + rnd(k)) % 0.25) * L), Y(q.r), 2.4, 0, 7); c.fill(); continue; }
      c.fillStyle = turbo(clamp(v / (s.V1 * 1.2), 0, 1)); c.beginPath(); c.arc(X(x), Y(q.r), 2.2, 0, 7); c.fill();
    }
    // exit velocity profile (white arrows), separation mark
    c.strokeStyle = 'rgba(255,255,255,0.85)'; c.lineWidth = 1.2;
    const xe = X(L), umax = s.V1 * 1.25;
    for (let i = -5; i <= 5; i++) { const e = i / 5.5, q = profileAt(s, L, e), len = q.u / umax * (post * sx * 0.9);
      c.beginPath(); c.moveTo(xe, Y(q.r)); c.lineTo(xe + len, Y(q.r)); c.stroke(); if (Math.abs(len) > 3) { c.beginPath(); c.moveTo(xe + len, Y(q.r)); c.lineTo(xe + len - Math.sign(len) * 4, Y(q.r) - 3); c.lineTo(xe + len - Math.sign(len) * 4, Y(q.r) + 3); c.fill(); } }
    if (s.sep) { const xs = X(s.xSep); txt(c, '✕ flow separates', xs, Y(wallR(s, s.xSep)[0]) - 6, '#ff6b8a', 11, 'center', true); }
    txt(c, 'V₁ ' + s.V1.toFixed(s.V1 < 50 ? 1 : 0) + ' m/s', X(-pre) + 2, h - 8, '#ffb37a', 11, 'left', true);
    txt(c, 'V₂ ' + s.V2.toFixed(s.V2 < 50 ? 1 : 0) + ' m/s', w - 6, h - 8, '#7fb2ff', 11, 'right', true);
    if (opts.dp) txt(c, 'pressure rises ↑ ' + opts.dp, w / 2, 14, '#F0A946', 11, 'center', true);
  }

  // ------------------------------------------------------------------ the animated visual for each briefing
  const VIS = {
    brief(c, w, h, t) {
      // nozzle (left) vs diffuser (right): dots speed up / slow down, pressure gauges
      const duct = (x0, wide, title, col) => {
        const L = w * 0.4, y = h * 0.5, r0 = wide ? 16 : 34, r1 = wide ? 34 : 16;
        c.strokeStyle = col; c.lineWidth = 3;
        for (const sg of [1, -1]) { c.beginPath(); c.moveTo(x0, y - sg * r0); c.lineTo(x0 + L, y - sg * r1); c.stroke(); }
        for (let k = 0; k < 26; k++) {
          const ph = (rnd(k + (wide ? 50 : 0)) + t * 0.25) % 1, x = ph, r = r0 + (r1 - r0) * x, v = (r0 / r) * (r0 / r);
          const xx = x0 + L * ((rnd(k * 3) + t * 0.18 * (wide ? 1.6 - x : 0.6 + x)) % 1), rr = r0 + (r1 - r0) * ((xx - x0) / L), vv = Math.pow(r0 / rr, 2);
          c.fillStyle = turbo(clamp(vv / (wide ? 1 : 4.6), 0, 1)); c.beginPath(); c.arc(xx, y + (rnd(k * 9) * 2 - 1) * rr * 0.8, 2.6, 0, 7); c.fill();
        }
        txt(c, title, x0 + L / 2, 18, col, 13, 'center', true);
        txt(c, wide ? 'wider → slower → pressure ↑' : 'narrower → faster → pressure ↓', x0 + L / 2, h - 10, '#c6d2e6', 11, 'center');
      };
      duct(w * 0.05, false, 'NOZZLE (engine bell)', '#45C4C9'); duct(w * 0.55, true, 'DIFFUSER (pumps, vents)', '#F0A946');
    },
    mes(c, w, h, t) {
      // top view of one pump stage: spinning impeller, vaned diffuser, LH2 particles, pressure gauge
      const cx = w * 0.36, cy = h * 0.53, r1 = h * 0.2, r2 = h * 0.42;
      c.strokeStyle = 'rgba(255,255,255,0.2)'; c.beginPath(); c.arc(cx, cy, r2 * 1.08, 0, 7); c.stroke();
      for (let k = 0; k < 11; k++) { const a = k / 11 * 6.283; c.strokeStyle = '#45C4C9'; c.lineWidth = 3; c.beginPath(); c.moveTo(cx + Math.cos(a) * r1 * 1.05, cy + Math.sin(a) * r1 * 1.05); c.lineTo(cx + Math.cos(a + 0.35) * r2, cy + Math.sin(a + 0.35) * r2); c.stroke(); }
      const sp = t * 6; c.fillStyle = '#c9ced8'; c.beginPath(); c.arc(cx, cy, r1, 0, 7); c.fill();
      for (let k = 0; k < 8; k++) { const a = k / 8 * 6.283 + sp; c.strokeStyle = '#7d8696'; c.lineWidth = 3; c.beginPath(); c.moveTo(cx + Math.cos(a) * r1 * 0.25, cy + Math.sin(a) * r1 * 0.25); c.quadraticCurveTo(cx + Math.cos(a + 0.3) * r1 * 0.7, cy + Math.sin(a + 0.3) * r1 * 0.7, cx + Math.cos(a + 0.7) * r1 * 0.98, cy + Math.sin(a + 0.7) * r1 * 0.98); c.stroke(); }
      for (let k = 0; k < 120; k++) {
        const ph = (rnd(k) + t * 0.35) % 1, a0 = rnd(k * 3) * 6.283; let r, a, v;
        if (ph < 0.45) { const s = ph / 0.45; r = r1 * (0.25 + 0.75 * s); a = a0 + sp * 0.9 + s * 2; v = 0.3 + 0.7 * s; } else { const s = (ph - 0.45) / 0.55; r = r1 + (r2 - r1) * s; a = a0 + 2 + s * 0.5; v = Math.pow(r1 / r, 2); }
        c.fillStyle = turbo(v); c.beginPath(); c.arc(cx + Math.cos(a) * r, cy + Math.sin(a) * r, 2.2, 0, 7); c.fill();
      }
      // gauges: speed falls, pressure rises across the diffuser
      const gx = w * 0.72, gw = w * 0.22;
      txt(c, 'In the diffuser:', gx, 22, '#fff', 12, 'left', true);
      const bar = (y, lab, f, col) => { txt(c, lab, gx, y - 4, '#c6d2e6', 11); c.fillStyle = 'rgba(255,255,255,0.12)'; c.fillRect(gx, y, gw, 10); c.fillStyle = col; c.fillRect(gx, y, gw * f, 10); };
      const pulse = 0.5 + 0.5 * Math.sin(t * 1.2);
      bar(54, 'speed  (kinetic energy)', 1 - 0.6 * pulse, '#ff8a5c'); bar(92, 'pressure  P', 0.35 + 0.6 * pulse, '#F0A946');
      txt(c, 'impeller adds speed →', 10, h - 10, '#ffb37a', 11); txt(c, 'diffuser trades it for pressure', gx - 30, h - 10, '#7fe3ea', 11);
    },
    maxq(c, w, h, t, st) {
      // dynamic pressure q = ½ρV² with V near the real Max Q speed: density falls with altitude, q peaks
      chartFrame(c, w, h, 'altitude (km)', 'q (kPa)');
      const xm = (z) => 40 + z / 40 * (w - 52), ym = (q) => h - 26 - q / 45 * (h - 40);
      const speed = (z) => 455 * clamp(z / 11.3, 0.25, 1.6);         // a simple climb profile that reaches 455 m/s near 11 km
      c.strokeStyle = '#F0A946'; c.lineWidth = 2.5; c.beginPath();
      for (let i = 0; i <= 80; i++) { const z = i / 2, q = 0.5 * atmAt(z).rho * Math.pow(speed(z), 2) / 1000; i ? c.lineTo(xm(z), ym(q)) : c.moveTo(xm(z), ym(q)); } c.stroke();
      c.setLineDash([4, 4]); c.strokeStyle = 'rgba(255,255,255,0.4)'; c.beginPath(); c.moveTo(xm(11.3), 12); c.lineTo(xm(11.3), h - 26); c.stroke(); c.setLineDash([]);
      txt(c, 'Max Q · 11.3 km · 36.1 kPa (754 psf)', xm(11.3) + 6, 24, '#ffd24a', 11, 'left', true);
      const z = st ? st.z : 0, q = 0.5 * atmAt(z).rho * Math.pow(speed(z), 2) / 1000;
      c.fillStyle = '#fff'; c.beginPath(); c.arc(xm(Math.min(z, 40)), ym(q), 5 + Math.sin(t * 5), 0, 7); c.fill();
      txt(c, 'you: ' + z.toFixed(1) + ' km', xm(Math.min(z, 40)) + 8, ym(q) - 6, '#fff', 11, 'left', true);
      for (let k = 0; k < 4; k++) { const x = 52 + k * 14 + ((t * 40) % 14); c.fillStyle = 'rgba(127,227,234,0.7)'; c.fillRect(x, h - 42, 6, 2); }
      txt(c, 'q = ½ρV²: thinner air, faster ship', w - 12, h - 34, '#c6d2e6', 11, 'right');
    },
    srb(c, w, h, t, st) {
      // outside pressure (log) vs altitude, cabin pressure line, the hull load
      chartFrame(c, w, h, 'altitude (km)', 'pressure (kPa, log)');
      const xm = (z) => 40 + z / 120 * (w - 52), ym = (P) => 12 + (Math.log10(101.3) - Math.log10(Math.max(P, 1e-6))) / 7.4 * (h - 40);
      c.strokeStyle = '#45C4C9'; c.lineWidth = 2.5; c.beginPath();
      for (let i = 0; i <= 120; i++) { const P = atmAt(i).P; i ? c.lineTo(xm(i), ym(P)) : c.moveTo(xm(i), ym(P)); } c.stroke();
      c.strokeStyle = '#F0A946'; c.setLineDash([6, 4]); c.beginPath(); c.moveTo(40, ym(101.3)); c.lineTo(w - 10, ym(101.3)); c.stroke(); c.setLineDash([]);
      txt(c, 'cabin 101.3 kPa', w - 12, ym(101.3) + 14, '#F0A946', 11, 'right', true);
      c.strokeStyle = 'rgba(255,255,255,0.4)'; c.setLineDash([4, 4]); c.beginPath(); c.moveTo(xm(45.1), 12); c.lineTo(xm(45.1), h - 26); c.stroke(); c.setLineDash([]);
      txt(c, 'SRB sep 45 km · 0.15 kPa', xm(45.1) + 5, h - 34, '#ffd24a', 11, 'left', true);
      const z = st ? st.z : 0, P = atmAt(z).P, x = xm(Math.min(z, 120)), y = ym(P);
      c.strokeStyle = '#ff6b8a'; c.lineWidth = 2; c.beginPath(); c.moveTo(x, ym(101.3)); c.lineTo(x, y); c.stroke();
      c.fillStyle = '#fff'; c.beginPath(); c.arc(x, y, 5 + Math.sin(t * 5), 0, 7); c.fill();
      txt(c, 'Δp ' + (101.3 - P).toFixed(1) + ' kPa', x + 8, (y + ym(101.3)) / 2, '#ff9fb4', 11, 'left', true);
    },
    steam(c, w, h, t, st, ui) {
      // where is the state? saturation line from Table B.1.2 with the three waters of the launch
      chartFrame(c, w, h, 'pressure (kPa, log)', 'temperature (°C)');
      const B = G.b12, xm = (P) => 40 + (Math.log10(P) - 0) / 4.5 * (w - 52), ym = (T) => h - 26 - T / 420 * (h - 40);
      c.fillStyle = 'rgba(240,130,80,0.12)'; c.beginPath(); c.moveTo(40, 12); B.forEach((r) => c.lineTo(xm(r[0]), ym(r[1]))); c.lineTo(w - 10, 12); c.closePath(); c.fill();
      c.strokeStyle = '#45C4C9'; c.lineWidth = 2.5; c.beginPath(); B.forEach((r, i) => (i ? c.lineTo(xm(r[0]), ym(r[1])) : c.moveTo(xm(r[0]), ym(r[1])))); c.stroke();
      txt(c, 'SUPERHEATED VAPOR', 60, 30, '#ff9f6b', 11, 'left', true); txt(c, 'COMPRESSED LIQUID', w - 14, h - 34, '#7fb2ff', 11, 'right', true);
      const pts = [[101.3, 25, 'pad water', '#7fb2ff'], [101.3, 99.9, 'steam cloud', '#ffffff'], [20640, 420, 'chamber: 3,300 °C ↑', '#ff9f6b']];
      pts.forEach(([P, T, n, col], k) => { const x = xm(P), y = ym(T) + (k === 2 ? 4 : 0); c.fillStyle = col; c.beginPath(); c.arc(x, y, 5 + (k === 2 ? Math.sin(t * 4) : 0), 0, 7); c.fill(); txt(c, n, x + (k === 2 ? -8 : 8), y + (k === 1 ? -6 : 4), col, 11, k === 2 ? 'right' : 'left', true); });
      if (ui && ui.pick) { const [P, T] = ui.pick, x = xm(P), y = ym(Math.min(T, 420)); c.strokeStyle = '#ffd24a'; c.lineWidth = 2; c.beginPath(); c.arc(x, y, 7, 0, 7); c.stroke(); txt(c, ui.pickTxt, x, y - 12, '#ffd24a', 11, 'center', true); }
      else txt(c, 'tap the chart to test any state', (w + 40) / 2, h - 34, '#9fb0cc', 11, 'center');
    },
    meco(c, w, h, t, st) {
      // propellant drained from the tank (synced to the flight) + energy per kilogram vs boiling water
      const used = clamp((st ? st.t : 0) / 509, 0, 1);
      c.fillStyle = 'rgba(255,255,255,0.08)'; c.fillRect(20, 20, 60, h - 50); c.fillStyle = '#c0662a'; c.fillRect(20, 20 + (h - 50) * used, 60, (h - 50) * (1 - used));
      txt(c, 'External tank', 50, h - 14, '#ffc18f', 11, 'center', true); txt(c, (735 * (1 - used)).toFixed(0) + ' t left', 50, 14, '#fff', 11, 'center', true);
      const flow = (t * 120) % 40;
      for (let k = 0; k < 6; k++) { c.fillStyle = '#7fe3ea'; c.fillRect(88 + ((flow + k * 40) % 120), h * 0.55, 10, 4); }
      txt(c, 'ṁ ≈ 1,445 kg/s', 150, h * 0.55 - 8, '#7fe3ea', 11, 'center', true);
      const bx = w * 0.5, bw = w * 0.44;
      txt(c, 'Energy per kilogram', bx, 26, '#fff', 12, 'left', true);
      const k = 0.5 + 0.5 * Math.sin(t * 0.8);
      c.fillStyle = '#7fb2ff'; c.fillRect(bx, 44, bw / 12, 16); txt(c, 'boil water 2,571 kJ', bx, 76, '#c6d2e6', 11);
      c.fillStyle = '#F0A946'; c.fillRect(bx, 92, bw * (0.15 + 0.85 * k), 16); txt(c, 'orbit speed: ½V² ≈ 31,000 kJ (×12)', bx, 124, '#c6d2e6', 11);
    },
    orbit(c, w, h, t, st, ui) { if (ui && ui.cab) drawDiffuser(c, w, h, ui.cab, t, { dp: ((ui.cab.P2 - ui.cab.P1) * 1000).toFixed(0) + ' Pa' }); },
  };

  // ------------------------------------------------------------------ stages: how the flight plays around each one
  const STG = {
    brief: { setup() { SIM.setMode('ascent'); SIM.setCam('pad'); SIM.setT(-540); SIM.setHold('T−09:00 HOLD'); }, go: 'GO for launch: resume the countdown',
      play(done) { SIM.setHold(null); SIM.setT(-44); SIM.setCam('engines'); SIM.playTo(-36, 1, done); } },
    mes: { setup() { SIM.setMode('ascent'); SIM.setCam('engines'); if (SIM.t() < -44 || SIM.t() > -32) SIM.setT(-40); SIM.playTo(-31.5, 0.3, () => SIM.setHold('T−00:31 HOLD')); }, design: 'pump',
      go: 'GO for main engine start', play(done) { SIM.setHold(null); SIM.setMode('ascent'); SIM.setCam('engines'); SIM.playTo(5, 1, () => { SIM.setCam('full'); done(); }); } },
    maxq: { setup() { SIM.setMode('ascent'); SIM.setCam('full'); if (SIM.t() < 0) SIM.setT(5); SIM.playTo(57, 0.42); }, go: 'GO at throttle up',
      play(done) { SIM.playTo(100, 1.6, done); } },
    srb: { setup() { SIM.setMode('ascent'); SIM.setCam('full'); if (SIM.t() < 100) SIM.setT(100); SIM.playTo(121.2, 0.3); }, go: 'GO for SRB separation',
      play(done) { SIM.playTo(150, 1.0, done); } },
    steam: { setup() { SIM.setMode('ascent'); SIM.setCam('full'); if (SIM.t() < 150) SIM.setT(150); SIM.playTo(262, 1.2); }, go: 'GO: press to MECO',
      play(done) { SIM.playTo(480, 9, done); } },
    meco: { setup() { SIM.setMode('ascent'); SIM.setCam('full'); if (SIM.t() < 480) SIM.setT(480); SIM.playTo(523, 0.35); }, go: 'GO for external tank separation',
      play(done) { SIM.playTo(566, 1.0, done); } },
    orbit: { setup() { SIM.setMode('cabin'); SIM.setCabin(true); }, design: 'cab', go: 'Mission complete: welcome to orbit', play(done) { done(); } },
  };

  // ------------------------------------------------------------------ state
  const ids = G.stages.map((s) => s.id);
  let lvl = store.get('lvl', null), si = 0, phase = 'title', qi = 0, score = 0, streak = 0, best = store.get('best', 0);
  const tries = {}, solved = {}, approved = {};
  const ui = { pick: null, pickTxt: '', cab: null, pump: null };
  const dz = { pump: { shape: 'conical', AR: 1.6, th: 12.0 }, cab: { shape: 'conical', AR: 1.8, th: 10.0 } };

  // ------------------------------------------------------------------ DOM
  root.innerHTML = '';
  const top = el('div', 'g-top'); root.appendChild(top);
  const brief = el('div', 'g-card g-brief'); root.appendChild(brief);
  const mc = el('div', 'g-card g-mc'); root.appendChild(mc);
  const center = el('div', 'g-center'); root.appendChild(center);
  const toast = el('div', 'g-toast'); root.appendChild(toast);
  const visC = el('canvas', 'g-vis'); visC.width = 680; visC.height = 300;
  const dC = el('canvas', 'g-dvis'); dC.width = 680; dC.height = 230;
  visC.addEventListener('click', (e) => {
    if (cur().id !== 'steam') return;
    const r = visC.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * visC.width, y = (e.clientY - r.top) / r.height * visC.height;
    const P = Math.pow(10, (x - 40) / (visC.width - 52) * 4.5), T = (visC.height - 26 - y) / (visC.height - 40) * 420;
    if (P < 0.7 || T < 0) return;
    ui.pick = [P, T]; const Ts = tsat(P); ui.pickTxt = (P > 22089 ? 'above critical P' : T > Ts + 0.25 ? 'superheated vapor' : T < Ts - 0.25 ? 'compressed liquid' : 'saturated mixture') + ` (${fmt(P, 0)} kPa, ${T.toFixed(0)} °C)`;
  });
  function tsat(P) { const B = G.b12, lp = Math.log(clamp(P, B[0][0], B[B.length - 1][0])); for (let i = 1; i < B.length; i++) { if (lp <= Math.log(B[i][0])) { const f = (lp - Math.log(B[i - 1][0])) / (Math.log(B[i][0]) - Math.log(B[i - 1][0])); return B[i - 1][1] + f * (B[i][1] - B[i - 1][1]); } } return B[B.length - 1][1]; }
  const cur = () => G.stages[si];
  function say(html, cls) { toast.innerHTML = html; toast.className = 'g-toast show ' + (cls || ''); clearTimeout(say.t); say.t = setTimeout(() => { toast.className = 'g-toast'; }, 2600); }
  function points(n, why) { score += n; if (score > best) { best = score; store.set('best', best); } say(`<b>+${n}</b> ${why || ''} 🐾`, 'good'); drawTop(); }

  function drawTop() {
    const pips = G.stages.map((s, i) => `<span class="pip ${i < si ? 'done' : i === si && phase !== 'title' ? 'cur' : ''}" title="${s.title}"></span>`).join('');
    top.innerHTML = `<div class="g-brand">MISSION <b>ENDEAVOUR</b></div>
      <div class="g-pips">${pips}</div>
      <div class="g-score"><span>★ ${score.toLocaleString()}</span>${streak > 1 ? `<span class="str">🔥 ${streak}</span>` : ''}${lvl !== null ? `<span class="lv">${G.levels[lvl]}</span>` : ''}</div>
      <div class="g-btns"><button id="gb-lab" title="Labels on/off">🏷</button><button id="gb-cam" title="Back to the cinematic camera">🎥</button>
      <button id="gb-crew" title="Crew cam: Kaylin and Junie">👩‍🚀</button><button id="gb-hide" title="Hide / show the cards to see the whole scene">👁</button></div>`;
    top.querySelector('#gb-lab').onclick = () => SIM.labels(!SIM.labelsOn());
    top.querySelector('#gb-cam').onclick = () => SIM.resetCam();
    top.querySelector('#gb-crew').onclick = () => { if (cur().id === 'orbit') return; if (SIM.mode() === 'cabin') { SIM.setMode(cur().id === 'mes' && designOpen ? 'pump' : 'ascent'); } else { SIM.setCabin(false); SIM.setMode('cabin'); } };
    top.querySelector('#gb-hide').onclick = () => root.classList.toggle('peek');
  }

  // ------------------------------------------------------------------ title and end screens
  function titleScreen() {
    phase = 'title'; drawTop(); brief.style.display = 'none'; mc.style.display = 'none';
    SIM.setMode('ascent'); SIM.setCam('pad'); SIM.setT(-540); SIM.setHold('T−09:00 HOLD'); SIM.hud(false);
    center.innerHTML = `<div class="g-title">
      <div class="k">AME 310 · ENGINEERING THERMODYNAMICS I · STS-134 · 16 MAY 2011</div>
      <h1>Mission <span>Endeavour</span></h1>
      <p>Fly Space Shuttle Endeavour's last launch from Pad 39A to orbit. At every hold, Mission Control needs a <b>GO</b> from you:
      learn the physics, answer the poll, design the diffusers that keep the engines fed and the cabin breathable.</p>
      <div class="crew"><div class="cm"><span class="av">KP</span><div><b>${G.crew.name}</b><small>Mission Specialist · Diffuser Engineer</small></div></div>
      <div class="cm"><span class="av dog">🐾</span><div><b>${G.crew.dog}</b><small>Mini goldendoodle · Morale Officer</small></div></div></div>
      <div class="lv">${G.levels.map((L, i) => `<button class="lvb ${lvl === i ? 'on' : ''}" data-l="${i}"><b>${L}</b><small>${G.levelInfo[i]}</small></button>`).join('')}</div>
      <div class="go-row"><button class="big" id="g-start">🚀 Start the mission</button><button class="ghost" id="g-watch">🎬 Just watch the launch</button></div>
      ${best ? `<div class="best">Best score on this device: ${best.toLocaleString()}</div>` : ''}</div>`;
    center.className = 'g-center show';
    center.querySelectorAll('.lvb').forEach((b) => b.onclick = () => { lvl = +b.dataset.l; store.set('lvl', lvl); center.querySelectorAll('.lvb').forEach((q) => q.classList.toggle('on', q === b)); });
    center.querySelector('#g-start').onclick = () => { if (lvl === null) { lvl = 0; } store.set('lvl', lvl); center.className = 'g-center'; SIM.hud(true); score = 0; streak = 0; startStage(0); };
    center.querySelector('#g-watch').onclick = () => watchAll();
  }
  function watchAll() {
    center.className = 'g-center'; brief.style.display = 'none'; mc.style.display = 'none'; SIM.hud(true); phase = 'watch';
    SIM.setMode('ascent'); SIM.setHold(null); SIM.setT(-17); SIM.setCam('full'); SIM.playTo(566, 2.4, () => setTimeout(titleScreen, 2500));
    const skip = el('button', 'g-skip', '✕ Back to the menu'); root.appendChild(skip); skip.onclick = () => { skip.remove(); titleScreen(); };
    say('Sit back: the real STS-134 timeline, from engine start to tank separation.', '');
  }
  function certificate() {
    phase = 'done'; drawTop(); brief.style.display = 'none'; mc.style.display = 'none';
    const max = 100 * 3 * G.stages.length + 300;
    center.innerHTML = `<div class="g-cert"><div class="k">MISSION ACCOMPLISHED</div><h2>STS-134 · Mission Endeavour</h2>
      <p>Mission Specialist <b>${G.crew.name}</b> and Morale Officer <b>${G.crew.dog}</b> flew Endeavour from Pad 39A to orbit, designed a turbopump
      diffuser and the cabin-air vent, and earned a GO at every hold.</p>
      <div class="sc">Score <b>${score.toLocaleString()}</b> / ${max.toLocaleString()} · ${G.levels[lvl]}</div>
      <div class="go-row"><button class="big" id="g-again">Fly again</button><button class="ghost" id="g-watch2">🎬 Watch the whole ascent</button></div>
      <small>No dog ever flew on the Space Shuttle; Junie is an honorary crew member of this game.</small></div>`;
    center.className = 'g-center show cert';
    confetti();
    center.querySelector('#g-again').onclick = titleScreen;
    center.querySelector('#g-watch2').onclick = watchAll;
  }
  function confetti() {
    const cv = el('canvas', 'g-confetti'); root.appendChild(cv); const c = cv.getContext('2d'); cv.width = root.clientWidth; cv.height = root.clientHeight;
    const P = Array.from({ length: 160 }, (_, i) => ({ x: Math.random() * cv.width, y: -Math.random() * cv.height, v: 1.5 + Math.random() * 2.5, r: Math.random() * 6.28, c: ['#990000', '#FFCC00', '#45C4C9', '#ffffff', '#F0A946'][i % 5] }));
    let n = 0; (function f() { c.clearRect(0, 0, cv.width, cv.height); P.forEach((p) => { p.y += p.v; p.x += Math.sin(p.y * 0.02 + p.r) * 0.8; p.r += 0.05; c.save(); c.translate(p.x, p.y); c.rotate(p.r); c.fillStyle = p.c; c.fillRect(-4, -2, 8, 4); c.restore(); }); if (++n < 420) requestAnimationFrame(f); else cv.remove(); })();
  }

  // ------------------------------------------------------------------ a stage
  let designOpen = false;
  function startStage(i) {
    si = i; qi = 0; phase = 'brief'; designOpen = false; const s = cur();
    drawTop(); STG[s.id].setup();
    // briefing card
    brief.style.display = 'flex'; brief.classList.remove('min');
    brief.innerHTML = `<div class="h"><span class="n">STAGE ${s.n} · ${s.when}</span><button class="mini" title="Minimise">–</button></div>
      <h3>${s.title}</h3><div class="ev">${s.event}</div>`;
    brief.appendChild(visC);
    const body = el('div', 'body', G.learn[s.id][lvl]); brief.appendChild(body);
    renderMath(body);
    brief.querySelector('.mini').onclick = () => brief.classList.toggle('min');
    brief.querySelector('.h').onclick = (e) => { if (brief.classList.contains('min')) brief.classList.remove('min'); };
    mc.style.display = 'block';
    if (STG[s.id].design && !approved[STG[s.id].design]) showDesign(STG[s.id].design); else showQuestion();
    say(`<b>Stage ${s.n}:</b> ${s.title}`, 'info');
  }
  function renderMath(node) {
    node.querySelectorAll('.tex').forEach((d) => { if (window.katex) { try { katex.render(d.dataset.tex, d, { displayMode: true, throwOnError: false }); } catch (e) { d.textContent = d.dataset.tex; } } else d.textContent = d.dataset.tex; });
  }
  function pipsHTML(n, k) { let s = ''; for (let i = 0; i < n; i++) s += `<span class="qp ${i < k ? 'ok' : i === k ? 'cur' : ''}"></span>`; return s; }

  function showQuestion() {
    const s = cur(), Q = G.quiz[s.id][lvl];
    if (qi >= Q.length) return readyForGo();
    phase = 'quiz';
    const q = Q[qi], qid = `${s.id}.${lvl}.${qi}`;
    mc.innerHTML = `<div class="h"><span class="n">MISSION CONTROL · GO / NO-GO POLL</span><span class="qps">${pipsHTML(Q.length, qi)}</span></div>
      <div class="q"><span class="qn">Q${qi + 1}</span> ${q.q}</div><div class="ans"></div><div class="fb"></div>`;
    const ans = mc.querySelector('.ans'), fb = mc.querySelector('.fb');
    const check = (ok, chosenBtn) => {
      tries[qid] = (tries[qid] || 0) + 1;
      if (ok) {
        solved[qid] = true; streak++; points(tries[qid] === 1 ? 100 : 40, tries[qid] === 1 ? 'correct!' : 'correct');
        fb.innerHTML = `<div class="ok"><b>GO.</b> ${q.why}</div><button class="next">${qi + 1 < Q.length ? 'Next question →' : 'Report to Flight Director →'}</button>`;
        ans.querySelectorAll('button,input').forEach((b) => b.disabled = true); if (chosenBtn) chosenBtn.classList.add('right');
        fb.querySelector('.next').onclick = () => { qi++; showQuestion(); };
        mc.classList.add('flash-ok'); setTimeout(() => mc.classList.remove('flash-ok'), 700);
      } else {
        streak = 0; drawTop(); if (chosenBtn) { chosenBtn.classList.add('wrong'); chosenBtn.disabled = true; }
        fb.innerHTML = `<div class="no"><b>NO-GO.</b> ${tries[qid] < 2 ? 'Look at the briefing card and its picture, then try again.' : q.why}</div>`;
        mc.classList.add('shake'); setTimeout(() => mc.classList.remove('shake'), 500);
      }
    };
    if (q.o) q.o.forEach((o, k) => { const b = el('button', 'opt', `<span>${'ABCD'[k]}</span>${o}`); ans.appendChild(b); b.onclick = () => check(k === q.a, b); });
    else {
      const row = el('div', 'num', `<input type="text" inputmode="decimal" placeholder="your answer"><em>${q.unit || ''}</em><button>Check</button>`);
      ans.appendChild(row); const inp = row.querySelector('input');
      const go = () => { const v = parseFloat(String(inp.value).replace(/,/g, '')); if (!isFinite(v)) { fb.innerHTML = '<div class="no">Type a number first.</div>'; return; } check(Math.abs(v - q.num) <= q.tol * Math.max(Math.abs(q.num), 1e-9)); };
      row.querySelector('button').onclick = go; inp.onkeydown = (e) => { if (e.key === 'Enter') go(); }; setTimeout(() => inp.focus(), 50);
    }
  }
  function readyForGo() {
    const s = cur(); phase = 'go';
    mc.innerHTML = `<div class="h"><span class="n">FLIGHT DIRECTOR</span></div><div class="q">All stations report <b>GO</b>.</div>
      <button class="gobtn">🚀 ${STG[s.id].go}</button><div class="hint">The scene will play the real event. Watch closely!</div>`;
    mc.querySelector('.gobtn').onclick = launchEvent;
  }
  function launchEvent() {
    const s = cur(); phase = 'play'; brief.style.display = 'none'; mc.style.display = 'none';
    center.innerHTML = `<div class="g-go">GO!<small>${STG[s.id].go}</small></div>`; center.className = 'g-center show flash';
    setTimeout(() => { center.className = 'g-center'; }, 1400);
    const skip = el('button', 'g-skip', 'Skip ▶▶'); root.appendChild(skip);
    let finished = false;
    const done = () => { if (finished) return; finished = true; skip.remove(); if (si + 1 < G.stages.length) startStage(si + 1); else certificate(); };
    skip.onclick = () => { const nxt = { brief: -31.5, mes: 5, maxq: 100, srb: 150, steam: 480, meco: 566 }[s.id]; if (nxt !== undefined) SIM.setT(nxt); if (s.id === 'mes') SIM.setCam('full'); done(); };
    STG[s.id].play(done);
  }

  // ------------------------------------------------------------------ design tasks (turbopump channel, cabin vent)
  function designState(kind) {
    const D = G.designs[kind], z = dz[kind];
    const s = dmodel(Object.assign({}, D.fix, { shape: z.shape, D2: D.fix.D1 * Math.sqrt(z.AR), theta: z.th }));
    return { s, r: rate(s, D.std) };
  }
  function pushDesignTo3D(kind, s) {
    if (kind === 'cab') { ui.cab = s; SIM.setVent({ D1: s.D1, D2: s.D2, L: s.L, V1: s.V1, V2: s.V2, dP: (s.P2 - s.P1) * 1000, sep: s.sep >= 2, shape: s.shape }); }
    else { ui.pump = s; SIM.setPump({ AR: s.AR, theta: s.theta, sep: s.sep >= 2 }); }
  }
  function showDesign(kind) {
    phase = 'design'; designOpen = true; const D = G.designs[kind], z = dz[kind];
    if (kind === 'pump') SIM.setMode('pump');
    mc.innerHTML = `<div class="h"><span class="n">ENGINEERING TASK</span><span class="qps">8 standards</span></div>
      <div class="q">${D.title}</div><div class="fix">${D.fixed}</div>
      <div class="shp">${Object.keys(G.shapes).map((k) => `<button data-s="${k}" class="${z.shape === k ? 'on' : ''}">${G.shapes[k].name}</button>`).join('')}</div>
      <label>Area ratio A₂/A₁ <b class="vAR"></b><input type="range" min="1.2" max="4" step="0.05" class="sAR"></label>
      <label>Wall half-angle θ <b class="vTH"></b><input type="range" min="2" max="16" step="0.1" class="sTH"></label>`;
    mc.appendChild(dC);
    const res = el('div', 'res'); mc.appendChild(res);
    const lights = el('div', 'lights'); mc.appendChild(lights);
    const act = el('div', 'act'); mc.appendChild(act);
    const sAR = mc.querySelector('.sAR'), sTH = mc.querySelector('.sTH'); sAR.value = z.AR; sTH.value = z.th;
    const upd = () => {
      z.AR = +sAR.value; z.th = +sTH.value;
      mc.querySelector('.vAR').textContent = z.AR.toFixed(2) + ' : 1'; mc.querySelector('.vTH').textContent = z.th.toFixed(1) + '°';
      const { s, r } = designState(kind); pushDesignTo3D(kind, s);
      res.innerHTML = kind === 'pump'
        ? `<span>ΔP <b>${((s.P2 - s.P1) / 1000).toFixed(2)} MPa</b></span><span>V₂ <b>${s.V2.toFixed(0)} m/s</b></span><span>L <b>${s.L.toFixed(3)} m</b></span><span>Cp <b>${s.Cp.toFixed(2)}</b></span>`
        : `<span>breeze <b>${s.V2.toFixed(1)} m/s</b></span><span>ΔP <b>${((s.P2 - s.P1) * 1000).toFixed(0)} Pa</b></span><span>L <b>${s.L.toFixed(2)} m</b></span><span>Cp <b>${s.Cp.toFixed(2)}</b></span>`;
      lights.innerHTML = r.R.map(([n, v, tg, st]) => `<div class="lt s${st}" title="${n}: target ${tg}"><i></i><span>${n}</span><b>${v}</b></div>`).join('');
      const okAll = r.n === 8;
      act.innerHTML = okAll ? `<button class="gobtn small">✅ Submit design to Mission Control</button>`
        : `<div class="hint">${r.n} of 8 standards met. ${s.sep ? `The wall is past the ${G.shapes[s.shape].name.toLowerCase()} limit (${s.onset}°): the flow separates (magenta). ` : ''}Raise the area ratio to slow the flow more; keep the angle small; watch the length.</div>`;
      if (okAll) act.querySelector('button').onclick = () => {
        approved[kind] = true; points(150, 'design approved'); designOpen = false;
        if (kind === 'pump') SIM.setMode('ascent');
        showQuestion();
      };
    };
    sAR.oninput = upd; sTH.oninput = upd;
    mc.querySelectorAll('.shp button').forEach((b) => b.onclick = () => { z.shape = b.dataset.s; mc.querySelectorAll('.shp button').forEach((q) => q.classList.toggle('on', q === b)); upd(); });
    upd();
  }

  // ------------------------------------------------------------------ animation loop for the 2-D visuals
  let t0 = performance.now();
  (function loop(now) {
    const t = (now - t0) / 1000, s = G.stages[si];
    if (brief.style.display !== 'none' && !brief.classList.contains('min')) {
      const c = visC.getContext('2d'); c.clearRect(0, 0, visC.width, visC.height);
      c.save(); c.scale(2, 2);
      const st = SIM.state(); if (s.id === 'orbit' && !ui.cab) ui.cab = designState('cab').s;
      VIS[s.id](c, visC.width / 2, visC.height / 2, t, st, ui); c.restore();
    }
    if (phase === 'design' && mc.contains(dC)) {
      const c = dC.getContext('2d'); c.clearRect(0, 0, dC.width, dC.height); c.save(); c.scale(2, 2);
      const kind = cur().id === 'mes' ? 'pump' : 'cab', s2 = kind === 'pump' ? ui.pump : ui.cab;
      if (s2) drawDiffuser(c, dC.width / 2, dC.height / 2, s2, t, { dp: kind === 'pump' ? ((s2.P2 - s2.P1) / 1000).toFixed(2) + ' MPa' : ((s2.P2 - s2.P1) * 1000).toFixed(0) + ' Pa' });
      c.restore();
    }
    requestAnimationFrame(loop);
  })(t0);

  window.__game = { dmodel, rate, startStage, titleScreen, state: () => ({ si, phase, qi, score, lvl }), setLevel: (l) => { lvl = l; } };
  titleScreen();
})();
