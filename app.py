"""MISSION ENDEAVOUR + DIFFUSER VIRTUAL LAB - AME 310 interactive thermodynamics lab (Streamlit app).
Individual project by Kaylin Patatanian, built on the group Diffuser Lab.
Run:  streamlit run app.py

Mission Endeavour (the game, opening page):
  endeavour_page.py   stages, three learning levels, Go / No-Go questions, diffuser design tasks
  mission_content.py  what each stage teaches and its questions (answers computed from the course tables)
  ascent.py           STS-134 flight data, U.S. Standard Atmosphere, Table B.1.2, phase of water
  sky.py              Sun, Moon and planet positions at launch      shuttle3d.py + eng_*.js   3-D views (WebGL)

This file is ONLY the interface (menus, controls, layout). The physics lives in separate modules:
  fluid_props.py   fluid properties (Tables A.2, A.4, A.5, B.1.1)
  diffuser_model.py   mass & energy balances, efficiency, exit state, indicators, numerical solver
  flow_field.py    qualitative velocity field for the picture
  check_limits.py  operating-limit warnings          rate_design.py   dashboard lights
  applications.py  rocket / air-conditioning design profiles    challenges.py   scored levels
  visuals.py       Plotly figures and animation
  run_validation.py / run_investigations.py   validation checks and parameter studies
"""
import html
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

from fluid_props import fluid_props
from diffuser_model import diffuser_model, axial_profile, perf_data, diffuser_score, SCORE_PARTS
from shapes import SHAPES, SHAPE_KEYS, RISK_TXT
from check_limits import check_limits
from rate_design import rate_design, fmt_p, fmt_w, SEP_TXT
from applications import APPLICATIONS
from challenges import CHALLENGES, best_combo, best_final, FINAL_LMAX
import visuals as vz
import scene3d                              # 3-D application views (added)
import endeavour_page                       # Mission Endeavour (individual project)
import streamlit.components.v1 as components
import run_investigations as inv
from run_validation import run_checks

HERE = Path(__file__).parent
st.set_page_config(page_title='Mission Endeavour · Diffuser Lab', page_icon=str(HERE / 'assets' / 'favicon.png'), layout='wide',
                   initial_sidebar_state='expanded')
st.logo(str(HERE / 'assets' / 'logo.svg'), size='large')
st.markdown(f'<style>{(HERE / "style.css").read_text(encoding="utf-8")}</style>',
            unsafe_allow_html=True)
ss = st.session_state
esc = html.escape

# ---------------------------------------------------------------------------------------------
# Inputs: label, unit, slider min, max, step, hover help (min/max None = depends on other inputs)
# ---------------------------------------------------------------------------------------------
KEYS = ['D1', 'AR', 'theta', 'V1', 'P1', 'T1', 'eta']                 # slider keys
MK = ['D1', 'D2', 'theta', 'V1', 'P1', 'T1', 'eta']                   # model input keys
INFO = {
    'D1': ('Inlet diameter D₁', 'cm', 2.0, 50.0, 0.5, 'Set by the pipe that feeds the diffuser.'),
    'AR': ('Area expansion ratio A₂/A₁ (n : 1)', '', 1.1, 4.0, 0.05,
           'Exit area / inlet area. Bigger ratio → slower exit flow and more pressure recovered '
           '(ideal Cp = 1 − 1/AR²), but a LONGER diffuser at the same angle.'),
    'theta': ('Wall half-angle θ', '°', 2.0, 30.0, 0.1,
              'Small angle → smooth attached flow but a long diffuser. Too steep and the boundary layer separates '
              '(conical 5°, rectangular 4°, curved 7° mean angle).'),
    'V1': ('Inlet velocity V₁', 'm/s', None, None, None,
           'Speed entering. More speed = more kinetic energy to turn into pressure (grows with V₁²).'),
    'P1': ('Inlet pressure P₁', 'kPa', 50.0, 300.0, 1.0,
           'Inlet static pressure. For air, higher P₁ → denser air (ρ = P/RT) → more mass flow at the same speed.'),
    'T1': ('Inlet temperature T₁', 'K', 230.0, 400.0, 1.0,
           'For air, hotter → less dense (ρ = P/RT) → less mass flow at the same speed. No effect on water density.'),
    'eta': ('Efficiency (attached flow)', '', 0.5, 1.0, 0.01,
            'Quality of the diffuser when the flow is attached (1 = no losses).'),
}
VLIM = {'water': (0.5, 30.0, 0.1), 'air': (10.0, 300.0, 1.0)}      # V1 range and step per fluid
FREE_STD = APPLICATIONS[0]['std']
# Pages: id, title in the top bar, Material icon. Navigation is drawn at the bottom of this file.
PAGE_INFO = {
    'endeavour': ('Mission Endeavour', ':material/rocket:'),
    'home': ('Diffuser Lab', ':material/home:'), 'tour': ('Guided tour', ':material/explore:'),
    'sandbox': ('Sandbox', ':material/tune:'), 'apps': ('Applications', ':material/rocket_launch:'),
    'missions': ('Missions', ':material/flag:'), 'compare': ('Compare', ':material/compare_arrows:'),
    'studies': ('Investigations', ':material/insights:'), 'model': ('Model & equations', ':material/function:'),
    'validation': ('Validation', ':material/verified:'),
}
PAGES = list(PAGE_INFO)
LAB_PAGES = ['apps', 'sandbox', 'missions']
PG = {}                                     # id -> st.Page, filled at the bottom (used by st.page_link)


# ---------------------------------------------------------------------------------------------
# Session state: which design profile is loaded (context), inputs, stored designs, scores
# ---------------------------------------------------------------------------------------------
def preset(ctx):
    """(set, lock, std, name) for a context: ('free',0), ('app',i) or ('ch',i)."""
    kind, i = ctx
    if kind == 'ch':
        c = CHALLENGES[i]
        return c['set'], c['lock'], FREE_STD, c['name']
    a = APPLICATIONS[i]
    return a['set'], a['lock'], a['std'], a['short']


def load_ctx(ctx):
    """Load the starting design of an application / challenge into the sliders."""
    st_, lock, _, _ = preset(ctx)
    ss.in_fluid = st_['fluid']
    ss.in_shape = st_.get('shape', 'conical')
    for k in KEYS:
        ss['in_' + k] = float(st_[k] if k != 'AR' or 'AR' in st_ else (st_['D2'] / st_['D1'])**2)
    ss.ctx, ss.locks = ctx, list(lock)
    for k in ('last', 'change', 'ch_result'):
        ss.pop(k, None)


def ctx_for(page):
    if page == 'apps':
        return ('app', ss.get('app_sel', 1))
    if page == 'sandbox':
        return ('free', 0)
    if page == 'missions':
        return ('ch', ss.get('ch_sel', 0))
    return None


def on_nav(page):
    """Called once when the player arrives on a page: load that page's starting design."""
    c = ctx_for(page)
    if c is not None and c != ss.ctx:
        load_ctx(c)


# Streamlit forgets a widget's value when that widget is not drawn (e.g. sliders on the menu page).
# Re-assigning the keys at the top of every run keeps the design while the player visits other pages.
for _k in ['in_fluid', 'in_shape'] + ['in_' + k for k in KEYS] + ['app_sel', 'ch_sel', 'colorby', 'palette']:
    if _k in ss:
        ss[_k] = ss[_k]
if 'ctx' not in ss:
    load_ctx(('free', 0))
ss.setdefault('cmp', {'A': None, 'B': None})
ss.setdefault('best', {c['id']: 0 for c in CHALLENGES})
ss.setdefault('passed', set())
ss.setdefault('ch_mem', {c['id']: {} for c in CHALLENGES})
ss.setdefault('tour', 0)


def current_inputs():
    """Slider values (cm) -> model inputs (m)."""
    p = {k: float(ss['in_' + k]) for k in KEYS}
    return dict(fluid=ss.in_fluid, shape=ss.in_shape, D1=p['D1'] / 100, D2=p['D1'] * np.sqrt(p['AR']) / 100,
                theta=p['theta'], V1=p['V1'], P1=p['P1'], T1=p['T1'], eta=p['eta'])


def key_of(inp):
    return (inp['fluid'], inp.get('shape', 'conical')) + tuple(round(float(inp[k]), 9) for k in MK)


# ---------------------------------------------------------------------------------------------
# Cached calculations (the same design is never solved twice)
# ---------------------------------------------------------------------------------------------
def _inp(key):
    return dict(zip(['fluid', 'shape'] + MK, key))


@st.cache_data(show_spinner=False, max_entries=256)
def solve(key):
    return diffuser_model(_inp(key))


@st.cache_data(show_spinner=False, max_entries=64)
def axial(key):
    inp, s = _inp(key), solve(key)
    Lp = max(0.4 * s.L, s.D2)
    x = np.r_[np.linspace(-Lp, 0, 8)[:-1], np.linspace(0, s.L, 46), np.linspace(s.L, s.L + Lp, 8)[1:]]
    V, P, P0 = axial_profile(inp, s, x)
    return x, V, P, P0


@st.cache_data(show_spinner=False, max_entries=64)
def perf(key):
    return perf_data(_inp(key))


