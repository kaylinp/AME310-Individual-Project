"""SHUTTLE 3D - builds the self-contained HTML page for the Mission Endeavour 3-D views.

Three views share one WebGL2 engine (eng_core.js + eng_models.js + eng_main.js, written for this project):
  ascent  the real STS-134 ascent: Launch Complex 39A, the stack, exhaust plumes, smoke, staging, the globe,
          the sky with the Sun, Moon and planets where they really were on 16 May 2011
  cabin   the middeck: Kaylin and Junie, and the player's cabin-air diffuser with its airflow
  pump    cut-away of one stage of the high-pressure fuel turbopump: impeller + vaned diffuser
The Earth uses NASA's Blue Marble / Black Marble images when the browser can load them from the public CDN;
otherwise a simplified Earth is drawn and a note says so.
"""
import base64
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

import ascent
from sky import sky, KSC

HERE = Path(__file__).parent
CDN = ['https://cdn.jsdelivr.net/npm/three-globe@2.31.0/example/img/',
       'https://unpkg.com/three-globe@2.31.0/example/img/']
EVENTS = [(-16, 'Sound-suppression water starts'), (-6.6, 'Main engine start (3 × RS-25)'), (0, 'SRB ignition, LIFTOFF'),
          (11, 'Roll program'), (34, 'Throttle down to 72 %'), (49, 'Throttle up to 104.5 %'), (62, 'Max Q: 754 psf (36 kPa)'),
          (123, 'SRB separation'), (133, 'OMS assist burn'), (234, 'Negative return'), (302, 'Press to ATO'),
          (345, 'Roll to heads-up'), (364, 'Press to MECO'), (460, '3 g limit: engines throttle back'),
          (509, 'MECO: main engine cut-off'), (527, 'External tank separation')]
RATE = dict(brief=1.0, mes=0.6, maxq=1.0, srb=0.8, steam=4.0, meco=1.6, orbit=1.0)


@lru_cache(maxsize=1)
def _engine():
    return '\n'.join((HERE / f).read_text(encoding='utf-8') for f in ('eng_core.js', 'eng_models.js', 'eng_main.js'))


@lru_cache(maxsize=1)
def _logo():
    p = HERE / 'assets' / 'usc_logo.png'
    return 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode() if p.exists() else None


@lru_cache(maxsize=1)
def _atm_table():
    z = np.arange(0, 451, 1.0)
    PT = [ascent.atmosphere(v) for v in z]
    return dict(dz=1.0, P=[float(p) for p, _, _ in PT], T=[float(t) for _, t, _ in PT])


