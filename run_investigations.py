"""RUN INVESTIGATIONS - the 5 parameter studies for the report, plus the temperature study.
Run from a terminal:  python run_investigations.py   (saves inv1.png ... inv6.png with matplotlib)
The app's Investigations page uses the same data functions and draws them with Plotly."""
import numpy as np
from diffuser_model import diffuser_model

BASE = dict(fluid='water', D1=0.1, D2=0.2, theta=4, V1=5, P1=101, T1=293, eta=0.9)   # baseline design
TH = np.linspace(2, 20, 60)


def val(changes, out):
    """Solve the baseline with some inputs changed; return one result."""
    return getattr(diffuser_model(dict(BASE, **changes), uniform=False), out)


def inv1():
    """Angle and set efficiency -> pressure recovery (separation penalty)."""
    return TH, {e: np.array([val(dict(theta=t, eta=e), 'Cp') for t in TH]) for e in (0.7, 0.8, 0.9, 1.0)}


def inv2():
    """Outlet diameter -> exit speed, pressure rise and length."""
    D2 = np.linspace(0.11, 0.40, 50)
    sol = [diffuser_model(dict(BASE, D2=d), uniform=False) for d in D2]
    return D2 * 100, np.array([q.V2 for q in sol]), np.array([q.P2 - BASE['P1'] for q in sol]), np.array([q.L for q in sol])


def inv3():
    """Water vs air -> pressure recovery vs inlet speed (compressibility)."""
    V = np.linspace(10, 300, 50)
    cp_air = np.array([val(dict(fluid='air', T1=300, V1=v), 'Cp') for v in V])
    return V, cp_air, val({}, 'Cp')


def inv4():
    """Efficiency -> where the kinetic energy goes (pressure rise vs heating)."""
    E = np.linspace(0.5, 1, 40)
    sol = [diffuser_model(dict(BASE, eta=e), uniform=False) for e in E]
    return E, np.array([q.P2 - BASE['P1'] for q in sol]), 1000 * np.array([q.T2 - BASE['T1'] for q in sol])


def inv5():
    """Entropy generation vs angle (2nd-law view of separation), W/K."""
    return TH, {v: 1000 * np.array([val(dict(theta=t, V1=v), 'Sgen') for t in TH]) for v in (3, 5, 7)}


def inv6():
    """Temperature study (air): density, mass flow and pressure rise vs inlet temperature, same speed."""
    T = np.linspace(230, 400, 40)
    sol = [diffuser_model(dict(BASE, fluid='air', V1=100, T1=t), uniform=False) for t in T]
    return T, np.array([q.rho1 for q in sol]), np.array([q.mdot for q in sol]), np.array([q.P2 - q.P1 for q in sol])


if __name__ == '__main__':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def zones(ax):                                   # attached / starting to separate / separated
        ax.axvspan(2, 5, color='tab:green', alpha=0.12, label='attached')
        ax.axvspan(5, 8, color='gold', alpha=0.18, label='starting to separate')
        ax.axvspan(8, 20, color='tab:red', alpha=0.10, label='separated')
        ax.set_xlim(2, 20)

    th, cps = inv1()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for e, cp in cps.items():
        ax.plot(th, cp, lw=2, label=f'η = {e:.1f}')
    zones(ax)
    ax.set(xlabel='wall half-angle θ (deg)', ylabel='$C_p$', title='Inv. 1: pressure recovery vs angle')
    ax.grid(alpha=0.3); ax.legend(); fig.tight_layout(); fig.savefig('inv1.png', dpi=150)

    d, v2, dp, L = inv2()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.5))
    a1.plot(d, v2, lw=2); a1.set(xlabel='$D_2$ (cm)', ylabel='$V_2$ (m/s)'); a1.grid(alpha=0.3)
    a2.plot(d, dp, lw=2, color='C0'); a2.set(xlabel='$D_2$ (cm)', ylabel='ΔP (kPa)'); a2.grid(alpha=0.3)
    b2 = a2.twinx(); b2.plot(d, L, '--', lw=2, color='C3'); b2.set_ylabel('length L (m)', color='C3')
    fig.suptitle('Inv. 2: effect of outlet diameter'); fig.tight_layout(); fig.savefig('inv2.png', dpi=150)

    V, cpa, cpw = inv3()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(V, cpa, lw=2, label='air'); ax.axhline(cpw, color='k', ls='--', label='incompressible')
    ax.set(xlabel='$V_1$ (m/s)', ylabel='$C_p$', title='Inv. 3: compressibility effect (air)')
    ax.grid(alpha=0.3); ax.legend(); fig.tight_layout(); fig.savefig('inv3.png', dpi=150)

    E, dp, dT = inv4()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.5))
    a1.plot(E, dp, lw=2); a1.set(xlabel='η', ylabel='ΔP (kPa)'); a1.grid(alpha=0.3)
    a2.plot(E, dT, lw=2, color='C3'); a2.set(xlabel='η', ylabel='$T_2 - T_1$ (mK)'); a2.grid(alpha=0.3)
    fig.suptitle('Inv. 4: efficiency splits KE into pressure rise and heating')
    fig.tight_layout(); fig.savefig('inv4.png', dpi=150)

    th, sg = inv5()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for v, y in sg.items():
        ax.plot(th, y, lw=2, label=f'$V_1$ = {v} m/s')
    zones(ax)
    ax.set(xlabel='wall half-angle θ (deg)', ylabel='$S_{gen}$ (W/K)', title='Inv. 5: entropy generation vs angle')
    ax.grid(alpha=0.3); ax.legend(); fig.tight_layout(); fig.savefig('inv5.png', dpi=150)

    T, rho, md, dp = inv6()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.5))
    a1.plot(T, rho, lw=2); a1.set(xlabel='$T_1$ (K)', ylabel='ρ₁ (kg/m³)'); a1.grid(alpha=0.3)
    b1 = a1.twinx(); b1.plot(T, md, '--', lw=2, color='C3'); b1.set_ylabel('ṁ (kg/s)', color='C3')
    a2.plot(T, dp, lw=2, color='C2'); a2.set(xlabel='$T_1$ (K)', ylabel='ΔP (kPa)'); a2.grid(alpha=0.3)
    fig.suptitle('Inv. 6: inlet temperature (air, 100 m/s): hotter air is less dense')
    fig.tight_layout(); fig.savefig('inv6.png', dpi=150)
    print('Saved inv1.png ... inv6.png')