@st.cache_resource(show_spinner=False, max_entries=24)
def flow_fig(key, color_by, palette):
    s = solve(key)
    x, _, P, _ = axial(key)
    return vz.fig_flow(s, x, P, color_by, palette)


@st.cache_data(show_spinner=False, max_entries=8)
def flow_html(key, color_by, palette):
    """Stand-alone animated picture (opens in any browser) for the export button."""
    return flow_fig(key, color_by, palette).to_html(include_plotlyjs='cdn', auto_play=False).encode('utf-8')


@st.cache_data(show_spinner=False, max_entries=16)
def combo_best(key):
    return best_combo(_inp(key))


@st.cache_data(show_spinner=False, max_entries=8)
def final_best(key):
    return best_final(_inp(key))


@st.cache_data(show_spinner=False, max_entries=8)
def design_map(key, Lmax):
    inp = _inp(key)
    ar, th = np.linspace(1.1, 4.0, 59), np.linspace(2, 14, 61)
    cp, L = np.zeros((th.size, ar.size)), np.zeros((th.size, ar.size))
    for i, t in enumerate(th):
        for j, a in enumerate(ar):
            q = diffuser_model(dict(inp, theta=t, D2=inp['D1'] * np.sqrt(a)), 1e-6, uniform=False)
            cp[i, j], L[i, j] = q.Cp, q.L
    return ar, th, cp, L


@st.cache_data(show_spinner=False)
def validation():
    return run_checks()


@st.cache_data(show_spinner=False)
def studies():
    return dict(i1=inv.inv1(), i2=inv.inv2(), i3=inv.inv3(), i4=inv.inv4(), i5=inv.inv5(), i6=inv.inv6())


# ---------------------------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------------------------
def card(title, body, cls=''):
    st.markdown(f'<div class="card {cls}"><h4>{title}</h4><p>{body}</p></div>', unsafe_allow_html=True)


def caption(text):
    st.markdown(f'<div class="cap">{text}</div>', unsafe_allow_html=True)


def header(title, lede=None):
    """Page title + one-sentence lede (what this page is for)."""
    st.markdown(f'<div class="phead"><h1>{title}</h1>' + (f'<p>{lede}</p>' if lede else '') + '</div>',
                unsafe_allow_html=True)


def plot(fig, key=None):
    st.plotly_chart(fig, config=vz.CFG, key=key, theme=None)   # keep the figure's own dark colours in any theme


# ---------------------------------------------------------------------------------------------
# SIDEBAR: navigation + control panel
# ---------------------------------------------------------------------------------------------
def fluid_changed():
    lo, hi, _ = VLIM[ss.in_fluid]
    if not lo <= ss.in_V1 <= hi:
        ss.in_V1 = 5.0 if ss.in_fluid == 'water' else 100.0


def store(slot):
    inp = current_inputs()
    _, _, std, name = preset(ss.ctx)
    ss.cmp[slot] = dict(inp=inp, std=std, ctx=name)
    st.toast(f'Saved as design {slot}. Open Compare to see A and B side by side.', icon=':material/bookmark_added:')


def inlet_box(inp):
    """Live explanation of how T1 and P1 set the density and the mass flow."""
    A1 = np.pi * inp['D1']**2 / 4
    if inp['fluid'] == 'air':
        g = fluid_props('air')
        rho, rho20 = inp['P1'] / (g['R'] * inp['T1']), inp['P1'] / (g['R'] * 293)
        md, q, ch = rho * A1 * inp['V1'], rho * inp['V1']**2 / 2000, 100 * (rho / rho20 - 1)
        word = 'denser' if ch >= 0 else 'less dense'
        body = (f'<div class="eq">ρ₁ = P₁/(R T₁) = {inp["P1"]:.4g}/({g["R"]:.3f}×{inp["T1"]:.0f}) = <b>{rho:.3g} kg/m³</b></div>'
                f'<div class="eq">ṁ = ρ₁A₁V₁ = <b>{md:.3g} kg/s</b></div>'
                f'<div class="eq">½ρ₁V₁² = <b>{fmt_p(q)}</b>, the most that can become pressure</div>'
                f'<p>Compared with 20 °C air this inlet is <b>{abs(ch):.0f} % {word}</b>, so mass flow and pressure rise '
                f'change by the same share at the same speed. Hotter air is less dense; higher P₁ is denser.</p>')
    else:
        g = fluid_props('water')
        md, q = g['rho'] * A1 * inp['V1'], g['rho'] * inp['V1']**2 / 2000
        body = (f'<div class="eq">ρ = <b>{g["rho"]:g} kg/m³</b>, independent of T₁ and P₁</div>'
                f'<div class="eq">ṁ = ρA₁V₁ = <b>{md:.3g} kg/s</b></div>'
                f'<div class="eq">½ρV₁² = <b>{fmt_p(q)}</b>, the most that can become pressure</div>'
                f'<p>Water density does not change here, so T₁ only sets the exit temperature. '
                f'Switch to air to see temperature change the density.</p>')
    st.markdown(f'<div class="inlet">{body}</div>', unsafe_allow_html=True)


def fixed_value(k):
    """Read-only text for an input that the application or mission fixes."""
    if k == 'fluid':
        return 'Air' if ss.in_fluid == 'air' else 'Water'
    if k == 'shape':
        return SHAPES[ss.in_shape]['name']
    v = float(ss['in_' + k])
    return {'D1': f'{v:g} cm', 'AR': f'{v:.2f} : 1', 'theta': f'{v:.1f}°', 'V1': f'{v:g} m/s',
            'P1': f'{v:g} kPa', 'T1': f'{v:g} K', 'eta': f'{v:.2f}'}[k]


FIXED_NAME = dict(fluid='Fluid', shape='Shape', D1='Inlet diameter', AR='Area ratio', theta='Half-angle',
                  V1='Inlet velocity', P1='Inlet pressure', T1='Inlet temperature', eta='Efficiency')
GROUPS = [('Fluid', ['fluid']), ('Geometry', ['shape', 'AR', 'theta', 'D1']), ('Inlet', ['V1', 'P1', 'T1']),
          ('Quality', ['eta'])]


def control_panel():
    """Sidebar = the instrument panel. Only the inputs the player may change are drawn as controls;
    inputs fixed by an application or mission are listed read-only (fewer distractions, clearer task)."""
    lock = ss.locks
    with st.sidebar:
        kind = {'free': 'Sandbox', 'app': 'Application', 'ch': 'Mission'}[ss.ctx[0]]
        st.markdown(f'<div class="cp-head"><span>Controls</span><em>{kind}</em></div>', unsafe_allow_html=True)
        if lock:
            rows = ''.join(f'<div><dt>{FIXED_NAME[k]}</dt><dd>{fixed_value(k)}</dd></div>' for k in
                           ['fluid', 'shape', 'D1', 'AR', 'theta', 'V1', 'P1', 'T1', 'eta'] if k in lock)
            st.markdown(f'<div class="fixed"><div class="fx-t"><span class="material-symbols-rounded">lock</span>'
                        f'Fixed for this {kind.lower()}</div><dl>{rows}</dl></div>', unsafe_allow_html=True)
        for gname, keys in GROUPS:
            free = [k for k in keys if k not in lock]
            if not free:
                continue
            st.markdown(f'<div class="grp">{gname}</div>', unsafe_allow_html=True)
            for k in free:
                if k == 'fluid':
                    st.segmented_control('Working fluid', ['water', 'air'], key='in_fluid', required=True,
                                         on_change=fluid_changed, width='stretch',
                                         format_func=lambda f: 'Water' if f == 'water' else 'Air',
                                         help='Water: constant density. Air: ideal gas, ρ = P/RT.')
                    continue
                if k == 'shape':
                    st.segmented_control('Shape', SHAPE_KEYS, key='in_shape', required=True, width='stretch',
                                         format_func=lambda s: SHAPES[s]['name'].split(' ')[0],
                                         help=' '.join(f"{v['name']}: {v['blurb']}" for v in SHAPES.values()))
                    sh = SHAPES[ss.in_shape]
                    st.markdown(f'<div class="shapehint">Attached up to <b>{sh["onset"]:g}°</b>, separated above '
                                f'<b>{sh["full"]:g}°</b>. {esc(sh["blurb"])}</div>', unsafe_allow_html=True)
                    continue
                lab, unit, lo, hi, step, hlp = INFO[k]
                if k == 'V1':
                    lo, hi, step = VLIM[ss.in_fluid]
                ss['in_' + k] = float(min(max(ss['in_' + k], lo), hi))      # keep the stored value in range
                st.slider(lab.replace(' (n : 1)', '') + (f' ({unit})' if unit else ''), min_value=float(lo),
                          max_value=float(hi), step=float(step), key='in_' + k, help=hlp,
                          format='%.2f' if k in ('eta', 'AR') else ('%.1f' if step < 1 else '%.0f'))
            if gname == 'Inlet' and ('T1' in free or 'P1' in free):
                with st.expander('How T₁ and P₁ set the mass flow'):
                    inlet_box(current_inputs())
        st.markdown('<div class="grp">Design</div>', unsafe_allow_html=True)
        st.button('Reset to the starting design', on_click=load_ctx, args=(ss.ctx,), icon=':material/restart_alt:',
                  width='stretch')
        c2, c3 = st.columns(2)
        c2.button('Save as A', on_click=store, args=('A',), icon=':material/bookmark_add:', width='stretch',
                  help='Keep this design as A for the Compare page')
        c3.button('Save as B', on_click=store, args=('B',), icon=':material/bookmark_add:', width='stretch',
                  help='Keep this design as B for the Compare page')


