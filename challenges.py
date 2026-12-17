"""CHALLENGES - engineering missions. Scores use engineering criteria only.

Each mission: set (starting design, D1 in cm, AR = A2/A1), lock (inputs the player cannot change),
concept (the thermodynamics / fluids idea it teaches), brief, check(inp, s, mem) -> (passed, score 0-100,
list of (criterion text, met)). mem is the mission's memory in the session: 'runs' (results stored per
fluid or per shape), 'answer' (index chosen in the concept question), 'predict' (a number the player typed).
Optional: quiz = dict(q, options, answer, why), predict = dict(label, unit, help), runs_by = 'fluid'|'shape'.
"""
import numpy as np
from diffuser_model import diffuser_model, diffuser_score
from shapes import SHAPES, SHAPE_KEYS

LOCK = ['fluid', 'shape', 'D1', 'V1', 'P1', 'T1', 'eta']          # player designs AR and theta
AIR20 = dict(fluid='air', shape='conical', D1=10, AR=2.0, theta=4, V1=20, P1=101.3, T1=300, eta=0.9)
FINAL_LMAX = 0.60


def _pa(s):
    return 1000 * (s.P2 - s.P1)


def _crit(rep):
    """Score = share of criteria met (used where there is no natural number to score)."""
    return round(100 * sum(m for _, m in rep) / len(rep))


# ---- 1. Recovery coefficient --------------------------------------------------------------------
def _cp60(inp, s, mem):
    rep = [(f'Cp = {s.Cp:.3f} (≥ 0.60)', s.Cp >= 0.60),
           (f'No separation warning (half-angle {inp["theta"]:.1f}° ≤ {s.onset:g}°)', s.sep == 0)]
    ok = all(m for _, m in rep)
    score = 100 if ok else round(min(1, max(0, s.Cp) / 0.60) * (90 if s.sep == 0 else 50))
    return ok, score, rep


# ---- 2. Bernoulli prediction --------------------------------------------------------------------
def _bern(inp, s, mem):
    sim = _pa(s)
    pred = mem.get('predict')
    rep = [(f'Flow attached, so Bernoulli applies (half-angle ≤ {s.onset:g}°)', s.sep == 0)]
    if pred is None or pred <= 0:
        rep.append(('Type your Bernoulli prediction of P₂ − P₁ (Pa) before checking', False))
        return False, 0, rep
    err = abs(pred - sim) / abs(sim) * 100
    rep.append((f'Your prediction {pred:.1f} Pa vs simulation {sim:.1f} Pa → error {err:.1f} % (≤ 3 %)', err <= 3))
    rep.append((f'Total pressure P₀ conserved: P₀₁ − P₀₂ = {1000*s.dP0:.2f} Pa (Bernoulli line is flat)',
                abs(s.dP0) * 1000 < 0.5))
    ok = all(m for _, m in rep)
    return ok, max(0, round(100 - 10 * err)) if s.sep == 0 else 0, rep


# ---- 3. 150 Pa ----------------------------------------------------------------------------------
def _p150(inp, s, mem):
    dp = _pa(s)
    rep = [(f'Pressure rise {dp:.1f} Pa (> 150 Pa)', dp > 150), (f'Length {s.L:.2f} m (≤ 1.00 m)', s.L <= 1.0)]
    ok = all(m for _, m in rep)
    return ok, round(min(100, 100 * max(0, dp) / 150)) if s.L <= 1.0 else 0, rep


# ---- 4. 3:1 without separation ------------------------------------------------------------------
def _ar3(inp, s, mem):
    rep = [(f'Area expansion ratio {s.AR:.2f} : 1 (≥ 3 : 1)', s.AR >= 2.995),
           (f'No separation warning (half-angle {inp["theta"]:.1f}° ≤ {s.onset:g}°)', s.sep == 0),
           (f'Length {s.L:.3f} m (≤ 0.50 m)', s.L <= 0.50)]
    return all(m for _, m in rep), _crit(rep), rep


