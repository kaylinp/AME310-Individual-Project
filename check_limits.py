"""CHECK LIMITS - operating-limit and physical-validity warnings.
level: 0 OK (green), 1 caution (yellow), 2 invalid (red)."""
from fluid_props import fluid_props


def check_limits(inp, s):
    msgs, level = [], 0

    def add(m, lvl):
        nonlocal level
        msgs.append((m, lvl))
        level = max(level, lvl)

    if not s.ok:
        add('INVALID: no solution for the exit velocity. Results not valid.', 2)
    elif not s.conserved:
        add('INVALID: mass/energy balance not satisfied.', 2)
    if s.Ma1 >= 1:
        add('INVALID: supersonic inlet (Ma >= 1), shocks not modeled.', 2)
    elif s.Ma1 > 0.8:
        add('CAUTION: inlet Mach > 0.8, model less reliable.', 1)
    if s.sep == 2:
        add(f"⚠ FLOW SEPARATION: half-angle {inp['theta']:.1f}° > {s.full:g}° ({s.shape}), backflow at the walls.", 1)
    elif s.sep == 1:
        add(f"⚠ SEPARATION WARNING: half-angle {inp['theta']:.1f}° > {s.onset:g}° ({s.shape}), "
            f"flow starting to separate.", 1)
    elif s.riskLvl == 1:
        add(f"Separation risk moderate: {inp['theta']:.1f}° is close to the {s.onset:g}° onset for a {s.shape} "
            f"diffuser.", 0)
    if s.sep > 0:
        add(f"Efficiency cut from {100*inp['eta']:.0f}% to {100*s.etaEff:.0f}% by separation.", 1)
    if s.Sgen < -1e-9:
        add('INVALID: entropy generation < 0 (2nd law).', 2)
    if inp['fluid'] == 'air':
        g = fluid_props('air')
        if inp['T1'] < 2 * g['Tc'] or inp['P1'] > 0.25 * g['Pc']:
            add('CAUTION: ideal-gas check (Table A.2) marginal.', 1)
    if level == 0:
        msgs.append(('All operating limits satisfied. Flow attached.', 0))
    return msgs, level
