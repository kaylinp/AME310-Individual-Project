"""VISUALS - Plotly figures for the lab (flow picture + animation, graphs, energy budget, gauges).
Only drawing here: every number comes from the physics modules."""
import base64
import io
import numpy as np
import plotly.graph_objects as go
from matplotlib import colormaps
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from plotly.subplots import make_subplots
from flow_field import flow_field
from shapes import wall, SHAPES, RISK_TXT

# Color palette shared with style.css
# CY = velocity / flow (teal), PK = pressure (amber), AM = reference lines and targets (neutral light)
CY, VI, PK, GR, AM, RD = '#45C4C9', '#9AA6F2', '#F0A946', '#66C28E', '#C9D4E2', '#E5584F'
BG, GRID, MUT, INK, TXT = '#18212D', 'rgba(148,163,184,0.14)', '#94A3B8', '#131B26', '#E6ECF3'
FONT = 'Archivo, "Segoe UI", "Helvetica Neue", Arial, sans-serif'
RISK_COL = [GR, '#E9C25B', '#F08A4B', RD]
# Default palette: dark (slow / low pressure) to light (fast / high pressure), passing through the brand teal.
# Lightness rises monotonically, so it reads correctly in grey scale too (unlike a rainbow map).
_STOPS = ['#16223F', '#1F4E79', '#2A8C9C', '#45C4C9', '#A8DCA0', '#F6E7A8']
_DIFF = LinearSegmentedColormap.from_list('diffuser', _STOPS)
PALETTES = {'Diffuser': (_DIFF, [[i / (len(_STOPS) - 1), c] for i, c in enumerate(_STOPS)]),
            'Viridis': ('viridis', 'Viridis'), 'Plasma': ('plasma', 'Plasma'), 'Turbo': ('turbo', 'Turbo')}
CFG = dict(displaylogo=False, modeBarButtonsToRemove=['lasso2d', 'select2d'],
           toImageButtonOptions=dict(format='png', scale=2, filename='diffuser_lab'))


def _fmtp(kpa):
    return f'{1000*kpa:.4g} Pa' if abs(kpa) < 1 else f'{kpa:.4g} kPa'


def style(fig, title, sub=None, height=380):
    """Dark 'lab' look for every figure; the subtitle says how to read the graph."""
    text = f'<b>{title}</b>' + (f'<br><span style="font-size:12px;color:{MUT}">{sub}</span>' if sub else '')
    fig.update_layout(template='plotly_dark', height=height,
                      title=dict(text=text, x=0.0, xanchor='left', y=0.97, yanchor='top', font=dict(size=15, family=FONT, color=TXT)),
                      margin=dict(l=60, r=30, t=78 if sub else 50, b=50),
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor=BG,
                      font=dict(family=FONT, color=TXT, size=12),
                      legend=dict(bgcolor='rgba(19,27,38,0.85)', bordercolor='rgba(148,163,184,0.25)', borderwidth=1),
                      hoverlabel=dict(bgcolor='#233041', bordercolor='#3A4B63', font=dict(size=12, family=FONT)))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor='rgba(148,163,184,0.3)')
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor='rgba(148,163,184,0.3)')
    return fig


def _wall(x, s):
    """Wall half-size along the duct (straight pipe, diffuser contour, straight pipe)."""
    return wall(s, x)[0]


def _arrows(x, y, dx, dy, color, width, head=0.32, ang=0.45):
    """Many arrows as one line trace (shaft + two head strokes each)."""
    xs, ys = [], []
    for xi, yi, ui, vi in zip(x, y, dx, dy):
        n = np.hypot(ui, vi)
        if not np.isfinite(n) or n < 1e-12:
            continue
        tx, ty, h = xi + ui, yi + vi, head * n
        bx, by = -ui / n, -vi / n                                     # unit vector pointing back
        h1 = (bx * np.cos(ang) - by * np.sin(ang), bx * np.sin(ang) + by * np.cos(ang))
        h2 = (bx * np.cos(-ang) - by * np.sin(-ang), bx * np.sin(-ang) + by * np.cos(-ang))
        xs += [xi, tx, None, tx + h * h1[0], tx, tx + h * h2[0], None]
        ys += [yi, ty, None, ty + h * h1[1], ty, ty + h * h2[1], None]
    return go.Scatter(x=xs, y=ys, mode='lines', line=dict(color=color, width=width),
                      hoverinfo='skip', showlegend=False)


