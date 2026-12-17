"""RATE DESIGN - compare a solved diffuser with performance standards (dashboard lights).
st: 0 = meets (green), 1 = within 10 % of the target (yellow), 2 = fails (red)."""
import math

SEP_TXT = ['ATTACHED', 'STARTING', 'SEPARATED']


def fmt_p(kpa):
    """Pressure as text, in Pa when small."""
    return f'{1000*kpa:.3g} Pa' if abs(kpa) < 1 else f'{kpa:.3g} kPa'


def fmt_w(kw):
    """Power as text, in W when small."""
    return f'{1000*kw:.3g} W' if abs(kw) < 1 else f'{kw:.3g} kW'


def _status(v, t, up):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return 2
    if up:
        return 0 if v >= t else (1 if v >= 0.9 * t else 2)
    return 0 if v <= t else (1 if v <= 1.1 * t else 2)


def rate_design(s, std):
    def mk(key, name, v, t, up, val, det, tgt, tip):
        return dict(key=key, name=name, num=v, up=up, val=val, det=det, tgt=tgt, tip=tip, st=_status(v, t, up))

    R = [
        mk('velRed', 'Velocity reduction', 100 * s.velRed, std['velRed'], True, f'{100*s.velRed:.0f} %',
           f'V: {s.V1:.3g} → {s.V2:.3g} m/s', f"target ≥ {std['velRed']:g} %",
           'How much the diffuser slows the flow: (V1 − V2)/V1.'),
        mk('Cp', 'Pressure recovery Cp', s.Cp, std['Cp'], True, f'{s.Cp:.3f}',
           'pressure rise ' + fmt_p(s.P2 - s.P1), f"target ≥ {std['Cp']:.2f}",
           'Share of the inlet dynamic pressure (½ρV1²) turned into static pressure.'),
        mk('eta', 'Efficiency', 100 * s.etaEff, std['eta'], True, f'{100*s.etaEff:.0f} %',
           f'set {100*s.eta:.0f} % (attached)', f"target ≥ {std['eta']:g} %",
           'Actual pressure rise / ideal pressure rise. Flow separation lowers it.'),
        mk('lossP', 'Total pressure loss', 100 * s.lossP, std['lossP'], False, fmt_p(s.dP0),
           f'{100*s.lossP:.1f} % of inlet dyn. P', f"target ≤ {std['lossP']:g} %",
           'Total pressure P0 = static + dynamic pressure. Its drop P01 − P02 is pressure destroyed by friction and separation.'),
        mk('lossE', 'Energy loss', 100 * s.lossE, std['lossE'], False, fmt_w(s.KElost),
           f'{100*s.lossE:.1f} % of inlet KE', f"target ≤ {std['lossE']:g} %",
           'Kinetic energy that is NOT turned into pressure. It becomes heat (internal energy).'),
        mk('uniform', 'Outlet uniformity', s.uniform, std['uniform'], True, f'{s.uniform:.2f}',
           '1 = perfectly even', f"target ≥ {std['uniform']:.2f}",
           'How even the exit velocity profile is (0 to 1). Separation makes the exit flow uneven.'),
        mk('L', 'Length', s.L, std['L'], False, f'{s.L:.2f} m', f'A2/A1 = {s.AR:.2f}',
           f"target ≤ {std['L']:g} m", 'Diffuser length L = (D2 − D1)/(2 tan θ). It must fit the space available.'),
        mk('sep', 'Flow state', float(s.sep), 0.0, False, SEP_TXT[s.sep], f'half-angle {s.theta:.1f}°',
           f'must be attached (≤ {s.onset:g}°)',
           f'{s.shape.capitalize()} diffuser: attached up to {s.onset:g}°, starting to separate at {s.onset:g}–{s.full:g}°, '
           f'separated (backflow) above {s.full:g}°.'),
    ]
    R[7]['st'] = s.sep                          # flow state: green / yellow / red directly
    return R, sum(r['st'] == 0 for r in R)
