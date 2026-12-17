"""FLOW FIELD - qualitative velocity field for the flow picture and animation.

x = axial position [m], e = normalized position across the duct (-1 wall .. 0 axis .. 1 wall).
Turbulent 1/7-power profile (slow near the walls). Past the separation point the
core jet stops following the wall and a backflow bubble forms. The field carries the
same mass flow as the 1-D model, but it does not change any calculated result.
The wall contour (conical, rectangular or curved) comes from shapes.py.
"""
import numpy as np
from shapes import wall, half_sizes, shape_of


def flow_field(s, x, e):
    x = np.asarray(x, dtype=float)
    e = np.asarray(e, dtype=float)
    sh = shape_of(s)
    R1, R2 = half_sizes(s)
    L = s.L
    xi = np.clip(x / L, 0, 1)                                 # fraction of the way through
    R, dR = wall(s, x)                                        # wall half-size and slope
    rho = s.rho1 + (s.rho2 - s.rho1) * xi                     # density, linear inlet -> exit
    sev = min(1.0, max(0.0, (s.theta - sh['onset']) / (sh['full'] - sh['onset'])))   # severity 0..1
    Rs = wall(s, s.xSep)[0]                                   # wall half-size at the separation point
    Rj = Rs + (R - Rs) * (1 - 0.7 * sev)                      # jet spreads slower than the wall
    Rj = Rj + (R2 - Rj) * np.clip((x - L) / (2 * s.D2), 0, 1) # reattaches downstream
    Rj = np.where(x <= s.xSep, R, Rj)                         # before separation the jet fills the duct
    Vm = s.mdot / (rho * sh['c'] * (Rj**2 - 0.5 / np.pi * sev * (R**2 - Rj**2)))   # jet carries mdot + backflow
    r = e * R
    a = np.abs(r) / Rj
    u = Vm / 0.817 * np.maximum(0, 1 - a) ** (1 / 7)          # 1/7-power law, mean = 0.817 u_max
    ub = -0.25 * sev * Vm * np.sin(np.pi * (np.abs(r) - Rj) / np.maximum(R - Rj, np.finfo(float).eps))
    u = np.where(a > 1, ub, u)                                # separation bubble: reverse flow
    v = u * e * dR                                            # flow follows the wall slope
    return u, v, r, Rj