def fig_flow(s, xa, Pa, color_by='Velocity', palette='Diffuser', n_frames=150, n_part=140):
    """Animated side view: colored field, walls, MOVING black flow arrows (length and speed = local velocity),
    inlet/exit profiles, separation marker and particles that move with the local velocity (START / PAUSE / STOP)."""
    cmap, cscale = PALETTES.get(palette, PALETTES['Diffuser'])
    cmap = colormaps[cmap] if isinstance(cmap, str) else cmap
    Lp = max(0.4 * s.L, s.D2)
    x0, x1 = -Lp, s.L + Lp
    R2 = s.D2 / 2
    th = 0.10 * R2                                                   # wall thickness (drawing only)
    # --- Colored field on a grid; points outside the walls are left empty ---
    xg, rg = np.linspace(x0, x1, 240), np.linspace(-R2, R2, 101)
    X, Y = np.meshgrid(xg, rg)
    E = Y / _wall(X, s)
    U, _, _, _ = flow_field(s, X, np.clip(E, -1, 1))
    if color_by == 'Pressure':
        Z, cbt, unit, sym, tags = np.interp(X, xa, Pa), 'static pressure (kPa)', 'kPa', 'P', ('Low P', 'High P')
    else:
        Z, cbt, unit, sym, tags = U, 'axial velocity (m/s)', 'm/s', 'u', ('Fast', 'Slow')
    Z = np.where(np.abs(E) <= 1, Z, np.nan)
    zmin, zmax = float(np.nanmin(Z)), float(np.nanmax(Z))
    if color_by != 'Pressure':
        zmin = min(0.0, zmin)                                        # keep backflow (negative) visible
    if zmax - zmin < 1e-9:
        zmin, zmax = zmin - 1e-3, zmax + 1e-3
    fig = go.Figure()
    # The colors are drawn as a background IMAGE, not a heatmap trace: Plotly redraws traces while the
    # particles move, and a heatmap would disappear during the animation. An image stays put.
    xf, rf = np.linspace(x0, x1, 900), np.linspace(-R2, R2, 300)
    XF, YF = np.meshgrid(xf, rf)
    EF = YF / _wall(XF, s)
    ZF = np.interp(XF, xa, Pa) if color_by == 'Pressure' else flow_field(s, XF, np.clip(EF, -1, 1))[0]
    rgba = cmap(np.clip((ZF - zmin) / (zmax - zmin), 0, 1))
    rgba[..., 3] = np.abs(EF) <= 1                                   # transparent outside the walls
    buf = io.BytesIO()
    Image.fromarray((255 * rgba[::-1]).astype(np.uint8)).save(buf, format='PNG')
    fig.add_layout_image(source='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(),
                         xref='x', yref='y', x=x0, y=R2, sizex=x1 - x0, sizey=2 * R2,
                         sizing='stretch', layer='below', xanchor='left', yanchor='top')
    # Invisible heatmap: gives the hover values (u or P at the mouse); color comes from the image
    fig.add_trace(go.Heatmap(x=xg, y=rg, z=Z, opacity=0, showscale=False, hoverongaps=False,
                             hovertemplate=f'x = %{{x:.3f}} m<br>r = %{{y:.3f}} m<br>{sym} = %{{z:.4g}} {unit}<extra></extra>'))
    # Color bar (one hidden point off the screen carries it)
    fig.add_trace(go.Scatter(x=[x0 - 10 * (x1 - x0)], y=[0], mode='markers', hoverinfo='skip', showlegend=False,
                             marker=dict(color=[zmin], colorscale=cscale, cmin=zmin, cmax=zmax, showscale=True,
                                         colorbar=dict(title=dict(text=cbt, side='right'), thickness=14))))
    # --- Steel walls ---
    xw = np.linspace(x0, x1, 240)
    rw = _wall(xw, s)
    for sg in (1, -1):
        fig.add_trace(go.Scatter(x=np.r_[xw, xw[::-1]], y=sg * np.r_[rw, rw[::-1] + th], fill='toself',
                                 fillcolor='#5B6B80', line=dict(color='#AFC0D3', width=1.2),
                                 hoverinfo='skip', showlegend=False))
    # --- Black arrows: seeded on a staggered grid; they are animated below (they MOVE with the flow) ---
    nxa, nea = 13, 5
    XA, EA = np.meshgrid(np.linspace(x0, x1, nxa, endpoint=False), np.linspace(-0.72, 0.72, nea))
    XA = XA + (np.arange(nea)[:, None] % 2) * 0.5 * (x1 - x0) / nxa                      # stagger the rows
    ax_, ae_ = XA.ravel(), EA.ravel()
    UA0 = flow_field(s, np.linspace(x0, x1, 200), np.zeros(200))[0]
    sc = 0.55 * (x1 - x0) / nxa / np.nanmax(np.abs(UA0))                                  # arrow length per m/s
    # --- White arrows: velocity profile across the inlet and exit (slow at the walls) ---
    ep = np.linspace(-0.95, 0.95, 11)
    for xp in (0.0, s.L):
        up, _, rp, _ = flow_field(s, np.full_like(ep, xp), ep)
        fig.add_trace(go.Scatter(x=[xp, xp], y=[-_wall(xp, s), _wall(xp, s)], mode='lines',
                                 line=dict(color='white', width=1, dash='dash'), hoverinfo='skip', showlegend=False))
        fig.add_trace(_arrows(np.full_like(rp, xp), rp, up * 0.25 * Lp / s.V1, 0 * up, 'white', 2.2))
    # --- Separation: jet edge (dashed magenta) and separation point (X) ---
    if s.sep > 0:
        xs_ = xw[xw > s.xSep]
        Rj = flow_field(s, xs_, np.ones_like(xs_))[3]
        for sg in (1, -1):
            fig.add_trace(go.Scatter(x=xs_, y=sg * Rj, mode='lines', line=dict(color='#ff3df2', width=2.5, dash='dash'),
                                     hoverinfo='skip', showlegend=False))
        Rs = _wall(s.xSep, s)
        fig.add_trace(go.Scatter(x=[s.xSep, s.xSep], y=[Rs, -Rs], mode='markers',
                                 marker=dict(symbol='x', size=16, color='#ff3df2', line=dict(width=2, color='white')),
                                 hovertemplate='separation point x = %{x:.3f} m<extra></extra>', showlegend=False))
        fig.add_annotation(x=s.xSep, y=-Rs - 1.4 * th, text='<b>Flow separation</b> (approx.)', showarrow=False,
                           font=dict(color='#ff3df2', size=13), yanchor='top')
    # --- Particles and black arrows: positions for every frame (backflow moves them backward) ---
    rng = np.random.default_rng(7)
    px, pe = rng.uniform(x0, x1, n_part), rng.uniform(-0.93, 0.93, n_part)
    step = (x1 - x0) / 70 / s.V1                     # at V1 a particle crosses the view in about 70 frames
    wrap = lambda q: np.where(q > x1, q - (x1 - x0), np.where(q < x0, q + (x1 - x0), q))
    fx, fy, gx, gy = [], [], [], []
    for k in range(n_frames):
        ramp = min(1.0, k / 20)                      # start-up: the flow speeds up over the first 20 frames
        u, _, r, _ = flow_field(s, px, pe)
        fx.append(np.round(px, 4))
        fy.append(np.round(r, 4))
        px = wrap(px + ramp * u * step)
        ua, va, ra, _ = flow_field(s, ax_, ae_)      # arrow: tail at the moving point, length = local speed
        tr = _arrows(ax_, ra, sc * ua, sc * va, 'black', 2)
        gx.append([None if v is None else round(v, 4) for v in tr.x])
        gy.append([None if v is None else round(v, 4) for v in tr.y])
        ax_ = wrap(ax_ + ramp * ua * step)
    fig.add_trace(go.Scatter(x=gx[0], y=gy[0], mode='lines', line=dict(color='rgba(0,0,0,0.92)', width=2.2),
                             hoverinfo='skip', showlegend=False))
    ia = len(fig.data) - 1
    fig.add_trace(go.Scatter(x=fx[0], y=fy[0], mode='markers', hoverinfo='skip', showlegend=False,
                             marker=dict(size=4.5, color='rgba(255,255,255,0.9)', line=dict(width=0.5, color='#0b1020'))))
    ip = len(fig.data) - 1
    fig.frames = [go.Frame(data=[go.Scatter(x=gx[k], y=gy[k]), go.Scatter(x=fx[k], y=fy[k])],
                           traces=[ia, ip], name=str(k)) for k in range(n_frames)]
    # --- Live readout and separation-risk warning inside the picture ---
    rl = s.riskLvl
    fig.add_annotation(xref='paper', yref='paper', x=0.01, y=0.02, xanchor='left', yanchor='bottom', showarrow=False,
                       text=(f'<b>Cp = {s.Cp:.3f}</b> · ΔP = {_fmtp(s.P2 - s.P1)} · A₂/A₁ = {s.AR:.2f} : 1 · '
                             f'{SHAPES[s.shape]["name"]} · <span style="color:{RISK_COL[rl]}"><b>separation risk '
                             f'{RISK_TXT[rl]}</b></span>'),
                       font=dict(size=13, color=TXT), bgcolor='rgba(19,27,38,0.88)', borderpad=5,
                       bordercolor=RISK_COL[rl], borderwidth=1.5)
    # --- Labels ---
    top = R2 + th
    fig.add_annotation(x=0, y=top * 1.12, text=f'<b>Inlet</b>  V₁ = {s.V1:.3g} m/s ⟶', showarrow=False,
                       xanchor='left', font=dict(size=13, color='#e6ecff'))
    fig.add_annotation(x=s.L, y=top * 1.12, text=f'<b>Exit</b>  V₂ = {s.V2:.3g} m/s (avg) ⟶', showarrow=False,
                       xanchor='left', font=dict(size=13, color='#e6ecff'))
    for xx, tg in ((-0.5 * Lp, tags[0]), (s.L + 0.5 * Lp, tags[1])):
        fig.add_annotation(x=xx, y=0, text=f'<b>{tg}</b>', showarrow=False, font=dict(size=13, color='#0b1020'),
                           bgcolor='rgba(230,236,243,0.9)', borderpad=3)
    fig.add_annotation(x=(x0 + x1) / 2, y=-top * 1.2, text='Flow direction ⟶', showarrow=False,
                       font=dict(size=12, color=MUT))
    # --- START / PAUSE / STOP buttons ---
    anim = dict(frame=dict(duration=45, redraw=False), transition=dict(duration=0), mode='immediate')
    buttons = [dict(label='▶  Start flow', method='animate', args=[None, dict(anim, fromcurrent=True)]),
               dict(label='❚❚  Pause', method='animate', args=[[None], dict(anim, frame=dict(duration=0, redraw=False))]),
               dict(label='■  Reset', method='animate', args=[['0'], dict(anim, frame=dict(duration=0, redraw=False))])]
    fig.update_layout(updatemenus=[dict(type='buttons', direction='left', buttons=buttons, showactive=False,
                                        x=1.0, y=1.02, xanchor='right', yanchor='bottom', pad=dict(r=4, t=0),
                                        bgcolor='#233041', bordercolor='#3A4B63', font=dict(color=TXT, size=12, family=FONT))])
    true_scale = (x1 - x0) / (2.65 * top) < 5          # very long diffusers: stretch the radius so it stays readable
    style(fig, f'Live diffuser: inlet → exit, colored by {color_by.lower()}',
          'Arrows and dots move at the local velocity. Qualitative picture, not CFD'
          + ('' if true_scale else '. Radius stretched for readability'), height=500)
    fig.update_xaxes(range=[x0, x1], title_text='x along the duct (m)', showgrid=False, zeroline=False)
    fig.update_yaxes(range=[-top * 1.35, top * 1.3], title_text='r (m)', showgrid=False, zeroline=False)
    if true_scale:
        fig.update_yaxes(scaleanchor='x', scaleratio=1)
    return fig