# ---------------------------------------------------------------------------------------------
# LAB VIEW (shared by Application, Sandbox and Challenges)
# ---------------------------------------------------------------------------------------------
def change_text(a, b, sa, sb):
    """Sentence: what input changed and how the key results moved."""
    ch = []
    for k, nm in (('fluid', 'fluid'), ('shape', 'shape')):
        if a.get(k, 'conical') != b.get(k, 'conical'):
            ch.append(f"{nm} {a.get(k, 'conical')} → {b.get(k, 'conical')}")
    for k in KEYS:
        va, vb = (sa.AR, sb.AR) if k == 'AR' else (a[k], b[k])
        if k == 'D1':
            va, vb = 100 * va, 100 * vb
        if abs(va - vb) > 1e-6:
            ch.append(f"{INFO[k][0].replace(' (n : 1)', '')} {va:.3g} → {vb:.3g} {INFO[k][1]}".strip())
    res = [f'Cp {sa.Cp:.3f} → <b>{sb.Cp:.3f}</b>', f'exit velocity {sa.V2:.3g} → {sb.V2:.3g} m/s',
           f'total-pressure loss {100*sa.lossP:.1f} → {100*sb.lossP:.1f} %', f'length {sa.L:.2f} → {sb.L:.2f} m']
    if sa.riskLvl != sb.riskLvl:
        res.append(f'separation risk {RISK_TXT[sa.riskLvl].lower()} → <b>{RISK_TXT[sb.riskLvl].lower()}</b>')
    if a['fluid'] != b['fluid'] or a['T1'] != b['T1'] or a['P1'] != b['P1']:
        res.append(f'density {sa.rho1:.3g} → {sb.rho1:.3g} kg/m³, mass flow {sa.mdot:.3g} → {sb.mdot:.3g} kg/s')
    return f"<span>You changed {', '.join(ch)}.</span> <span>Result: {'; '.join(res)}.</span>"


def tiles_html(R, deltas):
    out = []
    for r in R:
        d = ''
        if deltas and r['key'] in deltas and r['key'] != 'sep':
            dv = deltas[r['key']]
            if abs(dv) > 1e-9 and np.isfinite(dv):
                good = (dv > 0) == r['up']
                d = f'<span class="dl {"up" if good else "dn"}">{"▲" if dv > 0 else "▼"} {abs(dv):.3g}</span>'
        out.append(f'<div class="tile st{r["st"]}" title="{esc(r["tip"])}">'
                   f'<div class="nm"><i></i>{esc(r["name"])}</div><div class="vl">{esc(r["val"])}{d}</div>'
                   f'<div class="dt">{esc(r["det"])}</div><div class="tg">Target {esc(r["tgt"].replace("target ", ""))}</div></div>')
    return '<div class="tiles">' + ''.join(out) + '</div>'


def results_table(s, inp):
    """Key results first (highlighted), then every state and the mass & energy check."""
    air = inp['fluid'] == 'air'
    f = lambda v, n=4: f'{v:.{n}g}'
    rows = [('hd', 'Key results', ''),
            ('key', 'Exit velocity V₂', f'{f(s.V2)} m/s'), ('key', 'Pressure rise P₂ − P₁', fmt_p(s.P2 - s.P1)),
            ('key', 'Pressure recovery Cp (ideal)', f'{s.Cp:.3f}  ({s.CpIdeal:.3f})'),
            ('key', 'Efficiency (with separation)', f'{100*s.etaEff:.1f} %'),
            ('key', 'Total pressure loss', f'{fmt_p(s.dP0)}  ({100*s.lossP:.1f} %)'),
            ('key', 'Length L', f'{s.L:.3f} m'), ('key', 'Mass flow ṁ', f'{f(s.mdot)} kg/s'),
            ('hd', 'Geometry', ''), ('', 'Shape', SHAPES[s.shape]['name']),
            ('', 'A₁ / A₂', f'{f(s.A1)} / {f(s.A2)} m²'), ('', 'Area ratio A₂/A₁', f'{s.AR:.3f}'),
            ('', 'Flow state, separation risk', f'{SEP_TXT[s.sep].lower()}, {RISK_TXT[s.riskLvl].lower()} ({100*s.risk:.0f} %)'),
            ('hd', 'States', ''), ('', 'Inlet: P₁, T₁, ρ₁, V₁', f"{f(inp['P1'])} kPa, {f(inp['T1'])} K, {f(s.rho1)} kg/m³, {f(inp['V1'])} m/s"),
            ('', 'Exit: P₂, T₂, ρ₂, V₂', f'{f(s.P2, 6)} kPa, {f(s.T2, 6)} K, {f(s.rho2)} kg/m³, {f(s.V2)} m/s'),
            ('', 'Total pressure P₀₁ → P₀₂', f'{f(s.P01, 6)} → {f(s.P02, 6)} kPa')]
    if air:
        rows.append(('', 'Inlet Mach number', f'{s.Ma1:.3f}'))
    rows += [('hd', 'Conservation check (SSSF)', ''),
             ('', 'Mass: |ρ₂A₂V₂ − ṁ| / ṁ', f'{s.massErr:.1e}'),
             ('', 'Energy: ṁ(h₂−h₁) + ṁ(V₂²−V₁²)/2', f'{fmt_w(s.Hdot)} + ({fmt_w(s.KEdot)}) = {s.Hdot + s.KEdot:.1e} kW'),
             ('', 'Energy residual (relative)', f'{s.energyErr:.1e}'),
             ('', 'Entropy generation Ṡgen ≥ 0', f'{1000*s.Sgen:.4g} W/K'),
             ('', 'Mass and energy conserved', '<span class="pass">Pass</span>' if s.conserved else '<span class="fail">Fail</span>')]
    body = ''.join(f'<tr class="{c}"><td>{a}</td><td class="v">{b}</td></tr>' if c != 'hd'
                   else f'<tr class="hd"><td colspan="2">{a}</td></tr>' for c, a, b in rows)
    return f'<table class="res">{body}</table>', rows


RISK_WORD = ['Low', 'Moderate', 'High', 'Separated']


def readout_html(s, lmax, nMet):
    """Instrument strip: Cp first (the number the whole lab is about), the supporting numbers, the standards
    count, then the separation-risk gauge with the onset marked."""
    sc, _ = diffuser_score(s, lmax)
    rl = s.riskLvl
    msg = ['The boundary layer stays attached with margin to spare.',
           f'Close to the {s.onset:g}° onset for a {s.shape} diffuser. Little margin left.',
           f'Separation warning: {s.theta:.1f}° is past the {s.onset:g}° onset, the boundary layer is lifting off the wall.',
           f'Flow separated: {s.theta:.1f}° is past {s.full:g}°. Backflow at the walls, pressure recovery lost.'][rl]
    cells = [('ΔP = P₂ − P₁', fmt_p(s.P2 - s.P1), f'of ½ρV₁² = {fmt_p(s.qd)}'),
             ('Velocity', f'{s.V1:.3g} → {s.V2:.3g}', 'm/s, inlet to exit'),
             ('Area ratio', f'{s.AR:.2f} : 1', SHAPES[s.shape]['name']),
             ('Length', f'{s.L:.3f} m', f'half-angle {s.theta:.1f}°'),
             ('Diffuser score', f'{sc:.0f}', f'of 100 (L ≤ {lmax:g} m)' if s.L <= lmax else 'too long: 0')]
    cell = ''.join(f'<div class="ro"><div class="k">{a}</div><div class="v">{b}</div><div class="d">{c}</div></div>'
                   for a, b, c in cells)
    segs = ''.join(f'<span class="{"on" if i < nMet else ""}"></span>' for i in range(8))
    onset = 100 * (0.4 * s.onset) / (s.full - 0.6 * s.onset)
    return (f'<div class="strip"><div class="cp"><div class="k">Pressure recovery C<sub>p</sub></div>'
            f'<div class="v">{s.Cp:.3f}</div><div class="d">ideal limit {s.CpIdeal:.3f}</div></div>'
            f'<div class="ros">{cell}</div>'
            f'<div class="std"><div class="k">Standards met</div><div class="v">{nMet}<small> / 8</small></div>'
            f'<div class="segs">{segs}</div></div></div>'
            f'<div class="risk r{rl}"><div class="rl">Separation risk <b>{RISK_WORD[rl]}</b></div>'
            f'<div class="rbar"><span style="width:{max(2, 100*s.risk):.0f}%"></span>'
            f'<i style="left:{onset:.0f}%"><em>onset {s.onset:g}°</em></i></div>'
            f'<div class="rm">{esc(msg)}</div></div>')