# ---- 5 and 6. Fast inlet ------------------------------------------------------------------------
def _fast(target):
    def check(inp, s, mem):
        rep = [(f'Cp = {s.Cp:.3f} (> {target:.2f})', s.Cp > target),
               (f'Length {s.L:.3f} m (≤ 0.15 m)', s.L <= 0.15 + 1e-9),
               (f'No separation warning ({SHAPES[s.shape]["name"]}: half-angle ≤ {s.onset:g}°)', s.sep == 0)]
        ok = all(m for _, m in rep)
        fits = rep[1][1] and rep[2][1]
        return ok, (100 if ok else round(90 * min(1, max(0, s.Cp) / target)) if fits else 0), rep
    return check


# ---- 7. Air vs water ----------------------------------------------------------------------------
def _run_record(s):
    return dict(Cp=s.Cp, dP=_pa(s), rho=s.rho1, mdot=s.mdot, V2=s.V2, Ma=s.Ma1, L=s.L, sep=s.sep,
                eta=s.etaEff, risk=s.risk)


def _fluids(inp, s, mem):
    runs = mem.setdefault('runs', {})
    runs[inp['fluid']] = _run_record(s)
    q = CHALLENGES[6]['quiz']
    rep = [('Tested with water', 'water' in runs), ('Tested with air', 'air' in runs),
           ('Concept question answered correctly', mem.get('answer') == q['answer'])]
    return all(m for _, m in rep), _crit(rep), rep


# ---- 8. Best combination of AR and angle --------------------------------------------------------
def best_combo(inp, Lmax=0.40):
    """For each angle the largest area ratio that fits (Cp grows with AR at a fixed angle)."""
    best = (0.0, 0.0, 0.0)
    for t in np.arange(2, 20.0001, 0.05):
        h1 = inp['D1'] / 2
        ar = min(4.0, ((h1 + Lmax * np.tan(np.radians(t))) / h1) ** 2) if SHAPES[inp['shape']]['c'] != 4 else \
            min(4.0, (1 + Lmax * np.tan(np.radians(t)) / (h1 * np.sqrt(np.pi) / 2)) ** 2)
        q = diffuser_model(dict(inp, theta=t, D2=inp['D1'] * np.sqrt(ar)), uniform=False)
        if q.Cp > best[0]:
            best = (q.Cp, t, ar)
    return best


def _combo(inp, s, mem):
    best, bt, bar = best_combo(inp)
    fits = s.L <= 0.40 + 1e-9
    score = round(100 * s.Cp / best) if fits else 0
    ok = score >= 98
    rep = [(f'Length {s.L:.3f} m (≤ 0.40 m)', fits), (f'Cp = {s.Cp:.3f}  → {score} % of the best possible', ok)]
    if ok:
        rep.append((f'Best possible: Cp = {best:.3f} at θ = {bt:.2f}°, A₂/A₁ = {bar:.2f}', True))
    return ok, score, rep


# ---- 9. Shape shoot-out -------------------------------------------------------------------------
def _shapes(inp, s, mem):
    runs = mem.setdefault('runs', {})
    runs[inp['shape']] = _run_record(s)
    q = CHALLENGES[8]['quiz']
    rep = [(f'Tested {SHAPES[k]["name"].lower()}', k in runs) for k in SHAPE_KEYS]
    rep.append(('Concept question answered correctly', mem.get('answer') == q['answer']))
    return all(m for _, m in rep), _crit(rep), rep


# ---- 10. Final mission --------------------------------------------------------------------------
def best_final(inp):
    """Best overall score per shape (coarse search, then the result is cached by the app)."""
    out = {}
    for sh in SHAPE_KEYS:
        best = (0.0, 0.0, 0.0)
        for t in np.arange(2, 14.001, 0.25):
            for ar in np.arange(1.2, 4.0001, 0.05):
                q = diffuser_model(dict(inp, shape=sh, theta=t, D2=inp['D1'] * np.sqrt(ar)))
                if q.L > FINAL_LMAX:
                    break
                sc = diffuser_score(q, FINAL_LMAX)[0]
                if sc > best[0]:
                    best = (sc, t, ar)
        out[sh] = best
    return out