def fig_axial(s, xa, Va, Pa, P0a):
    """Velocity (left axis) and static & total pressure (right axis) along the duct."""
    fig = make_subplots(specs=[[{'secondary_y': True}]])
    fig.add_vrect(x0=0, x1=s.L, fillcolor='rgba(124,77,255,0.18)', line_width=0, layer='below',
                  annotation_text='diffuser', annotation_position='top left')
    fig.add_trace(go.Scatter(x=xa, y=Va, name='velocity', line=dict(color=CY, width=3),
                             hovertemplate='x = %{x:.3f} m<br>V = %{y:.4g} m/s<extra></extra>'), secondary_y=False)
    fig.add_trace(go.Scatter(x=xa, y=Pa, name='static P', line=dict(color=PK, width=3),
                             hovertemplate='x = %{x:.3f} m<br>P = %{y:.5g} kPa<extra></extra>'), secondary_y=True)
    fig.add_trace(go.Scatter(x=xa, y=P0a, name='total P', line=dict(color=AM, width=2, dash='dash'),
                             hovertemplate='x = %{x:.3f} m<br>P0 = %{y:.5g} kPa<extra></extra>'), secondary_y=True)
    style(fig, 'Along the duct: velocity falls, pressure rises',
          'Dashed = total pressure; its small drop is the pressure lost')
    fig.update_xaxes(title_text='x along the duct (m)')
    fig.update_yaxes(title_text='average velocity (m/s)', color=CY, rangemode='tozero', secondary_y=False)
    fig.update_yaxes(title_text='pressure (kPa)', color=PK, showgrid=False, secondary_y=True)
    fig.update_layout(legend=dict(orientation='h', x=0.99, xanchor='right', y=0.02, yanchor='bottom'))
    return fig