def lab_view(std, brief_title, brief_body, lmax=None):
    inp = current_inputs()
    key = key_of(inp)
    s = solve(key)
    msgs, lev = check_limits(inp, s)
    if brief_title:
        card(brief_title, brief_body, 'brief')
    if not s.ok:
        st.error('No exit state exists for these inputs: the solver found no exit velocity. '
                 'Lower the inlet velocity or change the area ratio.')
        return inp, s
    if lev == 2:
        st.error(' '.join(m for m, l in msgs if l == 2))
    R, nMet = rate_design(s, std)
    nums = {r['key']: r['num'] for r in R}
    last = ss.get('last')                                     # "what changed" line and tile arrows
    if last is not None and last['key'] != key:
        ss.change = dict(text=change_text(last['inp'], inp, last['s'], s),
                         d={k: nums[k] - last['nums'][k] for k in nums})
    if last is None or last['key'] != key:
        ss.last = dict(key=key, inp=inp, s=s, nums=nums)
    if nMet == 8 and ss.get('celebrated') != key:
        ss.celebrated = key
        st.toast('Design approved: all 8 standards met.', icon=':material/task_alt:')
    st.markdown(readout_html(s, lmax or std['L'], nMet), unsafe_allow_html=True)
    if ss.get('change'):
        st.markdown(f'<div class="change">{ss.change["text"]}</div>', unsafe_allow_html=True)

    # ---- The live picture: the centre of the lab ----
    with st.container(border=True, key='flowbox'):
        q1, q2, _ = st.columns([1.1, 1, 1.4])
        cb = q1.segmented_control('Color the flow by', ['Velocity', 'Pressure'], key='colorby', required=True,
                                  default='Velocity', help='Velocity: light = fast, dark = slow or backward. '
                                  'Pressure: light = high, dark = low.')
        pal = q2.selectbox('Palette', list(vz.PALETTES), key='palette')
        plot(flow_fig(key, cb or 'Velocity', pal), key='flow')
        caption('Press <b>Start flow</b>. Arrows and particles travel at the local speed: long and fast at the inlet, '
                'short and slow at the exit, because the area grows and the pressure rises. If the wall is too steep, '
                'the flow leaves the wall at the magenta ✕ and the arrows near the wall turn and move backward. '
                'That is flow separation.')

    x, Va, Pa, P0a = axial(key)
    th, e, cp = perf(key)
    tabs = st.tabs([f'Standards ({nMet}/8)', 'Along the duct', 'Angle sweep', 'Exit profile', 'Energy budget',
                    'Results and export'])
    with tabs[0]:
        st.markdown(tiles_html(R, ss.get('change', {}).get('d') if ss.get('change') else None), unsafe_allow_html=True)
        st.markdown('<div class="legend"><span class="l0"></span>meets the standard <span class="l1"></span>within 10 % '
                    '<span class="l2"></span>fails. Hover a tile for its meaning. Arrows show the change since your '
                    'last move.</div>', unsafe_allow_html=True)
        notes = [m for m, l in msgs if l == 1 and 'SEPARATION' not in m.upper() and 'separation' not in m]
        for m in notes:
            st.warning(m)
    with tabs[1]:
        plot(vz.fig_axial(s, x, Va, Pa, P0a), key='axial')
        caption('As the area grows the flow slows (teal) and the static pressure rises (amber). The drop of the '
                'dashed total-pressure line between inlet and exit is the pressure lost.')
    with tabs[2]:
        plot(vz.fig_perf(s, th, e, cp), key='perf')
        caption(f'Your area ratio at every wall angle. Below {s.onset:g}° the flow is attached; past {s.full:g}° it '
                'separates and both efficiency and Cp fall. The star is your design.')
    with tabs[3]:
        plot(vz.fig_exit(s), key='exit')
        caption('Exit velocity divided by the average. Flat, near 1, is an even flow for the next component. '
                'Below 0 is backflow caused by separation.')
    with tabs[4]:
        plot(vz.fig_energy(s), key='energy')
        caption('The energy equation: kinetic energy given up becomes pressure (green) or heat (red). '
                'A better diffuser makes the red band thinner.')
    with tabs[5]:
        tbl, rows = results_table(s, inp)
        st.markdown(tbl, unsafe_allow_html=True)
        import re
        clean = lambda t: re.sub('<[^>]*>', '', t)
        df = pd.DataFrame([(clean(a), clean(b)) for c, a, b in rows if c != 'hd'], columns=['quantity', 'value'])
        st.write('')
        e1, e2, e3, e4 = st.columns(4)
        dl = dict(icon=':material/download:', width='stretch')
        e1.download_button('Results (CSV)', df.to_csv(index=False).encode('utf-8'), 'diffuser_results.csv',
                           'text/csv', **dl)
        e2.download_button('Angle sweep (CSV)', pd.DataFrame(dict(theta_deg=th, efficiency=e, Cp=cp))
                           .to_csv(index=False).encode('utf-8'), 'performance_vs_angle.csv', 'text/csv', **dl)
        e3.download_button('Along the duct (CSV)', pd.DataFrame(dict(x_m=x, V_mps=Va, P_kPa=Pa, P0_kPa=P0a))
                           .to_csv(index=False).encode('utf-8'), 'along_duct.csv', 'text/csv', **dl)
        e4.download_button('Flow animation (HTML)', flow_html(key, cb or 'Velocity', pal), 'flow_picture.html',
                           'text/html', **dl)
        caption('Every graph also has a camera button at its top right that saves it as a PNG.')
    return inp, s


# ---------------------------------------------------------------------------------------------
# PAGES
# ---------------------------------------------------------------------------------------------
def demo_key():
    """The Sandbox starting design (air, 20 m/s, 2 : 1, conical, 4°) for the live picture on the home page."""
    d = APPLICATIONS[0]['set']
    return key_of(dict(fluid=d['fluid'], shape=d['shape'], D1=d['D1'] / 100, D2=d['D1'] * np.sqrt(d['AR']) / 100,
                       theta=d['theta'], V1=d['V1'], P1=d['P1'], T1=d['T1'], eta=d['eta']))


def way(page, text):
    """A path into the lab: page link + one sentence on what you do there."""
    with st.container(key=f'way_{page}'):
        st.page_link(PG[page], label=PAGE_INFO[page][0], icon=PAGE_INFO[page][1])
        st.markdown(f'<p class="way-t">{text}</p>', unsafe_allow_html=True)