def _page(cfg, height):
    css = """
    *{box-sizing:border-box} html,body{margin:0;height:100%;background:#04060c;font-family:Inter,'Segoe UI',system-ui,sans-serif;color:#e9eefc;overflow:hidden}
    #wrap{position:relative;width:100%;height:%dpx;border-radius:16px;overflow:hidden;background:#04060c}
    #gl,#over{position:absolute;inset:0;display:block} #over{pointer-events:none} #gl{cursor:grab}
    #labels{position:absolute;inset:0;pointer-events:none}
    .lab{position:absolute;white-space:nowrap;font-size:12px;line-height:1.3;padding:5px 9px;border-radius:9px;background:rgba(6,10,22,.72);
         border:1px solid rgba(255,255,255,.28);backdrop-filter:blur(4px);box-shadow:0 4px 18px rgba(0,0,0,.35)}
    .lab b{font-weight:700;color:#fff} .lab span{color:#b9c6ea;font-size:11px}
    .lab.cy{border-color:rgba(0,229,255,.65)} .lab.cy b{color:#7ff3ff} .lab.warm{border-color:rgba(255,160,90,.7)} .lab.warm b{color:#ffc18f}
    .lab.gold{border-color:rgba(255,204,0,.7)} .lab.gold b{color:#ffd24a}
    .hud{position:absolute;top:12px;left:12px;display:grid;grid-template-columns:auto auto;gap:2px 14px;padding:10px 14px;border-radius:12px;
         background:rgba(4,8,20,.66);border:1px solid rgba(255,255,255,.16);font-size:12px;backdrop-filter:blur(6px);min-width:250px}
    .hud .k{color:#9fb0e8} .hud .v{font-family:'JetBrains Mono',ui-monospace,monospace;color:#fff;text-align:right}
    .hud .met{grid-column:1/3;font-family:'Orbitron','JetBrains Mono',monospace;font-size:22px;letter-spacing:1px;color:#fff;margin-bottom:4px}
    .hud .met small{font-size:11px;color:#ffcc00;letter-spacing:2px;display:block}
    .bar{grid-column:1/3;height:6px;border-radius:3px;background:rgba(255,255,255,.12);margin:4px 0 2px;overflow:hidden}
    .bar span{display:block;height:100%;background:linear-gradient(90deg,#3b82f6,#00e5ff);border-radius:3px}
    .bl{grid-column:1/3;font-size:10.5px;color:#9fb0e8}
    #evt{position:absolute;top:14px;left:50%;transform:translate(-50%,-30px);opacity:0;padding:9px 18px;border-radius:999px;
         background:rgba(153,0,0,.85);border:1px solid #ffcc00;font-size:14px;transition:all .5s;white-space:nowrap}
    #evt.show{transform:translate(-50%,0);opacity:1;animation:fade 6s forwards} #evt b{color:#ffcc00;font-family:'JetBrains Mono',monospace;margin-right:8px}
    @keyframes fade{0%,80%{opacity:1}100%{opacity:0}}
    #next{position:absolute;top:58px;left:50%;transform:translateX(-50%);font-size:12px;color:#c9d4f5;text-shadow:0 1px 4px #000}
    .ctl{position:absolute;left:12px;right:12px;bottom:10px;display:flex;gap:8px;align-items:center;padding:8px 10px;border-radius:12px;
         background:rgba(4,8,20,.66);border:1px solid rgba(255,255,255,.16);backdrop-filter:blur(6px)}
    .ctl button{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.25);color:#fff;border-radius:8px;padding:5px 10px;font-size:12px;cursor:pointer}
    .ctl button.on{background:rgba(0,229,255,.22);border-color:#00e5ff} .ctl input{flex:1;accent-color:#ffcc00}
    .tip{position:absolute;right:12px;top:12px;font-size:11px;color:#c9d4f5;background:rgba(4,8,20,.55);padding:6px 10px;border-radius:9px;max-width:240px}
    #texnote{display:none;position:absolute;right:12px;top:52px;font-size:11px;color:#ffd24a;background:rgba(4,8,20,.6);padding:6px 10px;border-radius:9px;max-width:240px}
    #err,#nogl{display:none;position:absolute;inset:auto 12px 60px 12px;color:#ffb3b3;font-size:12px}
    #nogl{inset:0;align-items:center;justify-content:center;font-size:15px;color:#fff}
    """.replace('%dpx', f'{height}px')
    hud = '' if cfg['mode'] != 'ascent' else """
    <div class="hud"><div class="met"><small>STS-134 · ENDEAVOUR · MISSION ELAPSED</small><span id="met">T−00:00</span></div>
      <span class="k">Altitude</span><span class="v"><span id="alt">0</span> · <span id="altft"></span></span>
      <span class="k">Speed (inertial)</span><span class="v" id="vel">0</span>
      <span class="k">Outside air P / T</span><span class="v"><span id="pout"></span> · <span id="tout"></span></span>
      <span class="k">Cabin P · Δp across hull</span><span class="v">101.3 kPa · <span id="dp"></span></span>
      <span class="k">RS-25 throttle</span><span class="v" id="thr"></span>
      <span class="k">SRBs · External tank</span><span class="v"><span id="srbs"></span> · <span id="ets"></span></span>
      <div class="bar"><span id="pbar"></span></div><div class="bl">outside pressure (log scale): sea level → vacuum</div></div>
    <div id="evt"></div><div id="next"></div>"""
    ctl = """
    <div class="ctl"><button id="play" class="asc">❚❚</button><button id="replay" class="asc">↺ Replay</button>
      <button class="spd asc" data-s="0.5">½×</button><button class="spd on asc" data-s="1">1×</button><button class="spd asc" data-s="3">3×</button>
      <input id="scrub" class="asc" type="range"><span style="flex:1" class="cab"></span>
      <button id="camb" class="on">🎥 Cinematic</button><button id="labb" class="on">🏷 Labels</button></div>"""
    if cfg['mode'] != 'ascent':
        ctl = ctl.replace('<input id="scrub" class="asc" type="range">', '<input id="scrub" class="asc" type="range" style="display:none">')
    tip = '<div class="tip">Drag to look around · scroll to zoom · double-click for the cinematic camera</div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
    <div id="wrap"><canvas id="gl"></canvas><canvas id="over"></canvas><div id="labels"></div>{hud}{tip}
    <div id="texnote">Satellite imagery of the Earth could not load here, so a simplified Earth is shown.</div>
    {ctl}<div id="err"></div><div id="nogl">This view needs WebGL2. Try Chrome, Edge, Firefox or Safari 15+.</div></div>
    <script>const SCENE={json.dumps(cfg)};</script><script>{_engine()}</script></body></html>"""


def _base(mode):
    sk = sky()
    return dict(mode=mode, site=list(KSC), azimuth=42.0, sky=sk, logo=_logo(), traj=ascent.TRAJ.tolist(), atm=_atm_table(), events=EVENTS,
                earthDay=[u + 'earth-blue-marble.jpg' for u in CDN], earthNight=[u + 'earth-night.jpg' for u in CDN],
                crew=dict(name='Kaylin Patatanian', dog='Junie'))


def html_ascent(stage, height=640, autoplay=True):
    st = dict(t0=-17, t1=560, cam='full') if stage == 'full' else next(s for s in ascent.STAGES if s['id'] == stage)
    cfg = _base('ascent')
    cfg.update(traj=ascent.TRAJ.tolist(), atm=_atm_table(), events=EVENTS, t0=st['t0'], t1=st['t1'], cam=st['cam'],
               rate=RATE.get(stage, 3.0), autoplay=autoplay,
               slow=[[121.5, 128.0, 0.35], [-7.0, 1.0, 0.8], [508.0, 532.0, 0.6]])
    return _page(cfg, height)


def html_cabin(diff, phase='orbit', alt_km=350.0, height=600):
    cfg = _base('cabin')
    cfg.update(cabin=dict(phase=phase, alt=alt_km, diff=diff))
    return _page(cfg, height)


def html_pump(AR, theta, sep, height=560):
    cfg = _base('pump')
    cfg.update(pump=dict(AR=float(AR), theta=float(theta), sep=bool(sep)))
    return _page(cfg, height)


# ================================================================================================ the game
import html as _html
import re as _re


def _md(text):
    """Tiny Markdown -> HTML for the briefing cards (bold, italics, lists, paragraphs)."""
    out, lst = [], None
    for para in text.split('\n'):
        line = para.strip()
        m_ul, m_ol = _re.match(r'^- (.*)', line), _re.match(r'^\d+\. (.*)', line)
        if m_ul or m_ol:
            kind = 'ul' if m_ul else 'ol'
            if lst != kind:
                if lst:
                    out.append(f'</{lst}>')
                out.append(f'<{kind}>')
                lst = kind
            out.append('<li>' + (m_ul or m_ol).group(1) + '</li>')
            continue
        if lst:
            out.append(f'</{lst}>')
            lst = None
        if line:
            out.append('<p>' + line + '</p>')
    if lst:
        out.append(f'</{lst}>')
    h = ''.join(out)
    h = _re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', h)
    h = _re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)', r'<i>\1</i>', h)
    return h


def _learn_html(blocks):
    parts = []
    for kind, body in blocks:
        if kind == 'md':
            parts.append(_md(body))
        else:
            parts.append(f'<div class="tex" data-tex="{_html.escape(body, quote=True)}"></div>')
    return ''.join(parts)


@lru_cache(maxsize=1)
def _game_data():
    import mission_content as MC
    from shapes import SHAPES
    stages = [{k: s[k] for k in ('id', 'n', 'title', 'when', 'tag', 'event')} for s in ascent.STAGES]
    learn = {sid: [_learn_html(MC.LEARN[sid][L]) for L in range(3)] for sid in ascent.STAGE_IDS}
    quiz = {sid: MC.QUIZ[sid] for sid in ascent.STAGE_IDS}
    designs = dict(
        pump=dict(fix=dict(fluid='lh2', D1=0.03, V1=300.0, P1=15000.0, T1=22.0, eta=0.90),
                  std=dict(velRed=60, Cp=0.70, eta=85, lossP=10, lossE=10, uniform=0.90, L=0.12),
                  title='Design one diffuser channel of the hydrogen turbopump. Get all 8 lights green.',
                  fixed='Liquid hydrogen (ρ = 70.8 kg/m³) leaves the impeller at <b>300 m/s</b> and 15 MPa into a <b>3 cm</b> '
                        'channel; attached efficiency 0.90; it must fit in <b>0.12 m</b>. The 3D view shows your vanes.'),
        cab=dict(fix=dict(fluid='air', D1=0.10, V1=round(float(MC.V1_cab), 2), P1=101.3, T1=295.0, eta=0.90),
                 std=dict(velRed=68, Cp=0.70, eta=85, lossP=10, lossE=10, uniform=0.90, L=0.50),
                 title='Design the cabin-air vent diffuser for Kaylin and Junie. Get all 8 lights green.',
                 fixed=f'Cabin air (ideal gas, 101.3 kPa, 22 °C), fan flow 0.176 kg/s through a <b>10 cm</b> duct, so '
                       f'V₁ = {MC.V1_cab:.1f} m/s. Goal: a breeze of <b>6 m/s or less</b>, in <b>0.50 m</b> of wall. '
                       'Watch the vent on the wall and Junie\'s fur.'))
    shapes = {k: dict(name=v['name'], onset=v['onset'], full=v['full'], k=v['k'], c=float(v['c'])) for k, v in SHAPES.items()}
    fluids = dict(lh2=dict(rho=70.8, c=9.7), lox=dict(rho=1141.0, c=1.7), water=dict(rho=998.0, c=4.18))
    return dict(stages=stages, learn=learn, quiz=quiz, designs=designs, shapes=shapes, fluids=fluids,
                b12=[[float(r[0]), float(r[1])] for r in ascent.B12], atm=_atm_table(), levels=MC.LEVELS,
                levelInfo=MC.LEVEL_INFO, crew=dict(name='Kaylin Patatanian', dog='Junie'))


GAME_CSS = """
#game{position:absolute;inset:0;pointer-events:none;font-family:Archivo,Inter,'Segoe UI',system-ui,sans-serif}
#game>*{pointer-events:auto}
.g-top{position:absolute;top:10px;right:10px;display:flex;gap:10px;align-items:center;padding:7px 10px;border-radius:12px;
  background:rgba(4,8,20,.72);border:1px solid rgba(255,255,255,.16);backdrop-filter:blur(6px);font-size:13px;color:#e9eefc}
.g-brand{letter-spacing:.14em;font-size:11px;color:#9fb0e8}.g-brand b{color:#ffcc00}
.g-pips{display:flex;gap:4px}.pip{width:12px;height:12px;border-radius:50%;background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.3)}
.pip.done{background:#66C28E;border-color:#66C28E}.pip.cur{background:#ffcc00;border-color:#ffcc00;box-shadow:0 0 10px #ffcc00}
.g-score{display:flex;gap:8px;font-weight:800}.g-score .str{color:#ff9f6b}.g-score .lv{font-weight:600;color:#7fe3ea;font-size:11px;align-self:center}
.g-btns button{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.22);color:#fff;border-radius:8px;padding:3px 7px;cursor:pointer;font-size:13px}
.g-card{position:absolute;display:none;border-radius:14px;background:rgba(6,10,24,.84);border:1px solid rgba(255,255,255,.16);
  backdrop-filter:blur(8px);color:#e6ecf3;box-shadow:0 10px 30px rgba(0,0,0,.45);overflow:hidden}
.g-card .h{display:flex;justify-content:space-between;align-items:center;padding:8px 12px;border-bottom:1px solid rgba(255,255,255,.1)}
.g-card .h .n{font-size:10.5px;letter-spacing:.14em;font-weight:800;color:#ffcc00}
.g-brief{left:10px;top:168px;bottom:10px;width:340px;display:flex;flex-direction:column}
.g-brief>*{flex-shrink:0}.g-brief h3{margin:8px 12px 2px;font-size:19px;font-weight:800}.g-brief .ev{margin:0 12px 6px;color:#7fe3ea;font-size:12px}
.g-brief .g-vis{width:316px;height:139px;margin:2px 12px 4px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08)}
.g-brief .body{overflow-y:auto;overscroll-behavior:contain;padding:2px 14px 12px;font-size:13px;line-height:1.5;color:#d3dceb;flex:1 1 auto;min-height:0}
.g-brief .body::-webkit-scrollbar{width:8px}.g-brief .body::-webkit-scrollbar-thumb{background:rgba(255,204,0,.45);border-radius:4px}
.g-brief .body p{margin:6px 0}.g-brief .body b{color:#fff}.g-brief .body ul,.g-brief .body ol{margin:4px 0;padding-left:18px}
.g-brief .body .tex{margin:6px 0;overflow-x:auto;font-size:12px;color:#fff}.g-brief .body .tex .katex{font-size:1.02em}
.g-brief.min{bottom:auto;height:auto}.g-brief.min .g-vis,.g-brief.min .body,.g-brief.min h3,.g-brief.min .ev{display:none}
.mini{background:none;border:1px solid rgba(255,255,255,.3);color:#fff;border-radius:6px;width:22px;height:20px;cursor:pointer;line-height:1}
.g-mc{right:10px;top:60px;bottom:10px;width:372px;overflow-y:auto}
.g-mc .q{padding:12px 14px 6px;font-size:15px;line-height:1.45;font-weight:600}.g-mc .q b{color:#ffcc00}
.qn{display:inline-block;background:#ffcc00;color:#1b1200;border-radius:6px;padding:1px 7px;font-weight:800;margin-right:4px;font-size:12px}
.qps{display:flex;gap:4px}.qp{width:20px;height:6px;border-radius:3px;background:rgba(255,255,255,.15)}.qp.ok{background:#66C28E}.qp.cur{background:#ffcc00}
.ans{padding:4px 14px;display:flex;flex-direction:column;gap:7px}
.opt{text-align:left;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.18);color:#fff;border-radius:10px;padding:10px 12px;
  font-size:13.5px;cursor:pointer;transition:all .15s;font-family:inherit;line-height:1.35}
.opt:hover:not(:disabled){background:rgba(0,229,255,.14);border-color:#45C4C9;transform:translateX(3px)}
.opt span{display:inline-block;width:20px;height:20px;border-radius:50%;background:rgba(255,255,255,.12);text-align:center;font-weight:800;margin-right:8px;font-size:11px;line-height:20px}
.opt.right{background:rgba(102,194,142,.3);border-color:#66C28E}.opt.wrong{background:rgba(229,88,79,.25);border-color:#E5584F;opacity:.75}
.num{display:flex;gap:8px;align-items:center}.num input{flex:1;padding:10px;border-radius:10px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.07);color:#fff;font-size:15px;font-family:inherit}
.num em{color:#9fb0e8;font-style:normal}.num button,.next,.gobtn{background:#ffcc00;color:#1b1200;border:none;border-radius:10px;padding:10px 14px;font-weight:800;cursor:pointer;font-family:inherit;font-size:14px}
.fb{padding:6px 14px 14px}.fb .ok{background:rgba(102,194,142,.15);border:1px solid rgba(102,194,142,.6);border-radius:10px;padding:9px 11px;font-size:13px;line-height:1.45;margin-bottom:8px}
.fb .no{background:rgba(229,88,79,.14);border:1px solid rgba(229,88,79,.6);border-radius:10px;padding:9px 11px;font-size:13px;line-height:1.45}
.fb .ok b{color:#9ff0c0}.fb .no b{color:#ff9f9f}.next{width:100%}
.gobtn{display:block;margin:14px;width:calc(100% - 28px);padding:16px;font-size:17px;background:linear-gradient(90deg,#ffcc00,#ffdf66);box-shadow:0 0 24px rgba(255,204,0,.45);animation:gp 1.6s infinite}
.gobtn.small{padding:12px;font-size:14px;animation:none}
@keyframes gp{50%{box-shadow:0 0 40px rgba(255,204,0,.8)}}
.hint{padding:4px 14px 12px;color:#c6d2e6;font-size:12.5px;line-height:1.45}
.fix{padding:0 14px 6px;color:#c6d2e6;font-size:12px;line-height:1.45}.fix b{color:#fff}
.shp{display:flex;gap:6px;padding:4px 14px}.shp button{flex:1;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.22);color:#fff;border-radius:8px;padding:7px 4px;cursor:pointer;font-family:inherit;font-size:12px}
.shp button.on{background:rgba(0,229,255,.22);border-color:#45C4C9;font-weight:700}
.g-mc label{display:block;padding:6px 14px 0;font-size:12px;color:#c6d2e6}.g-mc label b{float:right;color:#ffcc00}
.g-mc input[type=range]{width:100%;accent-color:#ffcc00}
.g-dvis{width:344px;height:116px;margin:6px 14px 2px;border-radius:10px;background:rgba(255,255,255,.04)}
.res{display:flex;flex-wrap:wrap;gap:4px 10px;padding:4px 14px;font-size:12px;color:#c6d2e6}.res b{color:#fff}
.lights{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:6px 14px}
.lt{display:flex;align-items:center;gap:6px;font-size:11px;background:rgba(255,255,255,.05);border-radius:7px;padding:4px 6px;border:1px solid rgba(255,255,255,.08)}
.lt i{width:10px;height:10px;border-radius:50%;flex:0 0 10px}.lt span{flex:1;color:#c6d2e6}.lt b{font-size:11px}
.lt.s0 i{background:#66C28E;box-shadow:0 0 8px #66C28E}.lt.s1 i{background:#E9C25B;box-shadow:0 0 8px #E9C25B}.lt.s2 i{background:#E5584F;box-shadow:0 0 8px #E5584F}
.g-center{position:absolute;inset:0;display:none;align-items:center;justify-content:center;background:radial-gradient(circle at 50% 40%,rgba(4,8,20,.25),rgba(4,8,20,.72))}
.g-center.show{display:flex}.g-center.flash{background:none;pointer-events:none}
.g-title,.g-cert{max-width:780px;text-align:center;padding:26px 30px;border-radius:18px;background:rgba(6,10,24,.78);border:1px solid rgba(255,204,0,.4);backdrop-filter:blur(8px);color:#e6ecf3}
.g-title .k,.g-cert .k{font-size:11px;letter-spacing:.18em;color:#ffcc00;font-weight:800}
.g-title h1{font-size:54px;margin:6px 0 8px;font-weight:900;letter-spacing:-.02em}.g-title h1 span{color:#ffcc00}
.g-title p{font-size:15px;line-height:1.55;color:#d3dceb;margin:0 0 14px}
.crew{display:flex;justify-content:center;gap:12px;margin-bottom:14px}.cm{display:flex;align-items:center;gap:9px;padding:7px 14px 7px 7px;border-radius:999px;background:rgba(255,255,255,.06);border:1px solid rgba(255,204,0,.35);text-align:left}
.cm b{display:block;font-size:14px}.cm small{color:#9fb0cc;font-size:11.5px}
.av{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-weight:900;background:#990000;color:#ffcc00;border:2px solid #ffcc00;font-size:13px}.av.dog{background:#8a3c1a}
.lv{display:flex;gap:10px;margin:6px 0 16px}.lvb{flex:1;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.2);color:#fff;border-radius:12px;padding:10px;cursor:pointer;text-align:left;font-family:inherit}
.lvb b{display:block;font-size:15px}.lvb small{color:#9fb0cc;font-size:11.5px;line-height:1.35}.lvb.on{border-color:#ffcc00;background:rgba(255,204,0,.14);box-shadow:0 0 0 1px #ffcc00 inset}
.go-row{display:flex;gap:10px;justify-content:center}.big{background:linear-gradient(90deg,#ffcc00,#ffdf66);color:#1b1200;border:none;border-radius:12px;padding:14px 26px;font-size:17px;font-weight:900;cursor:pointer;font-family:inherit}
.ghost{background:rgba(255,255,255,.07);color:#fff;border:1px solid rgba(255,255,255,.3);border-radius:12px;padding:14px 20px;font-size:15px;cursor:pointer;font-family:inherit}
.best{margin-top:10px;color:#9fb0cc;font-size:12px}
.g-cert h2{font-size:34px;margin:6px 0}.g-cert p{line-height:1.6;color:#d3dceb}.g-cert .sc{font-size:18px;margin:10px 0 16px}.g-cert .sc b{color:#ffcc00;font-size:26px}.g-cert small{display:block;margin-top:12px;color:#9fb0cc}
.g-go{font-size:96px;font-weight:900;color:#ffcc00;text-shadow:0 0 40px rgba(255,204,0,.8);text-align:center;animation:gz 1.4s forwards}
.g-go small{display:block;font-size:20px;color:#fff;text-shadow:0 2px 10px #000;letter-spacing:.04em}
@keyframes gz{0%{transform:scale(.4);opacity:0}25%{transform:scale(1.08);opacity:1}80%{opacity:1}100%{transform:scale(1);opacity:0}}
.g-skip{position:absolute;right:12px;bottom:12px;background:rgba(4,8,20,.75);color:#fff;border:1px solid rgba(255,255,255,.3);border-radius:10px;padding:8px 14px;cursor:pointer;font-family:inherit}
.g-toast{position:absolute;left:50%;bottom:16px;transform:translate(-50%,20px);opacity:0;padding:9px 18px;border-radius:999px;background:rgba(4,8,20,.85);
  border:1px solid rgba(255,255,255,.25);color:#fff;font-size:14px;transition:all .35s;pointer-events:none}
.g-toast.show{opacity:1;transform:translate(-50%,0)}.g-toast.good{border-color:#66C28E}.g-toast.good b{color:#9ff0c0}.g-toast.info b{color:#ffcc00}
.g-confetti{position:absolute;inset:0;pointer-events:none}
.flash-ok{box-shadow:0 0 0 2px #66C28E,0 0 30px rgba(102,194,142,.6)}
.shake{animation:sh .45s}@keyframes sh{20%{transform:translateX(-8px)}40%{transform:translateX(8px)}60%{transform:translateX(-5px)}80%{transform:translateX(5px)}}
#game.peek .g-card{opacity:.08;pointer-events:none}
.hud{top:10px!important;left:10px!important;min-width:230px!important;font-size:11px!important;padding:8px 12px!important}
.hud .met{font-size:18px!important}
@media (max-width:980px){.g-brief{width:300px}.g-brief .g-vis{width:276px;height:121px}.g-mc{width:330px}.g-dvis{width:302px;height:102px}}
@media (max-width:820px){.g-brief{top:auto;height:44px;bottom:10px}.g-brief .g-vis,.g-brief .body{display:none}.g-mc{top:auto;height:52%}}
"""


def html_game(height=780):
    cfg = _base('ascent')
    cfg.update(traj=ascent.TRAJ.tolist(), atm=_atm_table(), events=EVENTS, cam='pad',
               slow=[[121.5, 128.0, 0.35], [-7.0, 1.0, 0.8], [508.0, 532.0, 0.6]])
    page = _page(cfg, height)
    page = page.replace('<div class="tip">Drag to look around · scroll to zoom · double-click for the cinematic camera</div>', '')
    page = _re.sub(r'<div class="ctl">.*?</div>', '', page, flags=_re.S)
    katex = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">'
             '<script src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>')
    page = page.replace('</style></head>', GAME_CSS + '</style>' + katex + '</head>')
    page = page.replace('<div id="err"></div>', '<div id="game"></div><div id="err"></div>')
    game_js = (HERE / 'eng_game.js').read_text(encoding='utf-8')
    page = page.replace('</body></html>', f'<script>const GAME={json.dumps(_game_data())};</script><script>{game_js}</script></body></html>')
    return page