def fig_exit(s):
    """Velocity across the exit compared with the average: how even the outlet flow is."""
    e = np.linspace(-1, 1, 301)
    u, _, r, _ = flow_field(s, np.full_like(e, s.L), e)
    ur, rr = u / s.V2, r / np.max(np.abs(r))
    fig = go.Figure()
    if np.min(ur) < 0:
        fig.add_vrect(x0=np.min(ur) - 0.15, x1=0, fillcolor='rgba(255,77,109,0.15)', line_width=0, layer='below',
                      annotation_text='backflow', annotation_position='top left')
    fig.add_trace(go.Scatter(x=ur, y=rr, mode='lines', name='exit profile', line=dict(color=CY, width=3),
                             fill='tozerox', fillcolor='rgba(0,229,255,0.15)',
                             hovertemplate='u/V2 = %{x:.3f}<br>position %{y:.2f}<extra></extra>'))
    fig.add_vline(x=1, line_dash='dash', line_color=AM, annotation_text='even flow', annotation_position='top right')
    fig.add_vline(x=0, line_dash='dot', line_color=MUT)
    style(fig, f'Exit velocity profile: uniformity {s.uniform:.2f}', 'Close to the dashed line = even outlet flow')
    fig.update_xaxes(title_text='local / average exit velocity',
                     range=[min(-0.3, np.min(ur) - 0.15), max(1.6, np.max(ur) + 0.15)])
    fig.update_yaxes(title_text='across the exit (wall to wall)', range=[-1.08, 1.08])
    fig.update_layout(showlegend=False)
    return fig