def page_menu():
    c1, c2 = st.columns([1.05, 1.5], gap='large', vertical_alignment='center')
    with c1:
        st.markdown('<div class="hero"><h1><span class="l1">Slow the flow.</span>'
                    '<span class="l2">Raise the pressure.</span></h1>'
                    '<p>A diffuser is a duct that widens. A subsonic flow entering it slows down, and the kinetic '
                    'energy it gives up becomes static pressure, unless the wall widens so fast that the flow '
                    'separates and the energy turns into heat. This lab lets you design one and watch it happen.</p>'
                    '</div>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        with b1, st.container(key='cta_main'):
            st.page_link(PG['tour'], label='Take the 2-minute tour', icon=':material/explore:', width='stretch')
        with b2, st.container(key='cta_alt'):
            st.page_link(PG['sandbox'], label='Open the sandbox', icon=':material/tune:', width='stretch')
    with c2:
        k = demo_key()
        plot(flow_fig(k, 'Velocity', 'Diffuser'), key='hero_flow')
        caption('Live model, not a video: air at 20 m/s through a 2 : 1 conical diffuser. Press Start flow.')
    with st.container(key='cta_mission'):
        st.page_link(PG['endeavour'], label='Play Mission Endeavour: fly STS-134 to orbit and design its diffusers',
                     icon=':material/rocket:', width='stretch')
    st.markdown('<h2 class="sec">Ways into the lab</h2>', unsafe_allow_html=True)
    w = st.columns(3, gap='large')
    with w[0]:
        way('missions', 'Ten scored missions, from reaching Cp = 0.60 to a final design under a building. '
                        'Each one teaches one idea: Bernoulli, separation, density, wall shape.')
    with w[1]:
        way('apps', 'Size a diffuser for a rocket propellant feed or an air-conditioning duct against eight '
                    'real performance standards.')
    with w[2]:
        way('sandbox', 'Change everything: fluid, shape, area ratio, angle and inlet state. Save two designs '
                       'and compare them.')
    st.markdown('<h2 class="sec">Reference</h2>', unsafe_allow_html=True)
    r = st.columns(4, gap='large')
    for col, (pg, tx) in zip(r, [('studies', 'Six parameter studies and what each result means.'),
                                 ('model', 'Every equation and assumption the model uses.'),
                                 ('validation', 'Eight pass/fail checks against textbook and hand results.'),
                                 ('compare', 'Designs A and B side by side.')]):
        with col:
            way(pg, tx)


TOUR = [
    ('Nozzle or diffuser?',
     'This lab models a <b>subsonic diffuser</b>: a duct whose area grows. In subsonic flow a bigger area means a '
     'slower flow, and the kinetic energy the flow gives up becomes <b>higher static pressure</b>.<br><br>'
     'A <b>nozzle</b> does the opposite: the area shrinks, the flow speeds up and the pressure drops. A rocket engine '
     'pushes its exhaust out through a convergent-divergent nozzle, which is a different device. Here the inlet Mach '
     'number stays below 1.'),
    ('Where diffusers are used',
     '<b>Rocket engine propellant feed.</b> After the turbopump the liquid propellant moves fast. A diffuser slows it '
     'and raises its pressure before the injector. It must be short and light, and give the injector an even flow.<br><br>'
     '<b>Air-conditioning duct.</b> Cooled air leaves the duct fast. A diffuser slows it so the room outlet is quiet '
     'with no drafts, while wasting little fan pressure. Space above the ceiling limits its length.<br><br>'
     'Each application <b>fixes some inputs</b> (listed in the sidebar under "Fixed") and sets <b>performance '
     'standards</b>. Your job is to choose the shape, area ratio and wall angle that pass all eight.'),
    ('The physics', None),
    ('What each control does',
     '<b>Shape</b>: conical, rectangular (square duct, four flat walls) or curved (trumpet). Each separates at a '
     'different angle: rectangular 4°, conical 5°, curved 7° mean angle.<br>'
     '<b>Area ratio A₂/A₁ up</b>: exit speed down, pressure up (ideal Cp = 1 − 1/AR²), diffuser longer.<br>'
     '<b>Half-angle θ up</b>: diffuser shorter, but past the onset the flow separates, so Cp and uniformity fall and '
     'losses grow.<br>'
     '<b>Inlet diameter or velocity up</b>: more mass flow and kinetic energy; the pressure rise grows with V₁².<br>'
     '<b>Efficiency</b>: quality of the diffuser while the flow is attached (1 = no losses).<br>'
     '<b>Inlet temperature up (air)</b>: density down (ρ = P₁/RT₁), so mass flow and pressure rise fall at the same '
     'speed. Higher P₁ does the opposite. Water density does not change.<br><br>'
     'Hover over any control or tile to see what it means. After each change, a line under the readout says what you '
     'changed and how the results moved.'),
    ('The readout and the eight standards',
     '<b>The strip at the top</b> shows C<sub>p</sub> first, because it is the number the whole lab is about, then the '
     'pressure rise, velocities, area ratio, length and overall score. Under it, the <b>separation-risk gauge</b> marks '
     'the onset angle for your shape.<br><br>'
     '<b>The Standards tab</b> rates eight indicators: velocity reduction, pressure recovery C<sub>p</sub>, efficiency, '
     'total-pressure loss, energy loss, outlet uniformity, length and flow state. Each tile is green when it meets its '
     'target, amber within 10 %, red when it fails. All eight green means the design is approved.'),
    ('Reading the picture and graphs',
     '<b>Live flow picture.</b> Colors show speed or pressure. The black arrows move with the flow: long and fast at '
     'the inlet, short and slow at the exit. White arrows show the velocity profile, slower near the walls. The magenta ✕ '
     'is the separation point. Press <b>Start flow</b>.<br><br>'
     '<b>Along the duct</b>: velocity falls while pressure rises; the drop of the dashed total-pressure line is the loss.<br>'
     '<b>Angle sweep</b>: efficiency and C<sub>p</sub> at every angle, your design starred.<br>'
     '<b>Exit profile</b>: close to 1 is an even flow; below 0 is backflow.<br>'
     '<b>Energy budget</b>: where the incoming kinetic energy goes.'),
    ('Where to start',
     'Open <b>Missions</b> and play them in order: each one introduces one idea and checks it with engineering '
     'criteria. Or open <b>Applications</b>, pick the rocket feed or the air-conditioning duct, and turn all eight '
     'standards green.<br><br><b>Hint:</b> start with a small angle and raise the area ratio until you reach the '
     'length limit.'),
]


def tour_go(i):
    ss.tour = int(np.clip(i, 0, len(TOUR) - 1))


def page_tour():
    i = ss.tour
    title, body = TOUR[i]
    header('Guided tour', 'Seven short steps: what a diffuser is, the physics, and how to read the lab.')
    nav, main = st.columns([1, 3.2], gap='large')
    with nav:
        for j, (tt, _) in enumerate(TOUR):
            st.button(f'{j+1}  {tt}', key=f'ts_{j}', on_click=tour_go, args=(j,), width='stretch',
                      type='primary' if j == i else 'tertiary')
    with main:
        st.markdown(f'<div class="tstep"><div class="ts">Step {i+1} of {len(TOUR)}</div><h2>{title}</h2></div>',
                    unsafe_allow_html=True)
        if i == 2:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown('**Mass balance (SSSF):** mass in = mass out')
                st.latex(r'\dot m=\rho_1A_1V_1=\rho_2A_2V_2')
                st.markdown('**Energy balance:** adiabatic, no shaft work')
                st.latex(r'h_1+\frac{V_1^2}{2}=h_2+\frac{V_2^2}{2}')
            with c2:
                st.markdown('**Pressure recovery coefficient:**')
                st.latex(r'C_p=\frac{P_2-P_1}{\tfrac12\rho_1V_1^2}')
                st.markdown('**Why the angle matters:** a gradual expansion keeps the flow attached. A steep wall makes '
                            'the flow separate: backflow forms and pressure is lost.')
        else:
            st.markdown(f'<div class="big">{body}</div>', unsafe_allow_html=True)
        if i == 0:
            plot(vz.fig_nozzle_vs_diffuser(), key='nz')
        if i == len(TOUR) - 1:
            c = st.columns(3)
            with c[0], st.container(key='cta_main_t'):
                st.page_link(PG['missions'], label='Start the missions', icon=':material/flag:', width='stretch')
            with c[1], st.container(key='cta_alt_t1'):
                st.page_link(PG['apps'], label='Design for an application', icon=':material/rocket_launch:',
                             width='stretch')
            with c[2], st.container(key='cta_alt_t2'):
                st.page_link(PG['sandbox'], label='Open the sandbox', icon=':material/tune:', width='stretch')
        st.write('')
        b1, _, b2 = st.columns([1, 3, 1])
        b1.button('Back', on_click=tour_go, args=(i - 1,), disabled=i == 0, icon=':material/arrow_back:',
                  width='stretch')
        b2.button('Next', on_click=tour_go, args=(i + 1,), disabled=i == len(TOUR) - 1, type='primary',
                  icon=':material/arrow_forward:', icon_position='right', width='stretch')


def std_table(std):
    return (f"velocity reduction ≥ {std['velRed']} %, Cp ≥ {std['Cp']}, efficiency ≥ {std['eta']} %, "
            f"total-pressure loss ≤ {std['lossP']} %, energy loss ≤ {std['lossE']} %, uniformity ≥ {std['uniform']}, "
            f"length ≤ {std['L']} m, attached flow")


def show_3d(app_i):
    """Interactive 3-D view of the application with the player's current diffuser in place (scene3d.py)."""
    s = solve(key_of(current_inputs()))
    if not s.ok:
        return
    with st.expander('3D view: where the diffuser sits in a ' + ('rocket engine' if app_i == 1 else
                     'building\'s air-conditioning system'), expanded=True):
        nMet = rate_design(s, APPLICATIONS[app_i]['std'])[1]          # the final mission unlocks at 8 of 8
        html = scene3d.html_rocket(s, nMet) if app_i == 1 else scene3d.html_ac(s, nMet)
        components.html(html, height=690 if app_i == 1 else 670)
        caption('Drag to rotate and see every side, scroll to zoom, right-drag to move, double-click to reset. '
                'The glowing cyan diffuser updates as you change the shape, area ratio and wall angle; the particles '
                'are the fluid, colored by speed, and slow down as they pass through it. '
                '<b>Final mission:</b> meet all 8 standards to unlock the ' +
                ('rocket LAUNCH.' if app_i == 1 else 'heat-wave rescue.'))


def page_app():
    header('Design for an application', 'A real job with fixed inlet conditions and eight performance standards.')
    st.segmented_control('Application', [1, 2], key='app_sel', required=True, default=1,
                         format_func=lambda i: APPLICATIONS[i]['short'],
                         on_change=lambda: load_ctx(('app', ss.app_sel)))
    a = APPLICATIONS[ss.ctx[1]]
    show_3d(ss.ctx[1])
    lab_view(a['std'], a['name'],
             f"{a['info']}<br><br><b>Standards:</b> {std_table(a['std'])}.<br>"
             f"<b>Your job:</b> choose the shape, the area ratio A₂/A₁ and the wall half-angle θ. The fluid and inlet "
             f"are fixed.")


def page_sandbox():
    header('Sandbox', 'Every input is yours. Change one thing at a time and watch how the flow responds.')
    lab_view(FREE_STD, None, None)
    caption(f'Sandbox standards (general good practice): {std_table(FREE_STD)}.')


def check_level():
    i = ss.ctx[1]
    c = CHALLENGES[i]
    inp = current_inputs()
    mem = ss.ch_mem[c['id']]
    if 'predict' in c:
        mem['predict'] = ss.get('pred_' + c['id'])
    if 'quiz' in c:
        ans = ss.get('quiz_' + c['id'])
        mem['answer'] = c['quiz']['options'].index(ans) if ans in c['quiz']['options'] else None
    ok, score, rep = c['check'](inp, solve(key_of(inp)), mem)
    ss.ch_result = dict(level=i, key=key_of(inp), ok=ok, score=score, rep=rep)
    ss.best[c['id']] = max(ss.best[c['id']], score)
    if ok:
        ss.passed.add(c['id'])


def pick_level(i):
    ss.ch_sel = i
    load_ctx(('ch', i))


def mission_track():
    """The ten missions are a sequence, so they are drawn as a numbered track: done, current, to do."""
    n = len(ss.passed)
    cur = ss.ctx[1]
    css = ''.join(f'.st-key-ms_{j} button{{{"" if CHALLENGES[j]["id"] not in ss.passed else "background:var(--flow);color:var(--ink);border-color:var(--flow);"}}}'
                  for j in range(len(CHALLENGES)))
    st.markdown(f'<style>{css}.st-key-ms_{cur} button{{box-shadow:0 0 0 3px var(--ink),0 0 0 5px var(--press)}}</style>'
                f'<div class="trackhead"><span>{n} of {len(CHALLENGES)} passed</span>'
                f'<div class="bar"><span style="width:{100*n/len(CHALLENGES):.0f}%"></span></div></div>',
                unsafe_allow_html=True)
    with st.container(key='track'):
        cols = st.columns(len(CHALLENGES), gap='small')
        for j, (col, c) in enumerate(zip(cols, CHALLENGES)):
            with col:
                done = c['id'] in ss.passed
                st.button('✓' if done and j != cur else str(j + 1), key=f'ms_{j}', on_click=pick_level, args=(j,),
                          help=f"Mission {j+1}: {c['name']} ({c['concept']})")
                st.markdown(f'<div class="tname{" cur" if j == cur else ""}">{esc(c["name"].replace("Final Mission: ", ""))}</div>',
                            unsafe_allow_html=True)


def runs_panel(c, mem):
    """Comparison missions: table + bars of the stored runs (per fluid or per shape)."""
    runs = mem.get('runs', {})
    if not runs:
        return
    if c['runs_by'] == 'fluid':
        order = [k for k in ('water', 'air') if k in runs]
        names = {'water': 'Water', 'air': 'Air'}
        colors = {'water': vz.CY, 'air': vz.PK}
    else:
        order = [k for k in SHAPE_KEYS if k in runs]
        names = {k: SHAPES[k]['name'] for k in SHAPE_KEYS}
        colors = dict(conical=vz.CY, rectangular=vz.VI, curved=vz.PK)
    df = pd.DataFrame([(names[k], f"{runs[k]['Cp']:.3f}", fmt_p(runs[k]['dP'] / 1000), f"{runs[k]['rho']:.4g}",
                        f"{runs[k]['mdot']:.3g}", f"{runs[k]['V2']:.3g}", f"{runs[k]['Ma']:.3f}", f"{runs[k]['L']:.3f}",
                        f"{100*runs[k]['eta']:.0f} %", SEP_TXT[runs[k]['sep']]) for k in order],
                      columns=['run', 'Cp', 'ΔP', 'ρ₁ (kg/m³)', 'ṁ (kg/s)', 'V₂ (m/s)', 'Mach₁', 'L (m)',
                               'efficiency', 'flow'])
    st.dataframe(df, hide_index=True, width='stretch')
    if len(order) > 1:
        plot(vz.fig_runs([names[k] for k in order], [runs[k] for k in order], [colors[k] for k in order],
                         log=c['runs_by'] == 'fluid'),
             key='runs_' + c['id'])
        if c['runs_by'] == 'fluid' and len(order) == 2:
            w, a = runs['water'], runs['air']
            caption(f"Pressure rise ratio water/air = {w['dP']/a['dP']:.0f}× · density ratio = {w['rho']/a['rho']:.0f}× · "
                    f"Cp difference = {abs(w['Cp']-a['Cp']):.4f}. Same geometry and speed → same Cp; ΔP follows ρ.")


def crit_html(rep):
    items = ''.join(f'<li class="{"ok" if m else "no"}"><span class="material-symbols-rounded">'
                    f'{"check_circle" if m else "cancel"}</span><span>{txt}</span></li>' for txt, m in rep)
    return f'<ul class="crit">{items}</ul>'


def page_challenges():
    header('Missions', 'Ten scored missions, played in order. Each one isolates one idea that makes or breaks a '
                       'real diffuser, and scores you with engineering criteria only.')
    mission_track()
    i = ss.ctx[1]
    c = CHALLENGES[i]
    mem = ss.ch_mem[c['id']]
    lmax = FINAL_LMAX if c['id'] == 'final' else FREE_STD['L']
    left, right = st.columns([1.55, 1], gap='large')
    with left:
        st.markdown(f'<div class="mhead"><span class="mnum">Mission {i+1} of {len(CHALLENGES)}</span>'
                    f'<h2>{esc(c["name"])}</h2><span class="chip2">{esc(c["concept"])}</span></div>'
                    f'<div class="mbrief">{c["brief"]}</div>', unsafe_allow_html=True)
        caption('Only the inputs you may change appear in the sidebar. Design, then check your result.')
    with right:
        with st.container(border=True, key='taskbox'):
            if 'predict' in c:
                pr = c['predict']
                st.number_input(f"{pr['label']} ({pr['unit']})", min_value=0.0, value=None, step=1.0,
                                key='pred_' + c['id'], help=pr['help'], placeholder='Type your number')
            if 'quiz' in c:
                st.radio(c['quiz']['q'], c['quiz']['options'], index=None, key='quiz_' + c['id'])
            st.button('Check result', on_click=check_level, type='primary', icon=':material/fact_check:',
                      width='stretch')
            r = ss.get('ch_result')
            if r and r['level'] == i:
                st.markdown(f'<div class="score {"pass" if r["ok"] else ""}"><div class="sv">{r["score"]}'
                            f'<small>/100</small></div><div class="sl">{"Mission passed" if r["ok"] else "Not yet"}'
                            f'<span>best {ss.best[c["id"]]}</span></div></div>' + crit_html(r['rep']),
                            unsafe_allow_html=True)
                if 'quiz' in c and mem.get('answer') is not None:
                    good = mem['answer'] == c['quiz']['answer']
                    (st.success if good else st.error)(c['quiz']['why'] if good else 'Not quite. Compare the Cp and '
                                                       'ΔP columns of your runs and try again.')
                if 'runs_by' not in c and r['key'] != key_of(current_inputs()):
                    st.info('You changed the design since this check. Check again to update the score.')
                if c['id'] == 'bern' and r['ok']:
                    st.info('Bernoulli is the energy equation for loss-free incompressible flow: P + ½ρV² stays '
                            'constant, so every pascal of dynamic pressure given up appears as static pressure. '
                            'Set η below 1 in the Sandbox to see the total pressure drop: that drop is the loss.')
            else:
                st.markdown('<p class="hint">Your score and the criteria you met will appear here.</p>',
                            unsafe_allow_html=True)
    if 'runs_by' in c:
        runs_panel(c, mem)
    inp = current_inputs()
    s = solve(key_of(inp))
    if c['id'] == 'combo' and c['id'] in ss.passed and s.ok:
        k = key_of(inp)
        best, bt, bar = combo_best(k)
        ar, th, cp, L = design_map(k, 0.40)
        plot(vz.fig_design_map(ar, th, cp, L, 0.40, (inp['theta'], s.AR), (bt, bar)), key='dmap')
        caption('The best design in a fixed length sits right on the length limit and right at the separation onset: '
                'a steeper wall buys a bigger area ratio until the separation penalty outweighs it. Real optimum '
                'diffusers are also designed close to their first-stall line.')
    if c['id'] == 'final' and ss.get('ch_result', {}).get('level') == i and s.ok:
        sc, pts = diffuser_score(s, FINAL_LMAX)
        f1, f2 = st.columns([1.2, 1], gap='large')
        with f1:
            plot(vz.fig_score(pts, SCORE_PARTS, sc), key='score')
        with f2:
            if c['id'] in ss.passed:
                bf = final_best(key_of(inp))
                rows = ''.join(f"<tr><td>{SHAPES[k]['name']}</td><td class='v'>{v[0]:.1f}</td>"
                               f"<td class='v'>{v[2]:.2f} : 1 at {v[1]:.2f}°</td></tr>" for k, v in bf.items())
                st.markdown('<h4 class="sub">Best possible score per shape</h4>'
                            f'<table class="res"><tr class="hd"><td>Shape</td><td>Score</td><td>Design</td></tr>{rows}'
                            '</table>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="card"><h4>How the score works</h4><p>' + '<br>'.join(
                    f'<b>{lab}</b> ({m} points): {esc(d)}' for _, lab, m, d in SCORE_PARTS) +
                    '<br>Longer than 0.60 m scores 0. Pass at 92.</p></div>', unsafe_allow_html=True)
    st.markdown('<h2 class="sec">Your diffuser</h2>', unsafe_allow_html=True)
    lab_view(FREE_STD, None, None, lmax)


def page_compare():
    header('Compare designs', 'Two saved designs side by side: every indicator, the targets, and where each '
                              'one builds its pressure.')
    A, B = ss.cmp['A'], ss.cmp['B']
    if not (A and B):
        st.markdown('<div class="empty"><span class="material-symbols-rounded">compare_arrows</span>'
                    '<h3>Save two designs to compare them</h3><p>On the Sandbox, Applications or Missions page, use '
                    '<b>Save as A</b> and <b>Save as B</b> at the bottom of the sidebar. '
                    f"Saved so far: A {'yes' if A else 'not yet'}, B {'yes' if B else 'not yet'}.</p></div>",
                    unsafe_allow_html=True)
        with st.container(key='cta_alt_cmp'):
            st.page_link(PG['sandbox'], label='Open the sandbox', icon=':material/tune:')
        return
    sA, sB = solve(key_of(A['inp'])), solve(key_of(B['inp']))
    RA, nA = rate_design(sA, A['std'])
    RB, nB = rate_design(sB, B['std'])
    c1, c2 = st.columns(2)
    for col, n, d, s, R, nm in ((c1, 'A', A, sA, RA, nA), (c2, 'B', B, sB, RB, nB)):
        with col:
            i = d['inp']
            card(f'Design {n}: {d["ctx"]}',
                 f"{i['fluid']}, {SHAPES[i.get('shape', 'conical')]['name']}, D₁ {100*i['D1']:.3g} cm, "
                 f"A₂/A₁ {(i['D2']/i['D1'])**2:.2f}, θ {i['theta']:.1f}°, V₁ {i['V1']:.3g} m/s, "
                 f"P₁ {i['P1']:.0f} kPa, T₁ {i['T1']:.0f} K, η {i['eta']:.2f}<br><b>{nm} of 8 standards met</b>")
    rows = [('Exit velocity V₂ (m/s)', sA.V2, sB.V2, False), ('Pressure rise (kPa)', sA.P2 - sA.P1, sB.P2 - sB.P1, True),
            ('Cp', sA.Cp, sB.Cp, True), ('Efficiency (%)', 100 * sA.etaEff, 100 * sB.etaEff, True),
            ('Total P loss (% of ½ρV₁²)', 100 * sA.lossP, 100 * sB.lossP, False),
            ('Energy loss (% of KE in)', 100 * sA.lossE, 100 * sB.lossE, False),
            ('Outlet uniformity', sA.uniform, sB.uniform, True), ('Length (m)', sA.L, sB.L, False),
            ('Mass flow (kg/s)', sA.mdot, sB.mdot, None), ('Entropy gen. (W/K)', 1000 * sA.Sgen, 1000 * sB.Sgen, False)]

    def better(a, b, up):
        if up is None or abs(a - b) < 1e-12:
            return '—'
        return 'A' if (a > b) == up else 'B'
    df = pd.DataFrame([(n, f'{a:.4g}', f'{b:.4g}', better(a, b, up)) for n, a, b, up in rows],
                      columns=['quantity', 'Design A', 'Design B', 'better'])
    st.dataframe(df, hide_index=True)
    labels = ['Vel. reduction', 'Cp', 'Efficiency', 'Low P loss', 'Low E loss', 'Uniformity', 'Short', 'Attached']

    def ratios(R):
        out = []
        for r in R[:7]:
            t = {'velRed': 'velRed', 'Cp': 'Cp', 'eta': 'eta', 'lossP': 'lossP', 'lossE': 'lossE',
                 'uniform': 'uniform', 'L': 'L'}[r['key']]
            tv = FREE_STD[t]
            v = r['num']
            out.append(min(1.6, v / tv if r['up'] else tv / max(v, 1e-9)))
        return out + [[1.0, 0.6, 0.2][int(R[7]['num'])]]
    c3, c4 = st.columns(2)
    with c3:
        plot(vz.fig_radar(['A', 'B'], [ratios(RA), ratios(RB)], labels), key='radar')
        caption('Each spoke = one indicator divided by its general target. Bigger shape = better design.')
    with c4:
        xa, _, Pa, _ = axial(key_of(A['inp']))
        xb, _, Pb, _ = axial(key_of(B['inp']))
        plot(vz.fig_compare_axial([('A', xa, Pa), ('B', xb, Pb)]), key='cmpax')
        caption('Static pressure from the inlet pipe to the exit pipe for both designs.')


def page_investigations():
    header('Investigations', 'Six parameter studies. Each changes one or two inputs and explains what the result means.')
    st.markdown('Baseline: water, D₁ = 10 cm → D₂ = 20 cm, θ = 4°, V₁ = 5 m/s, P₁ = 101 kPa, η = 0.9.')
    d = studies()
    t = st.tabs(['Angle and efficiency', 'Outlet diameter', 'Water vs air', 'Where the KE goes',
                 'Entropy', 'Temperature (air)'])
    cols = [vz.CY, vz.PK, vz.AM, vz.GR, vz.VI]
    with t[0]:
        th, cps = d['i1']
        plot(vz.fig_lines('Inv. 1: pressure recovery vs wall angle', 'One curve per set efficiency',
                          'wall half-angle θ (deg)', 'Cp', th,
                          [(f'η = {e:.1f}', y, c, 'solid') for (e, y), c in zip(cps.items(), cols)], vline=(5, 'separation starts')))
        card('What it shows', 'Below 5° every curve is flat: the flow stays attached and Cp is set only by the area '
             'ratio and the efficiency. Past 5° separation cuts the efficiency 5 % per degree, so Cp falls for every η. '
             '<b>Lesson:</b> a better-quality diffuser cannot make up for a wall that is too steep.')
    with t[1]:
        D2, V2, dP, L = d['i2']
        plot(vz.fig_lines('Inv. 2: effect of the outlet diameter', 'Pressure rise (left) and length (right)',
                          'outlet diameter D₂ (cm)', 'pressure rise ΔP (kPa)', D2, [('ΔP', dP, vz.PK, 'solid')],
                          secondary=('length L', L, vz.AM, 'dash', 'length L (m)')))
        plot(vz.fig_lines('Exit velocity vs outlet diameter', 'Mass balance: V₂ = V₁(D₁/D₂)²', 'outlet diameter D₂ (cm)',
                          'V₂ (m/s)', D2, [('V₂', V2, vz.CY, 'solid')], height=320))
        card('What it shows', 'The exit speed falls with the square of the diameter (mass balance). The pressure rise '
             'grows quickly at first and then levels off, because almost all the kinetic energy is already recovered, '
             'while the length keeps growing linearly. <b>Lesson:</b> past a point, a bigger outlet only adds length.')
    with t[2]:
        V, cpa, cpw = d['i3']
        plot(vz.fig_lines('Inv. 3: compressibility (air) vs incompressible', 'Air at 300 K, same geometry',
                          'inlet velocity V₁ (m/s)', 'Cp', V, [('air', cpa, vz.CY, 'solid')], hline=(cpw, 'incompressible (water)')))
        card('What it shows', 'At low speed air behaves like an incompressible fluid and gives the same Cp. As V₁ rises, '
             'the air is compressed as it slows (its density rises), so the exit velocity drops further and Cp grows above '
             'the incompressible value. <b>Lesson:</b> compressibility matters at high speed (Mach above about 0.3).')
    with t[3]:
        E, dP, dT = d['i4']
        plot(vz.fig_lines('Inv. 4: efficiency splits KE into pressure and heat', 'Pressure rise (left) and water heating (right)',
                          'efficiency η', 'pressure rise ΔP (kPa)', E, [('ΔP', dP, vz.PK, 'solid')],
                          secondary=('T₂ − T₁', dT, vz.RD, 'dash', 'temperature rise (mK)')))
        card('What it shows', 'The kinetic energy given up is fixed by the area ratio. A higher efficiency turns more of '
             'it into pressure and less into internal energy (heat). The temperature rise is tiny (mK) but it is the '
             'energy that was lost. <b>Lesson:</b> energy is conserved; efficiency only decides its form.')
    with t[4]:
        th, sg = d['i5']
        plot(vz.fig_lines('Inv. 5: entropy generation vs wall angle', 'Second-law view of separation, one curve per speed',
                          'wall half-angle θ (deg)', 'Ṡgen (W/K)', th,
                          [(f'V₁ = {v} m/s', y, c, 'solid') for (v, y), c in zip(sg.items(), cols)], vline=(5, 'separation starts')))
        card('What it shows', 'Entropy generation is always positive (second law) and jumps once the flow separates. '
             'It grows quickly with speed because the lost kinetic energy grows with V₁². '
             '<b>Lesson:</b> separation is irreversibility you can see.')
    with t[5]:
        T, rho, md, dP = d['i6']
        plot(vz.fig_lines('Inv. 6: inlet temperature changes the air density', 'Air at 100 m/s, P₁ = 101 kPa, same geometry',
                          'inlet temperature T₁ (K)', 'density ρ₁ (kg/m³)', T, [('ρ₁', rho, vz.CY, 'solid')],
                          secondary=('mass flow ṁ', md, vz.AM, 'dash', 'mass flow ṁ (kg/s)')))
        plot(vz.fig_lines('Pressure rise vs inlet temperature', 'Same speed, hotter air carries less dynamic pressure',
                          'inlet temperature T₁ (K)', 'pressure rise ΔP (kPa)', T, [('ΔP', dP, vz.PK, 'solid')], height=320))
        card('What it shows', 'From the ideal-gas law ρ = P/(RT), hotter air is less dense. At the same speed and area, '
             'the mass flow ṁ = ρAV falls with it, and so does the dynamic pressure ½ρV², which is what the diffuser '
             'turns into pressure. <b>Lesson:</b> a hot day means less mass flow and less pressure recovery. '
             'Water density does not change with temperature in this model.')


def page_model():
    header('Model and equations', 'Every balance, property and assumption behind the numbers in this lab.')
    c1, c2 = st.columns(2)
    with c1:
        st.subheader('Control volume (SSSF)')
        st.markdown('One inlet, one exit, steady state. Adiabatic (Q = 0), no shaft work (W = 0), '
                    'potential-energy change neglected.')
        st.latex(r'\dot m=\rho_1A_1V_1=\rho_2A_2V_2')
        st.latex(r'0=\dot m\left[(h_2-h_1)+\frac{V_2^2-V_1^2}{2}\right]')
        st.subheader('Geometry')
        st.latex(r'A=\frac{\pi D^2}{4},\qquad L=\frac{D_2-D_1}{2\tan\theta}')
        st.subheader('Diffuser efficiency')
        st.latex(r'\eta=\frac{h_{2s}-h_1}{\tfrac{V_1^2-V_2^2}{2}}')
        st.markdown('Separation assumption: attached up to the onset angle (5° for a cone), then the efficiency drops '
                    '5 % per degree (floor 20 %).')
        st.latex(r'\eta_{eff}=k_{shape}\,\eta\cdot\max\!\left(0.2,\;1-0.05\,(\theta-\theta_{onset})\right)')
    with c2:
        st.subheader('Water (incompressible)')
        st.latex(r'V_2=V_1\frac{A_1}{A_2},\qquad P_2=P_1+\eta_{eff}\,\rho\,\frac{V_1^2-V_2^2}{2}')
        st.latex(r'T_2=T_1+\frac{(1-\eta_{eff})\,\frac{V_1^2-V_2^2}{2}}{c}')
        st.subheader('Air (ideal gas, constant specific heats)')
        st.latex(r'T_2=T_1+\frac{V_1^2-V_2^2}{2c_p},\qquad T_{2s}=T_1+\eta_{eff}\frac{V_1^2-V_2^2}{2c_p}')
        st.latex(r'P_2=P_1\left(\frac{T_{2s}}{T_1}\right)^{\frac{k}{k-1}},\qquad \rho=\frac{P}{RT}')
        st.markdown('ρ₂ depends on V₂, so V₂ is found numerically (Brent root finding) so that ρ₂A₂V₂ = ṁ.')
        st.subheader('Performance indicators')
        st.latex(r'C_p=\frac{P_2-P_1}{\tfrac12\rho_1V_1^2},\qquad C_{p,ideal}=1-\left(\frac{A_1}{A_2}\right)^2')
        st.latex(r'P_0=P+\frac{\rho V^2}{2}\;\text{(water)},\qquad P_0=P\left(1+\frac{V^2}{2c_pT}\right)^{\frac{k}{k-1}}\;\text{(air)}')
        st.latex(r'\dot S_{gen}=\dot m\,(s_2-s_1)\ \ge 0')
    st.subheader('Diffuser shapes and separation (simplified teaching model)')
    st.markdown('| shape | separation starts | fully separated | attached efficiency | length |\n|---|---|---|---|---|\n'
                '| 🔺 Conical | 5° | 8° | η | (D₂ − D₁)/(2 tan θ) |\n'
                '| ⬛ Rectangular (square, 4 flat walls) | 4° (corners) | 7° | 0.95 η | (a₂ − a₁)/(2 tan θ), a = √A |\n'
                '| 🎺 Curved (trumpet) | 7° (mean angle) | 11° | η | (D₂ − D₁)/(2 tan θ_mean) |')
    st.markdown('Past the onset the efficiency drops 5 % per degree (floor 20 %). The curved wall is shaped so the '
                'ideal static pressure rises at a constant rate (dP/dx = constant):')
    st.latex(r'\frac{V(x)^2}{V_1^2}=1-C_{p,ideal}\,\frac{x}{L}\;\Rightarrow\;R(x)=R_1\left(1-C_{p,ideal}\frac{x}{L}\right)^{-1/4}')
    st.markdown('**Separation risk** = (θ − 0.6·θ_onset)/(θ_full − 0.6·θ_onset), clipped to 0–1 '
                '(LOW below 80 % of the onset, MODERATE up to the onset, HIGH up to full separation, then SEPARATED).')
    st.subheader('Overall Diffuser Score (0–100)')
    st.markdown(' · '.join(f'**{lab}** {m} pts = {d}' for _, lab, m, d in SCORE_PARTS) +
                '. A design longer than the space available scores 0.')
    st.subheader('Properties used')
    st.markdown('Water: ρ = 998 kg/m³ (Table B.1.1), c = 4.18 kJ/kg·K (Table A.4). '
                'Air: cp = 1.004, cv = 0.717 kJ/kg·K, R = 0.287 kJ/kg·K, k = 1.40 (Table A.5); '
                'ideal-gas check with Tc = 132.5 K, Pc = 3770 kPa (Table A.2).')
    st.subheader('Assumptions and limits')
    st.markdown('- Steady, one-dimensional (average) flow at the inlet and exit.\n'
                '- Adiabatic, no work, no change in elevation.\n'
                '- Subsonic inlet (Mach < 1); no shocks.\n'
                '- Separation is modeled with the efficiency penalty above (shape-dependent limits); the flow picture '
                '(1/7-power velocity profile, separated jet and backflow) is **qualitative**, not CFD, but it carries '
                'the same mass flow as the 1-D model (Validation check 7).\n'
                '- Outlet uniformity is computed from the exit velocity profile of the picture.')


def page_validation():
    header('Validation', 'Eight quantitative checks of the model against textbook values, hand calculations and conservation laws.')
    st.markdown('Eight quantitative checks of the model. The same checks run from a terminal with '
                '`python run_validation.py`.')
    res = validation()
    n = sum(r['ok'] for r in res)
    st.markdown(f'<div class="vsum {"ok" if n == len(res) else ""}"><b>{n} of {len(res)}</b> checks pass</div>',
                unsafe_allow_html=True)
    for r in res:
        tag = '<span class="pass">Pass</span>' if r['ok'] else '<span class="fail">Fail</span>'
        st.markdown(f'<div class="card"><h4>{esc(r["name"])} · {tag}</h4><p>{esc(r["detail"])}</p></div>',
                    unsafe_allow_html=True)
    st.subheader('Live check of the current design')
    inp = current_inputs()
    s = solve(key_of(inp))
    c = st.columns(4)
    c[0].metric('Mass residual', f'{s.massErr:.1e}')
    c[1].metric('Energy residual', f'{s.energyErr:.1e}')
    c[2].metric('Entropy generation', f'{1000*s.Sgen:.3g} W/K')
    c[3].metric('Conserved', 'Pass' if s.conserved else 'Fail')


def design_summary():
    """Sidebar on reading pages: the design you were working on, and the way back to it."""
    s = solve(key_of(current_inputs()))
    kind = {'free': 'sandbox', 'app': 'applications', 'ch': 'missions'}[ss.ctx[0]]
    rows = [('Fluid', 'Air' if ss.in_fluid == 'air' else 'Water'), ('Shape', SHAPES[ss.in_shape]['name']),
            ('Area ratio', f'{s.AR:.2f} : 1'), ('Half-angle', f'{s.theta:.1f}°'),
            ('Cp', f'{s.Cp:.3f}' if s.ok else 'no solution'), ('Separation risk', RISK_WORD[s.riskLvl])]
    with st.sidebar:
        st.markdown('<div class="cp-head"><span>Your design</span></div><div class="fixed"><dl>' +
                    ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in rows) + '</dl></div>',
                    unsafe_allow_html=True)
        st.page_link(PG[{'sandbox': 'sandbox', 'applications': 'apps', 'missions': 'missions'}[kind]],
                     label=f'Back to the {kind}', icon=':material/arrow_back:')


