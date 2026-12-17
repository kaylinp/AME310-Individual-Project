"""DIFFUSER MODEL - SSSF conical diffuser: geometry, efficiency, exit state, indicators.

Inputs (dict): fluid 'water' | 'air', shape 'conical' | 'rectangular' | 'curved' (optional, default conical),
D1, D2 [m] (equivalent diameters: A = pi D^2 / 4 for every shape), theta = wall (mean) half-angle [deg],
V1 [m/s], P1 [kPa], T1 [K], eta = diffuser efficiency when the flow is attached.
Returns a namespace s with every input and every calculated result.
"""
from types import SimpleNamespace
import numpy as np
from scipy.optimize import brentq
from fluid_props import fluid_props
from flow_field import flow_field
from shapes import SHAPES, length, separation, risk_level, wall, half_sizes

trapz = getattr(np, 'trapezoid', None) or np.trapz        # numpy 2 renamed trapz


def _gas(V2, inp, g, s):
    """Air exit state for a guessed exit velocity V2; returns the exit area V2 would need."""
    dKE = (inp['V1']**2 - V2**2) / 2000                      # KE given up, kJ/kg
    T2 = inp['T1'] + dKE / g['cp']                           # energy eq. (adiabatic, no work)
    T2s = inp['T1'] + s.etaEff * dKE / g['cp']               # efficiency definition
    P2 = inp['P1'] * (T2s / inp['T1']) ** (g['k'] / (g['k'] - 1))   # isentropic P-T relation
    rho2 = P2 / (g['R'] * T2)                                # ideal gas
    return s.mdot / (rho2 * V2), T2, P2, rho2


def diffuser_model(inp, tol=1e-10, uniform=True):
    g = fluid_props(inp['fluid'])
    s = SimpleNamespace(**inp)
    s.shape = inp.get('shape', 'conical')
    air = inp['fluid'] == 'air'
    # --- Geometry ---
    s.A1 = np.pi * inp['D1']**2 / 4
    s.A2 = np.pi * inp['D2']**2 / 4
    s.AR = s.A2 / s.A1
    s.L = length(s.shape, inp['D1'], inp['D2'], inp['theta'])               # length, m (shape-dependent)
    # --- Inlet state and mass flow ---
    s.rho1 = inp['P1'] / (g['R'] * inp['T1']) if air else g['rho']          # ideal gas: rho = P/RT
    s.mdot = s.rho1 * s.A1 * inp['V1']                                       # mass balance, kg/s
    # --- Separation assumption (shapes.py): attached up to the onset angle (5 deg for a cone), then eta drops
    #     5 %/deg (min 20 %); full separation past the 'full' angle (8 deg for a cone) ---
    sh = SHAPES[s.shape]
    s.onset, s.full = sh['onset'], sh['full']
    s.sep, fac, s.risk = separation(s.shape, inp['theta'])                   # 0 attached, 1 starting, 2 separated
    s.riskLvl = risk_level(s.shape, inp['theta'])                            # 0 low .. 3 separated
    s.etaEff = inp['eta'] * fac
    s.xSep = s.L * min(1, max(0.1, (s.onset / inp['theta'])**2))             # separation point (picture), m
    s.CpIdeal = 1 - 1 / s.AR**2                                              # ideal incompressible Cp
    qd = 0.5 * s.rho1 * inp['V1']**2 / 1000                                  # inlet dynamic pressure, kPa
    s.qd = qd

    if air:
        # rho2 depends on V2, so V2 is found by root finding on 0 < V2 < V1:
        # the V2 whose required exit area equals the real exit area A2.
        try:
            V2 = brentq(lambda V: _gas(V, inp, g, s)[0] - s.A2, 1e-3 * inp['V1'], inp['V1'], xtol=tol)
            s.ok = True
        except ValueError:
            V2, s.ok = np.nan, False                          # no solution: results become NaN
        _, s.T2, s.P2, s.rho2 = _gas(V2, inp, g, s)
        s.Ma1 = inp['V1'] / np.sqrt(g['k'] * g['R'] * 1000 * inp['T1'])     # inlet Mach number
        s.ds = g['cp'] * np.log(s.T2 / inp['T1']) - g['R'] * np.log(s.P2 / inp['P1'])   # kJ/kg-K
        s.dh = g['cp'] * (s.T2 - inp['T1'])                                  # h2 - h1, kJ/kg
        s.massErr = abs(s.rho2 * s.A2 * V2 - s.mdot) / s.mdot               # prescribed exit area
        P0 = lambda P, T, V: P * (1 + V**2 / (2000 * g['cp'] * T)) ** (g['k'] / (g['k'] - 1))
        s.P01, s.P02 = P0(inp['P1'], inp['T1'], inp['V1']), P0(s.P2, s.T2, V2)
    else:
        V2 = inp['V1'] / s.AR                                 # constant rho: V2 = V1 A1/A2
        s.ok, s.rho2, s.Ma1 = True, g['rho'], 0.0
        dKE = (inp['V1']**2 - V2**2) / 2000
        s.P2 = inp['P1'] + g['rho'] * s.etaEff * dKE           # actual rise = eta x ideal rise
        s.T2 = inp['T1'] + (1 - s.etaEff) * dKE / g['c']       # lost KE heats the water
        s.ds = g['c'] * np.log(s.T2 / inp['T1'])
        s.dh = g['c'] * (s.T2 - inp['T1']) + (s.P2 - inp['P1']) / g['rho']   # h2 - h1 = c dT + v dP
        s.massErr = abs(g['rho'] * s.A2 * V2 - s.mdot) / s.mdot
        s.P01 = inp['P1'] + g['rho'] * inp['V1']**2 / 2000      # total pressure P + rho V^2/2, kPa
        s.P02 = s.P2 + g['rho'] * V2**2 / 2000

    # --- Performance, second law and energy check (both fluids) ---
    s.V2 = V2
    s.Cp = (s.P2 - inp['P1']) / qd                                            # pressure recovery
    s.Sgen = s.mdot * s.ds                                                    # kW/K
    s.energyErr = abs(s.dh + (V2**2 - inp['V1']**2) / 2000) / (inp['V1']**2 / 2000)
    s.Hdot = s.mdot * s.dh                                                    # energy-eq. terms, kW
    s.KEdot = s.mdot * (V2**2 - inp['V1']**2) / 2000
    s.KEin = s.mdot * inp['V1']**2 / 2000
    s.KEout = s.mdot * V2**2 / 2000
    s.KElost = s.mdot * (1 - s.etaEff) * (inp['V1']**2 - V2**2) / 2000       # KE not turned into pressure
    s.conserved = bool(s.ok and s.massErr < 1e-6 and s.energyErr < 1e-6)
    # --- Dashboard indicators ---
    s.dP0 = s.P01 - s.P02                         # total pressure lost, kPa
    s.lossP = s.dP0 / qd                          # fraction of inlet dynamic pressure
    s.velRed = 1 - V2 / inp['V1']                 # velocity reduction
    s.lossE = s.KElost / s.KEin                   # fraction of incoming KE
    s.uniform = np.nan
    if uniform and s.ok:                          # outlet uniformity index from the exit profile
        e = np.linspace(0, 1, 801)
        u, _, r, _ = flow_field(s, np.full_like(e, s.L), e)
        A = np.pi * r[-1]**2
        ubar = trapz(u * 2 * np.pi * r, r) / A
        s.uniform = 1 - trapz(np.abs(u - ubar) * 2 * np.pi * r, r) / (2 * A * ubar)
    return s