def fig_perf(s, th, e, cp):
    """Efficiency and Cp vs wall angle; zones drawn BEHIND the curves so the curves stay visible."""
    fig = go.Figure()
    on, fu = s.onset, s.full
    for a, b, c, n in ((2, on, 'rgba(34,229,132,0.16)', 'attached'), (on, fu, 'rgba(255,197,61,0.18)', 'starting'),
                       (fu, 30, 'rgba(255,77,109,0.14)', 'separated')):
        fig.add_vrect(x0=a, x1=b, fillcolor=c, line_width=0, layer='below',
                      annotation_text=n, annotation_position='top left', annotation_font_size=11)
    fig.add_trace(go.Scatter(x=th, y=e, name='efficiency', line=dict(color=CY, width=3),
                             hovertemplate='θ = %{x:.1f}°<br>efficiency = %{y:.3f}<extra></extra>'))
    fig.add_trace(go.Scatter(x=th, y=cp, name='Cp', line=dict(color=PK, width=3, dash='dash'),
                             hovertemplate='θ = %{x:.1f}°<br>Cp = %{y:.3f}<extra></extra>'))
    fig.add_trace(go.Scatter(x=[s.theta, s.theta], y=[s.etaEff, s.Cp], mode='markers', name='your design',
                             marker=dict(size=14, symbol='star', color=AM, line=dict(width=1.5, color='white')),
                             hovertemplate='your design<br>θ = %{x:.1f}°, value = %{y:.3f}<extra></extra>'))
    style(fig, 'Performance vs wall angle', 'Stars = your design; both curves fall once the flow separates')
    fig.update_xaxes(title_text='wall half-angle θ (deg)', range=[2, 30])
    fig.update_yaxes(title_text='efficiency,  Cp', range=[0, max(1.0, 1.05 * float(np.nanmax(np.r_[cp, s.Cp])))])
    fig.update_layout(legend=dict(x=0.99, xanchor='right', y=0.98, yanchor='top'))
    return fig


