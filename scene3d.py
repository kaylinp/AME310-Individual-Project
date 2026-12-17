"""SCENE 3D - interactive 3-D views of the two applications, showing WHERE the diffuser sits.

html_rocket(s)  liquid-propellant rocket: tanks, turbopumps, the two propellant-feed DIFFUSERS, injector,
                combustion chamber, nozzle and an animated exhaust flame
html_ac(s)      air-conditioning system: A/C unit with spinning fan, supply duct, the DIFFUSER, ceiling outlet, room

This file only DESCRIBES the scene (shapes, colors, flow paths, labels) from the player's design `s`;
scene3d_engine.js draws it with WebGL in the browser (no extra Python packages).
The diffusers use the current shape, area ratio and wall angle (enlarged so they can be seen); the rest of
each scene is a schematic. The glowing particles move with the local speed from the mass balance,
V(x) = V1 * A1 / A(x), and are colored by it, so the flow visibly slows down inside the diffuser.
"""
import json
from pathlib import Path
import numpy as np
from shapes import half_sizes, wall

DIFF, RED = '#45C4C9', '#E5584F'
ENGINE_JS = Path(__file__).with_name('scene3d_engine.js')
LOGO = Path(__file__).with_name('assets') / 'usc_logo.png'          # school logo used as a decal (nose cone, A/C unit)
USC_RED = '#990000'


def _logo():
    import base64
    return {'usc': 'data:image/png;base64,' + base64.b64encode(LOGO.read_bytes()).decode()} if LOGO.exists() else {}


# ------------------------------------------------------------------ helpers
def _r(x):
    """Round numbers (and nested lists) so the scene stays small."""
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_r(v) for v in x]
    return round(float(x), 4)


def lathe(p0, p1, r, color, **k):
    return dict(kind='lathe', p0=_r(p0), p1=_r(p1), r=_r(r), color=color, **k)


def pipe(p0, p1, R, color, n=4, **k):
    return lathe(p0, p1, np.full(n, R), color, **k)


def box(mn, mx, color, **k):
    return dict(kind='box', min=_r(mn), max=_r(mx), color=color, **k)


def sphere(c, R, color, **k):
    t = np.linspace(0, 1, 36)
    return lathe(np.add(c, [0, 0, -R]), np.add(c, [0, 0, R]), 2 * R * np.sqrt(t * (1 - t)), color, **k)


def capsule(p0, p1, R, color, cap=0.3, **k):
    t = np.linspace(0, 1, 60)
    e = np.clip(np.minimum(t, 1 - t) / cap, 0, 1)
    return lathe(p0, p1, R * np.sqrt(1 - (1 - e) ** 2), color, **k)


def ring(c, d, R, h, color='#D7DEE8', sq=False):
    """Short metal band (flange) of radius R and height h centered at c along direction d."""
    c, d = np.asarray(c, float), np.asarray(d, float) / np.linalg.norm(d)
    return pipe(c - d * h / 2, c + d * h / 2, R, color, metal=0.9, sq=sq)


def label(pos, text, dx=60, dy=-40, color='#E6ECF3', big=False):
    return dict(pos=_r(pos), text=f'<b>{text}</b>' if big else text, dx=dx, dy=dy, color=color, big=big)


def flow(path, radius, speed, count, size, **k):
    return dict(path=_r(path), radius=_r(radius), speed=_r(speed), count=int(count), size=size, **k)


def diffuser_parts(s, p0, d, R1d, Lmin, Lmax, n=18):
    """The player's diffuser: meshes (glass + glow + flanges) and flow stations along it."""
    R1, R2 = half_sizes(s)
    Ld = float(np.clip(R1d * s.L / R1, Lmin, Lmax))                      # true length / radius ratio, clipped
    xs = np.linspace(0, s.L, 40)
    R = wall(s, xs)[0] / R1 * R1d
    d = np.asarray(d, float) / np.linalg.norm(d)
    p0 = np.asarray(p0, float)
    p1 = p0 + Ld * d
    sq = getattr(s, 'shape', 'conical') == 'rectangular'
    meshes = [lathe(p0, p1, R, DIFF, sq=sq, opacity=0.34, glass=1.0, metal=0.6, emissive=DIFF, emi=0.32, pulse=True),
              lathe(p0, p1, R * 1.45, DIFF, sq=sq, opacity=0.07, additive=True, emissive=DIFF, emi=0.3, pulse=True),
              ring(p0, d, R[0] * 1.18, 0.05 * Ld + 0.02, sq=sq), ring(p1, d, R[-1] * 1.12, 0.05 * Ld + 0.02, sq=sq)]
    xi = np.linspace(0, 1, n)
    st = [p0 + d * Ld * x for x in xi]
    Rst = np.interp(xi, xs / s.L, R)
    vst = s.V1 * (R1d / Rst) ** 2                                         # V = V1 A1 / A (mass balance)
    return meshes, st, Rst, vst, p1, R[-1], Ld, d