def axial_profile(inp, s, x):
    """Average velocity, static and total pressure along the duct (1-D).
    Each point inside the diffuser is solved as a shorter diffuser with the same angle."""
    x = np.asarray(x, dtype=float)
    V, P, P0 = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    for j, xj in enumerate(x):
        if xj <= 0:                                   # straight inlet pipe
            V[j], P[j], P0[j] = inp['V1'], inp['P1'], s.P01
        elif xj >= s.L:                               # straight exit pipe
            V[j], P[j], P0[j] = s.V2, s.P2, s.P02
        else:                                         # inside: local (equivalent) diameter at x
            t = dict(inp, D2=inp['D1'] * float(wall(s, xj)[0]) / half_sizes(s)[0])
            q = diffuser_model(t, 1e-8, uniform=False)
            V[j], P[j], P0[j] = q.V2, q.P2, q.P02
    return V, P, P0


def perf_data(inp, n=57):
    """Efficiency and Cp at every wall angle for the current diameters."""
    th = np.linspace(2, 30, n)
    out = [diffuser_model(dict(inp, theta=t), 1e-6, uniform=False) for t in th]
    return th, np.array([o.etaEff for o in out]), np.array([o.Cp for o in out])


# ---------------------------------------------------------------------------------------------
# Overall DIFFUSER SCORE (0-100) used by the live readout and the final mission
# ---------------------------------------------------------------------------------------------
SCORE_PARTS = [  # key, label, max points, what it rewards
    ('rec', 'Pressure recovery', 40, 'Cp / 0.80 (capped at 1)'),
    ('eff', 'Efficiency kept', 20, 'actual efficiency / attached efficiency'),
    ('uni', 'Even outlet flow', 15, 'outlet uniformity 0..1'),
    ('safe', 'Separation margin', 15, '1 - separation risk'),
    ('cmp', 'Compactness', 10, '1 - L / (2 Lmax)'),
]


def diffuser_score(s, Lmax=1.0):
    """Returns (total 0-100, dict of points per part). A design longer than Lmax scores 0."""
    if not s.ok or s.L > Lmax + 1e-9:
        return 0.0, {k: 0.0 for k, *_ in SCORE_PARTS}
    uni = s.uniform if np.isfinite(s.uniform) else 0.0
    f = dict(rec=min(1.0, max(0.0, s.Cp) / 0.80), eff=s.etaEff / s.eta, uni=max(0.0, uni),
             safe=1 - s.risk, cmp=max(0.0, 1 - s.L / (2 * Lmax)))
    pts = {k: m * f[k] for k, _, m, _ in SCORE_PARTS}
    return float(sum(pts.values())), pts