def fig_energy(s):
    """Energy budget (Sankey): where the incoming kinetic energy goes."""
    unit, f = ('W', 1000.0) if s.KEin < 1 else ('kW', 1.0)
    rec = s.etaEff * (s.KEin - s.KEout)                               # turned into pressure
    fig = go.Figure(go.Sankey(
        arrangement='snap', valueformat='.3g', valuesuffix=' ' + unit,
        node=dict(label=['Kinetic energy in', 'Pressure rise (recovered)', 'Lost as heat', 'Kinetic energy out'],
                  color=[CY, GR, RD, VI], pad=26, thickness=22, line=dict(color='rgba(0,0,0,0)', width=0)),
        link=dict(source=[0, 0, 0], target=[1, 2, 3], value=[rec * f, s.KElost * f, s.KEout * f],
                  color=['rgba(34,229,132,0.45)', 'rgba(255,77,109,0.45)', 'rgba(124,77,255,0.45)'])))
    style(fig, 'Energy budget: where the kinetic energy goes',
          'Green = turned into pressure · red = lost as heat (entropy) · violet = still carried by the flow', height=360)
    return fig


def fig_gauge(value, title):
    """Score gauge for the challenges."""
    fig = go.Figure(go.Indicator(
        mode='gauge+number', value=value, number=dict(suffix=' / 100', font=dict(size=34)),
        gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=CY, thickness=0.3),
                   steps=[dict(range=[0, 60], color='rgba(255,77,109,0.25)'),
                          dict(range=[60, 98], color='rgba(255,197,61,0.25)'),
                          dict(range=[98, 100], color='rgba(34,229,132,0.45)')],
                   bgcolor='rgba(0,0,0,0)', borderwidth=0)))
    style(fig, title, height=260)
    fig.update_layout(margin=dict(l=30, r=30, t=50, b=10))
    return fig