def backflow(s, st, Rst, back_dir_up=True):
    """Red particles creeping backward along the walls when the design separates."""
    if s.sep < 1:
        return []
    k = len(st) // 3
    path, rad = st[::-1][: len(st) - k], Rst[::-1][: len(st) - k]          # exit -> toward the inlet
    return [flow(path, rad, np.full(len(path), 0.3 * s.V1 * (1 if s.sep == 2 else 0.6)), 160, 0.07,
                 wall=True, back=True)]


def page(scene, title, sub, height):
    """Self-contained HTML page (canvas + overlay) for st.components.v1.html."""
    js = ENGINE_JS.read_text(encoding='utf-8')
    v = scene['vmax']
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:transparent;font-family:Inter,'Segoe UI',Arial,sans-serif;overflow:hidden}}
#wrap{{position:relative;width:100%;height:{height}px;border-radius:14px;overflow:hidden;background:#03050b;
  box-shadow:inset 0 0 0 1px rgba(148,163,184,.18)}}
canvas{{position:absolute;left:0;top:0;display:block}}#gl{{cursor:grab}}#gl:active{{cursor:grabbing}}#over{{pointer-events:none}}
#labels{{position:absolute;inset:0;pointer-events:none}}
.lab{{position:absolute;padding:5px 9px;background:rgba(8,12,22,.82);border:1px solid;border-radius:7px;font-size:12px;
  line-height:1.35;white-space:nowrap;backdrop-filter:blur(4px);color:#E6ECF3}}
.lab.big{{font-size:13.5px;padding:7px 11px;box-shadow:0 0 18px rgba(69,196,201,.35)}}
#title{{position:absolute;left:16px;top:12px;pointer-events:none;max-width:55%}}
#title b{{display:block;color:#fff;font-size:16px;letter-spacing:.2px}}#title span{{color:#94A3B8;font-size:12px}}
#bar{{position:absolute;right:12px;top:12px;display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;max-width:44%}}
.vbtn{{background:rgba(15,22,36,.78);color:#C9D4E2;border:1px solid rgba(148,163,184,.3);border-radius:8px;padding:6px 10px;
  font-size:12px;cursor:pointer;backdrop-filter:blur(4px)}}.vbtn:hover{{border-color:{DIFF}}}
.vbtn.on{{border-color:{DIFF};color:#fff;box-shadow:0 0 12px rgba(69,196,201,.35)}}.vbtn.tog{{opacity:.85}}
#legend{{position:absolute;left:16px;bottom:14px;color:#C9D4E2;font-size:11.5px;pointer-events:none}}
#legend .g{{width:180px;height:9px;border-radius:5px;margin:4px 0 2px;
  background:linear-gradient(90deg,#30123b,#4662d7,#36aaf9,#1ae4b6,#72fe5e,#c8ef34,#faba39,#f66b19,#ca2a04,#7a0403)}}
#legend .t{{display:flex;justify-content:space-between;width:180px}}
#hint{{position:absolute;right:14px;bottom:12px;color:#7d8aa3;font-size:11px;pointer-events:none}}
#nogl{{position:absolute;inset:0;display:none;align-items:center;justify-content:center;color:#C9D4E2}}
.mpanel{{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);text-align:center;padding:10px 18px 12px;
  border-radius:14px;background:rgba(8,12,22,.78);border:1px solid rgba(69,196,201,.55);backdrop-filter:blur(6px);
  box-shadow:0 0 30px rgba(69,196,201,.25)}}
.mpanel.locked{{border-color:rgba(148,163,184,.35);box-shadow:none}}
.mk{{color:#fff;font-weight:800;letter-spacing:2px;font-size:12.5px}}.ms{{color:#94A3B8;font-size:12px;margin:3px 0 8px}}
.dots{{display:flex;gap:6px;justify-content:center}}.dots i{{width:11px;height:11px;border-radius:50%;background:#2a3446;display:block}}
.dots i.on{{background:#66C28E;box-shadow:0 0 8px #66C28E}}
.gobtn{{font:800 15px Inter,Arial,sans-serif;letter-spacing:3px;color:#04121a;padding:11px 30px;border:0;border-radius:12px;cursor:pointer;
  background:linear-gradient(90deg,#45C4C9,#8fe8ff,#45C4C9);background-size:200% 100%;animation:sheen 2.2s linear infinite,glow 1.6s ease-in-out infinite;
  box-shadow:0 0 24px rgba(69,196,201,.7)}}
.gobtn.small{{font-size:12px;padding:8px 16px;letter-spacing:1.5px;margin:12px 6px 0;animation:none}}
.gobtn.ghost{{background:rgba(255,255,255,.08);color:#E6ECF3;box-shadow:none;border:1px solid rgba(148,163,184,.4)}}
@keyframes sheen{{to{{background-position:-200% 0}}}}@keyframes glow{{50%{{box-shadow:0 0 44px rgba(69,196,201,1)}}}}
.bigtxt{{position:absolute;left:0;right:0;top:34%;text-align:center;pointer-events:none}}
.bigtxt span{{display:block;font-weight:900;letter-spacing:6px;text-shadow:0 0 30px rgba(255,150,60,.8)}}
.tminus{{font-size:84px;color:#fff}}.cap{{font-size:16px;color:#FFB070;margin-top:6px}}
.lift{{font-size:64px;color:#FFD08A;animation:pop .6s ease-out}}@keyframes pop{{from{{transform:scale(.6);opacity:0}}}}
.warn{{font-size:30px;color:#FF7A3C;animation:pulse 1s ease-in-out infinite}}.cool{{font-size:28px;color:#8FE3FF;text-shadow:0 0 30px rgba(69,196,201,.9)!important}}
@keyframes pulse{{50%{{opacity:.45}}}}
.hud{{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);text-align:center;color:#E6ECF3;font-size:13px;
  background:rgba(8,12,22,.72);border:1px solid rgba(148,163,184,.3);border-radius:10px;padding:8px 14px;backdrop-filter:blur(5px);
  font-variant-numeric:tabular-nums;white-space:nowrap}}.hud span{{color:#94A3B8;font-size:11.5px}}
.final{{position:absolute;left:50%;top:70%;transform:translate(-50%,-50%);max-width:520px;text-align:center;padding:22px 26px;
  border-radius:16px;background:rgba(6,10,20,.84);border:1px solid rgba(255,208,138,.6);backdrop-filter:blur(8px);
  box-shadow:0 0 60px rgba(255,170,80,.35);animation:pop .7s ease-out;color:#C9D4E2;font-size:13.5px;line-height:1.5}}
.fk{{font-weight:900;letter-spacing:5px;font-size:26px;color:#FFD08A;margin-bottom:8px}}.fk.cool{{color:#8FE3FF}}.fs b{{color:#fff}}
.thermo{{position:absolute;left:18px;top:50%;transform:translateY(-50%);text-align:center;color:#C9D4E2;font-size:11px}}
.thermo .tube{{width:22px;height:190px;margin:6px auto;border-radius:12px;background:rgba(255,255,255,.08);
  border:1px solid rgba(148,163,184,.4);position:relative;overflow:hidden}}
.thermo .fill{{position:absolute;left:0;right:0;bottom:0;height:30%;transition:height .2s}}
.thermo .tv{{font-size:20px;font-weight:800;color:#fff;font-variant-numeric:tabular-nums}}
</style></head><body><div id="wrap"><canvas id="gl"></canvas><canvas id="over"></canvas><div id="labels"></div>
<div id="title"><b>{title}</b><span>{sub}</span></div><div id="bar"></div>
<div id="legend">Flow speed (glowing particles)<div class="g"></div><div class="t"><span>0</span><span>{v:.3g} m/s</span></div></div>
<div id="hint">Drag: rotate · Scroll: zoom · Right-drag: pan · Double-click: reset</div>
<div id="nogl">3-D view needs WebGL, which this browser has turned off.</div></div>
<script>const SCENE={json.dumps(scene)};</script><script>{js}</script></body></html>"""


# ------------------------------------------------------------------ launch site (does not move)
def launch_pad():
    M = []
    GZ, top, hw, hole = -2.7, -1.75, 5.5, 1.5
    M.append(box([-140, -140, GZ - 0.1], [140, 140, GZ], '#121821', metal=0.3, grid=3.0))                # ground
    M.append(box([-hole, -hole, GZ - 0.6], [hole, hole, GZ + 0.01], '#07090d'))                           # flame trench
    for mn, mx in (([-hw, -hw], [hw, -hole]), ([-hw, hole], [hw, hw]), ([-hw, -hole], [-hole, hole]), ([hole, -hole], [hw, hole])):
        M.append(box([mn[0], mn[1], GZ], [mx[0], mx[1], top], '#3A4352', metal=0.6))                    # deck around the hole
    for a in np.arange(4) * np.pi / 2 + np.pi / 4:                                                       # hold-down posts
        x, y = 1.45 * np.cos(a), 1.45 * np.sin(a)
        M.append(box([x - 0.12, y - 0.12, top], [x + 0.12, y + 0.12, 4.95], '#9AA4B5', metal=0.8))
        M.append(box([x - 0.3, y - 0.3, top], [x + 0.3, y + 0.3, top + 0.35], '#5B6477', metal=0.7))
    # Launch tower: 4 posts, rings and braces, red warning lights, two umbilical arms
    tx, w = -4.3, 0.65
    for dx in (-w, w):
        for dy in (-w, w):
            M.append(box([tx + dx - 0.07, dy - 0.07, top], [tx + dx + 0.07, dy + 0.07, 19.5], '#B23A2E', metal=0.6))
    for z in np.arange(top + 1.0, 19.5, 1.35):
        M.append(box([tx - w, -w - 0.05, z], [tx + w, -w + 0.05, z + 0.08], '#C2493B', metal=0.5))
        M.append(box([tx - w, w - 0.05, z], [tx + w, w + 0.05, z + 0.08], '#C2493B', metal=0.5))
        M.append(box([tx - w - 0.05, -w, z], [tx - w + 0.05, w, z + 0.08], '#C2493B', metal=0.5))
        M.append(box([tx + w - 0.05, -w, z], [tx + w + 0.05, w, z + 0.08], '#C2493B', metal=0.5))
        M.append(pipe([tx - w, -w, z], [tx + w, -w, z + 1.3], 0.03, '#C2493B', metal=0.5))
        M.append(pipe([tx - w, w, z + 1.3], [tx + w, w, z], 0.03, '#C2493B', metal=0.5))
    M.append(sphere([tx, 0, 19.75], 0.16, '#FF3B30', emissive='#FF3B30', emi=1.2, pulse=True))
    for z in (11.0, 6.6):
        M.append(box([tx + w, -0.18, z], [-1.22, 0.18, z + 0.3], '#8C96AA', metal=0.7, arm=True))
        M.append(box([-1.3, -0.25, z - 0.05], [-1.2, 0.25, z + 0.35], '#45C4C9', emissive='#45C4C9', emi=0.6, arm=True))
    # Floodlights: lamp + soft light beam toward the rocket
    for x, y in ((13, -9), (-11, -12), (10, 12)):
        M.append(box([x - 0.1, y - 0.1, GZ], [x + 0.1, y + 0.1, 8.0], '#3B4657', metal=0.6))
        M.append(box([x - 0.45, y - 0.25, 8.0], [x + 0.45, y + 0.25, 8.5], '#F4F8FF', emissive='#F4F8FF', emi=1.5))
        d = np.array([-x, -y, 6.0 - 8.2]); L = np.linalg.norm(d)
        M.append(lathe([x, y, 8.2], np.array([x, y, 8.2]) + d * 0.92, np.linspace(0.25, 2.6, 12), '#CFE3FF',
                       opacity=0.05, additive=True, emissive='#CFE3FF', emi=0.25))
    return M


# ------------------------------------------------------------------ rocket
def html_rocket(s, nMet=0, height=680):
    M, F, Lb = [], [], []
    Rb, zb, zt = 1.2, 4.9, 13.0
    # Hull: see-through x-ray body, solid nose cone, metal bands, carbon fins
    M.append(pipe([0, 0, zb], [0, 0, zt], Rb, '#9FB6D8', opacity=0.07, glass=1.0, metal=0.3))
    t = np.linspace(0, 1, 40)
    M.append(lathe([0, 0, zt], [0, 0, zt + 3.4], Rb * np.cos(t * np.pi / 2) ** 0.75, USC_RED, metal=0.35))
    zl = np.linspace(zt + 0.15, zt + 0.95, 12)                                # logo band on the nose cone
    rl = 1.012 * Rb * np.cos((zl - zt) / 3.4 * np.pi / 2) ** 0.75
    for ph in (-0.95, -0.95 + np.pi):                                         # facing the default camera, and behind
        M.append(dict(kind='decal', shape='cone', zs=_r(zl), rs=_r(rl), phi0=ph, phiW=1.62, tex='usc', metal=0.35))
    for z in (zb + 0.1, 9.0, zt - 0.05):
        M.append(ring([0, 0, z], [0, 0, 1], Rb * 1.015, 0.2, '#C9D2DF'))
    for a in np.arange(4) * np.pi / 2 + np.pi / 4:
        c, sn = np.cos(a), np.sin(a)
        pts = [[Rb, zb - 0.6], [Rb, zb + 2.3], [Rb + 1.35, zb - 0.95], [Rb + 1.35, zb - 0.25]]
        M.append(dict(kind='poly', pts=_r([[x * c, x * sn, z] for x, z in (pts[0], pts[2], pts[3], pts[1])]),
                      color='#1E2736', metal=0.5))
    # Propellant tanks (glowing liquid inside a metal skin)
    M.append(capsule([0, 0, 9.2], [0, 0, 12.6], 1.0, '#F0A946', opacity=0.5, glass=0.7, metal=0.5,
                     emissive='#F0A946', emi=0.12))
    M.append(capsule([0, 0, 5.4], [0, 0, 8.8], 0.78, '#7FA8FF', opacity=0.45, glass=0.7, metal=0.5,
                     emissive='#7FA8FF', emi=0.15))
    # Engine: injector dome, chamber, throat and bell nozzle with regenerative-cooling tubes (stripes)
    zn = np.linspace(2.95, -1.6, 140)
    rn = np.where(zn > 2.6, 0.5 * np.sqrt(np.clip(1 - ((zn - 2.6) / 0.35) ** 2, 0, 1)),
         np.where(zn > 1.75, 0.5,
         np.where(zn > 1.3, 0.22 + 0.28 * (np.clip(zn - 1.3, 0, None) / 0.45) ** 1.5,
                  0.22 + 0.83 * (np.clip(1.3 - zn, 0, None) / 2.9) ** 0.65)))
    M.append(lathe([0, 0, 2.95], [0, 0, -1.6], rn, '#C98A52', metal=0.95, stripes=64, seg=96))
    M.append(ring([0, 0, -1.6], [0, 0, 1], 1.06, 0.08, '#E0B88E'))
    M.append(box([-0.18, -0.18, 2.95], [0.18, 0.18, 3.35], '#9AA4B5', metal=0.8))            # gimbal block
    for a in np.arange(4) * np.pi / 2 + np.pi / 4:                                            # thrust-structure struts
        M.append(pipe([0.25 * np.cos(a), 0.25 * np.sin(a), 3.3], [0.75 * np.cos(a), 0.75 * np.sin(a), zb], 0.028,
                      '#AEB6C6', metal=0.9))
    # Exhaust: animated flame (two layers) and fast spark particles
    zf = np.linspace(0, 1, 30)
    M.append(lathe([0, 0, -1.6], [0, 0, -8.6], 1.0 + 1.5 * zf ** 0.8, '#FF8A3D', flame=True, flameLen=7.0))
    M.append(lathe([0, 0, -1.6], [0, 0, -5.4], 0.8 * (1 - zf) ** 0.7 + 0.05, '#FFFFFF', flame=True, flameLen=3.8))
    F.append(flow([[0, 0, -1.5], [0, 0, -8.5]], [0.9, 2.4], [6 * s.V1, 6 * s.V1], 420, 0.16, fire=True, rmax=0.9,
                  ignite=True))
    # Two feed systems (fuel +x, oxidizer -x): tank -> turbopump -> DIFFUSER -> pipe into the injector
    R1d, xs, zin, Lmax = 0.12, 0.95, 2.78, 1.5
    info = None
    for sg, col, name in ((1, '#F0A946', 'fuel'), (-1, '#7FA8FF', 'oxidizer')):
        x = sg * xs
        Ld0 = float(np.clip(R1d * s.L / half_sizes(s)[0], 0.3, Lmax))
        top = zin + Ld0
        meshes, st, Rst, vst, pend, R2d, Ld, d = diffuser_parts(s, [x, 0, top], [0, 0, -1], R1d, 0.3, Lmax)
        M += meshes
        zp = top + 0.42
        M.append(sphere([x, 0, zp], 0.3, '#B5BDCC', metal=0.95))                               # turbopump
        M.append(ring([x, 0, zp], [0, 0, 1], 0.33, 0.08, '#E6ECF3'))
        M.append(pipe([x, 0, zp], [x * 1.75, 0, zp - 0.75], 0.06, '#5B6477', metal=0.8))       # turbine exhaust
        M.append(pipe([x, 0, zp - 0.3], [x, 0, top], R1d, '#C9D4E2', opacity=0.22, glass=0.9, metal=0.6))
        ztank = 9.35 if sg > 0 else 5.45
        M.append(pipe([x, 0, ztank], [x, 0, zp + 0.28], 0.075, col, opacity=0.28, glass=0.9, metal=0.6))
        if sg < 0:
            M.append(pipe([0, 0, 5.45], [x, 0, 5.45], 0.075, col, opacity=0.28, glass=0.9, metal=0.6))
        M.append(sphere([x, 0, zin], R2d, '#C9D4E2', opacity=0.22, glass=0.9, metal=0.6))
        M.append(pipe([x, 0, zin], [sg * 0.38, 0, zin], R2d, '#C9D4E2', opacity=0.22, glass=0.9, metal=0.6))
        M.append(ring([sg * 0.42, 0, zin], [1, 0, 0], R2d * 1.25, 0.05))
        # particle path for this propellant
        path = ([[0, 0, 5.45]] if sg < 0 else []) + [[x, 0, ztank], [x, 0, zp + 0.28], [x, 0, zp], [x, 0, top]] \
            + [list(p) for p in st[1:]] + [[sg * 0.38, 0, zin], [0, 0, 2.55]]
        rad = ([0.06] if sg < 0 else []) + [0.06, 0.06, 0.1, R1d] + list(Rst[1:]) + [R2d, 0.08]
        spd = ([s.V1] if sg < 0 else []) + [s.V1] * 4 + list(vst[1:]) + [s.V2, s.V2]
        F.append(flow(path, rad, spd, 380, 0.065, rmax=0.8, fadeEnd=True))
        F += backflow(s, st, Rst)
        if sg > 0:
            info = (x, top, Ld, zp)
    x, top, Ld, zp = info
    Lb += [label([x + 0.18, 0, top - 0.5 * Ld], f'DIFFUSER (your design)<br>V: {s.V1:.3g} → {s.V2:.3g} m/s, pressure ↑',
                 dx=120, dy=-10, color=DIFF, big=True),
           label([x, 0, zp + 0.3], 'Turbopump', dx=70, dy=-45),
           label([0, 0, 2.0], 'Combustion chamber', dx=-130, dy=30),
           label([0.6, 0, -0.6], 'Nozzle: speeds the hot gas UP<br>(the opposite of a diffuser)', dx=120, dy=40,
                 color='#E0A06A'),
           label([0, 0, 2.9], 'Injector', dx=-100, dy=-55),
           label([0.8, 0, 11.0], 'Fuel tank', dx=90, dy=-20, color='#F0A946'),
           label([0.6, 0, 7.1], 'Oxidizer tank', dx=95, dy=0, color='#8FB2FF'),
           label([0, 0, zt + 2.0], 'Rocket body (see-through)', dx=90, dy=-30)]
    if s.sep >= 1:
        Lb.append(label([-x - 0.1, 0, top - 0.75 * Ld], 'Flow separation:<br>backflow at the walls', dx=-130, dy=10,
                        color=RED))
    for item in M + F + Lb:                                               # everything so far flies with the rocket
        item['rocket'] = True
    M += launch_pad()
    Lb += [label([-4.3, 0.6, 9.0], 'Launch tower', dx=-90, dy=30, color='#94A3B8'),
           label([-3.5, -3.8, -1.75], 'Launch platform', dx=-90, dy=50, color='#94A3B8')]
    views = {'Whole rocket': dict(target=[0, 0, 6.0], dist=31, yaw=-0.95, pitch=0.14),
             'Engine close-up': dict(target=[0, 0, 2.6], dist=8.5, yaw=-0.9, pitch=0.2),
             'Diffuser close-up': dict(target=_r([x, 0, top - 0.5 * Ld]), dist=3.4, yaw=-1.25, pitch=0.18)}
    mission = dict(type='rocket', armed=bool(nMet >= 8), nMet=int(nMet), V1=f'{s.V1:.3g}', V2=f'{s.V2:.3g}',
                   Cp=f'{s.Cp:.3f}', ground=-2.7, nozzle=[0, 0, -1.6], vent=[0.85, 0, 8.4])
    scene = dict(meshes=M, flows=F, labels=Lb, views=views, vmax=s.V1, visSpeed=1.4, space=True, mission=mission,
                 textures=_logo(),
                 bgTop='#0b1734', bgBot='#050712', horizon='#2c3a74', fog='#050a16', fogD=0.006, sky='#40557f',
                 ground='#20160f', rim='#7fb8ff')
    return page(scene, 'Rocket engine: where the propellant-feed diffusers sit',
                'The glowing cyan diffusers use your current shape, area ratio and angle (enlarged). '
                'Particles = propellant, colored by speed.', height)


# ------------------------------------------------------------------ air conditioning
def html_ac(s, nMet=0, height=660):
    M, F, Lb = [], [], []
    W, D, H = 7.0, 6.0, 3.0
    glass = dict(opacity=0.07, glass=0.8, metal=0.3)
    M.append(box([0, -D / 2, -0.08], [W, D / 2, 0], '#1B2330', metal=0.4, grid=0.5))             # floor with grid
    M.append(box([-4.2, -2.2, -0.08], [0, 2.2, 0], '#232B37', metal=0.3))                         # outdoor slab
    M.append(box([0, D / 2, 0], [W, D / 2 + 0.05, H], '#9FB3C8', **glass))
    M.append(box([W, -D / 2, 0], [W + 0.05, D / 2, H], '#9FB3C8', **glass))
    M.append(box([-0.06, -D / 2, 0], [0, D / 2, H + 1.6], '#9FB3C8', opacity=0.1, glass=0.8, metal=0.3))
    M.append(box([0, -D / 2, H], [W, D / 2, H + 0.04], '#C9D4E2', opacity=0.06, glass=0.8))       # ceiling
    # A/C unit: metal cabinet, side louvers, fan guard and spinning blades
    M.append(box([-3.4, -1.0, 2.9], [-1.3, 1.0, 4.5], '#D9DEE6', metal=0.6))
    M.append(dict(kind='decal', shape='quad', o=[-3.25, -1.006, 3.33], ex=[1.8, 0, 0], ey=[0, 0, 0.746], tex='usc',
                  metal=0.3))                                                  # logo on the side of the A/C unit
    for zz in np.linspace(3.05, 4.3, 9):
        M.append(box([-3.42, -0.85, zz], [-3.39, 0.85, zz + 0.06], '#5B6477', metal=0.6))
    for xx, yy in ((-3.3, -0.9), (-3.3, 0.8), (-1.5, -0.9), (-1.5, 0.8)):
        M.append(box([xx, yy, 0], [xx + 0.1, yy + 0.1, 2.9], '#3B4657', metal=0.7))
    cfan = [-2.35, 0, 4.53]
    M.append(ring(cfan, [0, 0, 1], 0.8, 0.08, '#2B3340'))
    for a in np.arange(4) * np.pi / 2:
        c, sn = np.cos(a), np.sin(a)
        pts = [[-2.35 + 0.1 * c, 0.1 * sn, 4.55], [-2.35 + 0.72 * np.cos(a - 0.25), 0.72 * np.sin(a - 0.25), 4.57],
               [-2.35 + 0.72 * np.cos(a + 0.25), 0.72 * np.sin(a + 0.25), 4.53]]
        M.append(dict(kind='poly', pts=_r(pts), color='#AEB6C6', metal=0.8, spin=7.0, spinC=_r(cfan)))
    M.append(sphere(cfan, 0.12, '#8C96AA', metal=0.9))
    # Supply duct (see-through, ribbed) -> DIFFUSER -> outlet box with ceiling grille
    R1d, zd = 0.24, 3.75
    M.append(pipe([-1.3, 0, zd], [0.7, 0, zd], R1d, '#C9D4E2', opacity=0.2, glass=0.9, metal=0.6))
    for xx in np.arange(-1.1, 0.7, 0.35):
        M.append(ring([xx, 0, zd], [1, 0, 0], R1d * 1.06, 0.04, '#AEB6C6'))
    M.append(ring([0, 0, zd], [1, 0, 0], R1d * 1.4, 0.1, '#8C96AA'))                               # wall sleeve
    meshes, st, Rst, vst, pend, R2d, Ld, d = diffuser_parts(s, [0.7, 0, zd], [1, 0, 0], R1d, 0.6, 3.4)
    M += meshes
    xe = 0.7 + Ld
    b = 1.25 * R2d
    cx = xe + b
    M.append(box([xe, -b, H + 0.04], [xe + 2 * b, b, zd + R2d + 0.05], '#B8C2D0', opacity=0.3, glass=0.8, metal=0.6))
    M.append(box([xe - 0.06, -b - 0.06, H - 0.03], [xe + 2 * b + 0.06, b + 0.06, H + 0.04], '#E6ECF3', metal=0.5))
    for g in np.linspace(xe + 0.08, xe + 2 * b - 0.08, 6):
        M.append(box([g - 0.015, -b, H - 0.06], [g + 0.015, b, H - 0.03], '#3B4657'))
    # Furniture and an occupant
    px, py = xe + b + 1.4, 1.3
    M.append(capsule([px, py, 0.05], [px, py, 1.5], 0.2, '#5C6F91', cap=0.25, metal=0.2))
    M.append(sphere([px, py, 1.68], 0.14, '#E0C3A8'))
    M.append(box([4.6, -2.7, 0], [6.6, -1.8, 0.45], '#34425E', metal=0.2))                         # sofa seat
    M.append(box([4.6, -2.95, 0], [6.6, -2.7, 0.9], '#2E3B55', metal=0.2))                         # sofa back
    M.append(box([4.9, -1.4, 0], [6.2, -0.7, 0.38], '#7A5C43', metal=0.3))                         # table
    M.append(pipe([6.5, 2.4, 0], [6.5, 2.4, 0.45], 0.2, '#B87A55'))
    M.append(sphere([6.5, 2.4, 0.85], 0.42, '#3F8F5E'))
    # Air: fast in the duct, slowing in the diffuser, then slow and spreading into the room
    path = [[-1.3, 0, zd], [0.7, 0, zd]] + [list(p) for p in st[1:]] + [[cx, 0, zd], [cx, 0, H + 0.05]]
    rad = [R1d * 0.9, R1d * 0.9] + list(Rst[1:] * 0.9) + [R2d * 0.85, b * 0.8]
    spd = [s.V1, s.V1] + list(vst[1:]) + [s.V2, s.V2]
    F.append(flow(path, rad, spd, 650, 0.085, rmax=0.85, fadeIn=True, ac=True))
    for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
        c, sn = np.cos(a), np.sin(a)
        F.append(flow([[cx, 0, H + 0.02], [cx + 0.45 * c, 0.45 * sn, H - 0.45], [cx + 1.3 * c, 1.3 * sn, 1.4],
                       [cx + 2.0 * c, 2.0 * sn, 0.3]], [0.15, 0.3, 0.55, 0.8],
                      [s.V2, 0.7 * s.V2, 0.45 * s.V2, 0.25 * s.V2], 110, 0.12, fadeEnd=True, fadeIn=True, ac=True))
    for f_ in backflow(s, st, Rst):
        f_['ac'] = True
        F.append(f_)
    M.append(box([-1.28, -0.7, 4.1], [-1.25, 0.7, 4.16], '#45C4C9', emissive='#45C4C9', emi=1.2, power=True))  # power strip
    M.append(box([1.5, D / 2 - 0.02, 0.9], [3.6, D / 2 + 0.03, 2.4], '#FFB347', opacity=0.35, emissive='#FF9A3C', emi=1.4,
                 hot=True))                                                                              # sunny window
    Lb += [label([0.7 + 0.5 * Ld, 0, zd + R2d], f'DIFFUSER (your design)<br>V: {s.V1:.3g} → {s.V2:.3g} m/s, pressure ↑',
                 dx=60, dy=-60, color=DIFF, big=True),
           label([-2.35, -1.0, 3.6], 'A/C unit (fan + cooling coil)', dx=-90, dy=60),
           label([-0.6, 0, zd + R1d], f'Supply duct: fast air ({s.V1:.3g} m/s)', dx=30, dy=110),
           label([cx, -b, H - 0.05], 'Ceiling outlet: slow, quiet air,<br>no drafts', dx=100, dy=60),
           label([px, py, 1.85], 'Occupant', dx=60, dy=-30)]
    if s.sep >= 1:
        Lb.append(label([0.7 + 0.8 * Ld, 0, zd - R2d], 'Flow separation:<br>backflow at the walls', dx=70, dy=80,
                        color=RED))
    views = {'Overview': dict(target=[2.0, 0, 1.7], dist=12.5, yaw=-0.95, pitch=0.42),
             'Diffuser close-up': dict(target=_r([0.7 + 0.5 * Ld, 0, zd]), dist=3.6, yaw=-1.15, pitch=0.25),
             'Inside the room': dict(target=_r([cx + 0.6, 0, 1.4]), dist=6.5, yaw=-2.35, pitch=0.12)}
    mission = dict(type='ac', armed=bool(nMet >= 8), nMet=int(nMet), V1=f'{s.V1:.3g}', V2=f'{s.V2:.3g}',
                   Cp=f'{s.Cp:.3f}', room=[W, D, H], outlet=_r([cx, 0, H]))
    scene = dict(meshes=M, flows=F, labels=Lb, views=views, vmax=s.V1, visSpeed=1.6, space=False, mission=mission,
                 textures=_logo(),
                 bgTop='#1a2435', bgBot='#05070c', fog='#0a0e16', fogD=0.012, sky='#7890bf', ground='#1b1712',
                 rim='#8fc2ff')
    return page(scene, "Air conditioning: where the diffuser sits",
                'The glowing cyan diffuser uses your current shape, area ratio and angle (enlarged). '
                'Particles = air, colored by speed.', height)