def _final(inp, s, mem):
    sc, pts = diffuser_score(s, FINAL_LMAX)
    rep = [(f'Fits under the building: length {s.L:.3f} m (≤ {FINAL_LMAX:.2f} m)', s.L <= FINAL_LMAX + 1e-9),
           (f'Overall Diffuser Score {sc:.1f} / 100 (≥ 92 to pass, ≥ 94 = legendary)', sc >= 92)]
    return all(m for _, m in rep), round(sc), rep


CHALLENGES = [
    dict(id='cp60', name='Recovery Ratio', icon='📈', concept='Pressure recovery coefficient Cp',
         brief=('Air enters at <b>20 m/s</b> and the diffuser only expands <b>1.5 : 1</b>. Reach a pressure recovery '
                'coefficient <b>Cp ≥ 0.60</b> without a separation warning.<br>'
                '<b>Key idea:</b> Cp = (P₂ − P₁)/(½ρV₁²). Even a perfect diffuser cannot beat '
                'Cp<sub>ideal</sub> = 1 − (A₁/A₂)², so the <b>area ratio</b> sets the ceiling and the efficiency '
                'decides how close you get.'),
         set=dict(AIR20, AR=1.5), lock=LOCK, check=_cp60),
    dict(id='bern', name='Bernoulli Check', icon='🧮', concept='Bernoulli + continuity',
         brief=('A perfect, loss-free diffuser (η = 1): air at <b>V₁ = 20 m/s</b>, ρ = 1.1765 kg/m³, area ratio '
                '<b>2 : 1</b>. Predict the static pressure rise with pencil and paper, type it below, then check.<br>'
                '<b>Continuity:</b> V₂ = V₁·A₁/A₂ · <b>Bernoulli:</b> P₁ + ½ρV₁² = P₂ + ½ρV₂² → '
                'P₂ − P₁ = ½ρ(V₁² − V₂²). If you change the area ratio, predict for the new design. '
                'Bernoulli only holds with no losses, so keep the flow attached.'),
         set=dict(AIR20, eta=1.0), lock=LOCK, check=_bern,
         predict=dict(label='Your prediction of P₂ − P₁', unit='Pa',
                      help='½ρ(V₁² − V₂²) with V₂ from continuity')),
    dict(id='p150', name='150 Pascal Push', icon='💪', concept='Separation losses & entropy',
         brief=('Same 20 m/s air and 2 : 1 expansion, but the wall half-angle is <b>10°</b> and the flow has '
                'separated. Achieve a static pressure rise <b>greater than 150 Pa</b> (length ≤ 1 m).<br>'
                '<b>Key idea:</b> the energy equation still balances when the flow separates, but the kinetic energy '
                'turns into heat (entropy generation) instead of pressure. Watch the energy budget.'),
         set=dict(AIR20, theta=10), lock=LOCK, check=_p150),
    dict(id='ar3', name='Triple Expansion', icon='3️⃣', concept='Angle vs length trade-off',
         brief=('Reach an area expansion ratio of <b>3 : 1</b> <b>without triggering the separation warning</b>, in '
                'a length of 0.50 m or less.<br><b>Key idea:</b> L = (D₂ − D₁)/(2 tan θ). A small angle keeps the '
                'boundary layer attached against the adverse pressure gradient, but makes the diffuser long.'),
         set=dict(AIR20, theta=8), lock=LOCK, check=_ar3),
    dict(id='fast50', name='Fast Inlet I', icon='⚡', concept='Dynamic pressure ½ρV²',
         brief=('The inlet speed is now <b>28 m/s</b>: ½ρV₁² is (28/20)² ≈ 2× larger, so there is more to recover. '
                'Achieve <b>Cp &gt; 0.50</b> in a length ≤ <b>0.15 m</b> with no separation warning.<br>'
                '<b>Key idea:</b> Cp is a ratio, so it barely changes with speed, but the pressure rise in Pa grows '
                'with V₁².'),
         set=dict(AIR20, V1=28, AR=1.3, theta=3), lock=LOCK, check=_fast(0.50)),
    dict(id='fast55', name='Fast Inlet II', icon='🔥', concept='Wall contour & pressure gradient',
         brief=('Still <b>28 m/s</b> and ≤ <b>0.15 m</b>, no separation warning, but now <b>Cp &gt; 0.55</b>. '
                'The <b>shape is unlocked</b>.<br><b>Hint:</b> a cone cannot quite make it. Which wall contour spreads '
                'the adverse pressure gradient evenly so the flow tolerates a larger mean angle?'),
         set=dict(AIR20, V1=28, AR=1.5, theta=4.5), lock=[k for k in LOCK if k != 'shape'], check=_fast(0.55)),
    dict(id='fluids', name='Air vs Water', icon='💧', concept='Density, Cp and compressibility',
         brief=('Keep the <b>same inlet velocity (20 m/s) and geometry</b> and change only the fluid. Press '
                '<b>Check result</b> once with water and once with air, compare, then answer the question.'),
         set=dict(AIR20), lock=[k for k in LOCK if k != 'fluid'], check=_fluids, runs_by='fluid',
         quiz=dict(q='Same velocity, same geometry. What did you observe?',
                   options=['Water gave a far larger pressure rise (about ρ_water/ρ_air ≈ 850×) but nearly the same Cp',
                            'Air gave a larger Cp because air is compressible and much lighter',
                            'Both fluids gave the same pressure rise in Pa',
                            'Water gave a much larger Cp because it is denser'],
                   answer=0,
                   why=('Cp divides the pressure rise by ½ρV₁², so density cancels: Cp depends on the geometry and '
                        'losses, not on the fluid. The pressure rise ½ρ(V₁²−V₂²) scales with ρ. At 20 m/s air has '
                        'Mach ≈ 0.06, so it behaves as incompressible; compressibility only shows above Mach ≈ 0.3.'))),
    dict(id='combo', name='Sweet Spot', icon='🎯', concept='Constrained optimization',
         brief=('Air, 20 m/s, conical, length ≤ <b>0.40 m</b>. Find the <b>best combination of area expansion ratio '
                'and wall angle</b>: the highest Cp. Score = your Cp / best possible Cp × 100, pass at 98.<br>'
                '<b>Trade-off:</b> a steeper wall fits a bigger area ratio in the same length (higher ideal Cp), but past '
                'the separation onset every degree costs efficiency. The design map appears when you pass.'),
         set=dict(AIR20, AR=1.6, theta=3), lock=LOCK, check=_combo),
    dict(id='shapes', name='Shape Shoot-out', icon='🏗️', concept='Geometry & boundary layers',
         brief=('Area ratio <b>2.5 : 1</b> and mean half-angle <b>6°</b> are fixed. Test the <b>conical</b>, '
                '<b>rectangular</b> and <b>curved</b> designs (change the shape, check the result each time), '
                'compare them, then answer the question.'),
         set=dict(AIR20, AR=2.5, theta=6), lock=[k for k in LOCK if k != 'shape'] + ['AR', 'theta'],
         check=_shapes, runs_by='shape',
         quiz=dict(q='Same area ratio and mean angle. Which design recovers the most pressure, and why?',
                   options=['Curved: it spreads the pressure rise evenly, so the boundary layer stays attached at 6°',
                            'Rectangular: it is the shortest, and a shorter diffuser always recovers more',
                            'Conical: a round section has no corners, so it is always the best',
                            'All the same: Cp depends only on the area ratio'],
                   answer=0,
                   why=('Separation is driven by the adverse pressure gradient acting on the slow fluid near the wall. '
                        'The curved wall keeps dP/dx constant, so at 6° it is still attached. The cone is past its 5° '
                        'onset, and the rectangular duct is worst because its corners separate first (onset 4°), even '
                        'though it is the shortest.'))),
    dict(id='final', name='Final Mission: Under the Building', icon='🏢', concept='Everything together',
         brief=('The ventilation plant room <b>under the building</b> has <b>0.60 m</b> for the diffuser that feeds the '
                'main air duct (air, 20 m/s, 10 cm inlet). Shape, area ratio and angle are yours. Build the diffuser '
                'with the <b>highest overall Diffuser Score</b>: pressure recovery 40 · efficiency kept 20 · even '
                'outlet 15 · separation margin 15 · compactness 10. Pass at 92, legendary at 94.'),
         set=dict(AIR20, AR=1.8, theta=9), lock=[k for k in LOCK if k != 'shape'], check=_final),
]