def fig_nozzle_vs_diffuser():
    """Guided tour picture: a nozzle next to a diffuser; arrow length = speed."""
    fig = go.Figure()
    walls = [([0, 1.2], [1, 0.45]), ([0, 1.2], [-1, -0.45]), ([3.6, 4.8], [0.45, 1]), ([3.6, 4.8], [-0.45, -1])]
    for xs, ys in walls:
        fig.add_trace(go.Scatter(x=xs, y=ys, mode='lines', line=dict(color='#e6ebff', width=6), hoverinfo='skip'))
    for x0, x1, c in ((-0.6, -0.15, CY), (1.3, 2.3, CY), (2.5, 3.5, PK), (4.9, 5.35, PK)):
        fig.add_annotation(x=x1, y=0, ax=x0, ay=0, xref='x', yref='y', axref='x', ayref='y', text='',
                           showarrow=True, arrowhead=3, arrowsize=1.1, arrowwidth=4, arrowcolor=c)
    fig.add_annotation(x=0.6, y=-1.5, text='<b>Nozzle</b><br>area shrinks: faster,<br>pressure drops',
                       showarrow=False, font=dict(size=12, color=CY))
    fig.add_annotation(x=4.2, y=-1.5, text='<b>Diffuser (this lab)</b><br>area grows: slower,<br>pressure rises',
                       showarrow=False, font=dict(size=12, color=PK))
    style(fig, '', 'Arrow length = flow speed', height=300)
    fig.update_xaxes(visible=False, range=[-0.8, 5.6])
    fig.update_yaxes(visible=False, range=[-2.3, 1.3], scaleanchor='x', scaleratio=1)
    fig.update_layout(showlegend=False, plot_bgcolor='rgba(0,0,0,0)')
    return fig


def fig_radar(names, scores, labels):
    """Compare designs: each indicator as a fraction of its target (1 = exactly on target)."""
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=[1] * (len(labels) + 1), theta=labels + labels[:1], name='target',
                                  line=dict(color=AM, dash='dash'), hoverinfo='skip'))
    for n, sc, c in zip(names, scores, (CY, PK)):
        fig.add_trace(go.Scatterpolar(r=list(sc) + [sc[0]], theta=labels + labels[:1], name=n, fill='toself',
                                      line=dict(color=c, width=2.5), opacity=0.75))
    style(fig, 'Design A vs B: each indicator vs its target', 'Outside the dashed ring = better than the target', height=440)
    fig.update_layout(polar=dict(bgcolor=BG, radialaxis=dict(range=[0, 1.6], gridcolor=GRID),
                                 angularaxis=dict(gridcolor=GRID)))
    return fig


def fig_compare_axial(curves):
    """Static pressure along the duct for the stored designs."""
    fig = go.Figure()
    for (n, x, P), c in zip(curves, (CY, PK)):
        fig.add_trace(go.Scatter(x=x, y=P, name=n, line=dict(color=c, width=3)))
    style(fig, 'Static pressure along the duct', 'Where each design builds its pressure', height=360)
    fig.update_xaxes(title_text='x along the duct (m)')
    fig.update_yaxes(title_text='pressure (kPa)')
    return fig


def fig_lines(title, sub, xlab, ylab, x, series, height=380, hline=None, vline=None, secondary=None):
    """Generic line chart for the investigations. series = [(name, y, color, dash)]."""
    fig = make_subplots(specs=[[{'secondary_y': secondary is not None}]])
    for n, y, c, d in series:
        fig.add_trace(go.Scatter(x=x, y=y, name=n, line=dict(color=c, width=3, dash=d)), secondary_y=False)
    if secondary is not None:
        n, y, c, d, lab = secondary
        fig.add_trace(go.Scatter(x=x, y=y, name=n, line=dict(color=c, width=3, dash=d)), secondary_y=True)
    if hline is not None:
        fig.add_hline(y=hline[0], line_dash='dash', line_color=AM, annotation_text=hline[1])
    if vline is not None:
        fig.add_vline(x=vline[0], line_dash='dot', line_color=RD, annotation_text=vline[1])
    style(fig, title, sub, height=height)
    fig.update_xaxes(title_text=xlab)
    fig.update_yaxes(title_text=ylab, secondary_y=False)
    if secondary is not None:
        fig.update_yaxes(title_text=secondary[4], secondary_y=True, showgrid=False)
    return fig