# ---------------------------------------------------------------------------------------------
# NAVIGATION: top bar = where you are; sidebar = the instrument panel (lab pages only)
# ---------------------------------------------------------------------------------------------
def page_endeavour():
    endeavour_page.setup(plot=plot, key_of=key_of, tiles_html=tiles_html, caption=caption)
    endeavour_page.page()


PAGE_FN = dict(endeavour=page_endeavour, home=page_menu, tour=page_tour, sandbox=page_sandbox, apps=page_app, missions=page_challenges,
               compare=page_compare, studies=page_investigations, model=page_model, validation=page_validation)
for _id, (_title, _icon) in PAGE_INFO.items():
    PG[_id] = st.Page(PAGE_FN[_id], title=_title, icon=_icon, url_path=_id, default=_id == 'endeavour')
current = st.navigation({'': [PG[k] for k in ('endeavour', 'home', 'tour', 'sandbox', 'apps', 'missions', 'compare')],
                         'Reference': [PG[k] for k in ('studies', 'model', 'validation')]}, position='top')
cur_id = current.url_path or 'endeavour'
if ss.get('page') != cur_id:
    ss.page = cur_id
    on_nav(cur_id)
if cur_id in LAB_PAGES:
    control_panel()
elif cur_id not in ('home', 'endeavour'):
    design_summary()
current.run()