def fig_design_map(ar, th, cp, L, Lmax, design, best):
    """Cp over (area ratio, angle); designs longer than Lmax greyed out; star = you, diamond = best."""
    z = np.where(L <= Lmax, cp, np.nan)
    fig = go.Figure(go.Contour(x=ar, y=th, z=z, colorscale='Turbo', contours=dict(coloring='heatmap', showlabels=True,
                               labelfont=dict(size=10, color='white')), line=dict(width=0.5, color='rgba(0,0,0,0.3)'),
                               colorbar=dict(title=dict(text='Cp', side='right'), thickness=14),
                               hovertemplate='A₂/A₁ = %{x:.2f}<br>θ = %{y:.1f}°<br>Cp = %{z:.3f}<extra></extra>'))
    fig.add_trace(go.Contour(x=ar, y=th, z=L, showscale=False, contours=dict(start=Lmax, end=Lmax, size=1,
                             coloring='none'), line=dict(color='white', width=3, dash='dash'), hoverinfo='skip', name=f'length limit {Lmax:g} m',
                             showlegend=True))
    fig.add_hrect(y0=5, y1=8, fillcolor='rgba(255,197,61,0.10)', line_width=0)
    fig.add_hline(y=5, line_dash='dot', line_color=AM, annotation_text='separation onset 5°',
                  annotation_position='bottom right')
    fig.add_trace(go.Scatter(x=[best[1]], y=[best[0]], mode='markers+text', text=['best'], textposition='top center',
                             marker=dict(symbol='diamond', size=15, color='white', line=dict(width=2, color='black')),
                             name='best possible', hovertemplate='best: A₂/A₁ = %{x:.2f}, θ = %{y:.2f}°<extra></extra>'))
    fig.add_trace(go.Scatter(x=[design[1]], y=[design[0]], mode='markers', name='your design',
                             marker=dict(symbol='star', size=18, color=AM, line=dict(width=1.5, color='black'))))
    style(fig, 'Design map: Cp for every area ratio and wall angle',
          f'Blank = longer than {Lmax:g} m (white dashed line = the length limit) · the optimum sits on the limit, '
          'right at the separation onset', height=460)
    fig.update_xaxes(title_text='area expansion ratio A₂/A₁')
    fig.update_yaxes(title_text='wall half-angle θ (deg)')
    fig.update_layout(legend=dict(x=0.99, xanchor='right', y=0.99, yanchor='top'))
    return fig


def fig_runs(labels, runs, colors, log=False):
    """Side-by-side bars of the runs stored in a comparison mission (Cp and pressure rise)."""
    fig = make_subplots(rows=1, cols=3, subplot_titles=('Pressure recovery Cp', 'Pressure rise (Pa' + (', log scale)' if log else ')'),
                                                        'Efficiency (%)'), horizontal_spacing=0.09)
    for col, key, f in ((1, 'Cp', 1), (2, 'dP', 1), (3, 'eta', 100)):
        fig.add_trace(go.Bar(x=labels, y=[f * r[key] for r in runs], marker_color=colors, showlegend=False,
                             text=[f'{f * r[key]:.3g}' for r in runs], textposition='outside',
                             hovertemplate='%{x}: %{y:.4g}<extra></extra>'), row=1, col=col)
    if log:
        fig.update_yaxes(type='log', row=1, col=2)
    style(fig, 'Your test runs side by side', height=340)
    fig.update_layout(margin=dict(t=70))
    return fig


def fig_score(pts, parts, total):
    """Horizontal bars: points earned in each part of the overall Diffuser Score."""
    labels = [p[1] for p in parts][::-1]
    got = [pts[p[0]] for p in parts][::-1]
    mx = [p[2] for p in parts][::-1]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=mx, orientation='h', marker_color='rgba(160,175,255,0.15)', hoverinfo='skip',
                         showlegend=False))
    fig.add_trace(go.Bar(y=labels, x=got, orientation='h', marker_color=[CY, PK, GR, AM, VI][::-1], showlegend=False,
                         text=[f'{g:.1f} / {m}' for g, m in zip(got, mx)], textposition='outside',
                         hovertemplate='%{y}: %{x:.1f}<extra></extra>'))
    style(fig, f'Diffuser Score {total:.1f} / 100', 'Grey = points available, color = points earned', height=300)
    fig.update_layout(barmode='overlay', margin=dict(l=140, r=60))
    fig.update_xaxes(range=[0, 48], title_text='points')
    return fig
