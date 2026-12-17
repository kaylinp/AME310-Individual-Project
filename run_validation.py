"""RUN VALIDATION - 8 quantitative checks, each PASS/FAIL.
Run from a terminal:  python run_validation.py   (also writes validation_results.txt)
The app's Validation page calls run_checks() and shows the same results."""
import numpy as np
from diffuser_model import diffuser_model, trapz
from flow_field import flow_field

TOL = 1e-6                                                     # residual limit
W = dict(fluid='water', D1=0.1, D2=0.2, theta=4, V1=5, P1=101, T1=293, eta=0.9)   # baseline water design
A = dict(W, fluid='air', V1=100, T1=300)                                          # same geometry, air


def run_checks():
    """Returns a list of dicts: name, detail (numbers), ok."""
    out = []

    def report(name, detail, ok):
        out.append(dict(name=name, detail=detail, ok=bool(ok)))

    # 1) Textbook example (Cengel, jet-engine diffuser): mdot = 78.8 kg/s, T2 = 303 K when V2 is small.
    #    0.4 m^2 inlet -> D1 = sqrt(4A/pi); D2 = 4 D1 makes V2 small, as in the book.
    d1 = np.sqrt(4 * 0.4 / np.pi)
    s = diffuser_model(dict(fluid='air', D1=d1, D2=4 * d1, theta=4, V1=200, P1=80, T1=283.15, eta=0.9))
    report('1) Textbook example (Çengel jet-engine diffuser)',
           f'mdot {s.mdot:.2f} kg/s (book 78.8), T2 {s.T2:.2f} K (book 303), V2 = {s.V2:.1f} m/s',
           abs(s.mdot / 78.8 - 1) < 0.005 and abs(s.T2 / 303 - 1) < 0.005)

    # 2) Hand calculation, water: V2 = V1 (D1/D2)^2 and P2 = P1 + eta rho (V1^2 - V2^2)/2
    s = diffuser_model(W)
    V2h = W['V1'] * (W['D1'] / W['D2'])**2
    P2h = W['P1'] + W['eta'] * 998 * (W['V1']**2 - V2h**2) / 2000
    report('2) Hand calculation (water)', f'V2 {s.V2:.4f} vs hand {V2h:.4f} m/s, P2 {s.P2:.4f} vs hand {P2h:.4f} kPa',
           abs(s.V2 - V2h) < 1e-9 and abs(s.P2 - P2h) < 1e-9)

    # 3) Mass and energy conservation over 400 random designs per fluid (inside the slider ranges)
    rng, ok3, det = np.random.default_rng(1), True, []
    for fl in ('water', 'air'):
        mE = eE = 0.0
        nFail = nNeg = 0
        for _ in range(400):
            d1 = 0.02 + 0.48 * rng.random()
            v1 = 10 + 190 * rng.random()
            t = dict(A, fluid=fl, D1=d1, D2=d1 * (1.05 + 2.95 * rng.random()), theta=2 + 28 * rng.random(),
                     eta=0.5 + 0.5 * rng.random(), V1=v1 / 15 if fl == 'water' else v1)
            s = diffuser_model(t, uniform=False)
            if not s.ok:
                nFail += 1
                continue
            mE, eE, nNeg = max(mE, s.massErr), max(eE, s.energyErr), nNeg + (s.Sgen < 0)
        det.append(f'{fl}: max mass res {mE:.1e}, max energy res {eE:.1e}, failures {nFail}, Sgen<0 {nNeg}')
        ok3 = ok3 and mE < TOL and eE < TOL and nFail == 0 and nNeg == 0
    report('3) Mass & energy conservation, 400 random designs per fluid', ' | '.join(det), ok3)

    # 4) Low-speed air must match the incompressible formula Cp = eta (1 - (A1/A2)^2)
    s = diffuser_model(dict(A, V1=10))
    cpi = s.etaEff * s.CpIdeal
    report('4) Low-speed air vs incompressible formula', f'Cp {s.Cp:.5f} vs incompressible {cpi:.5f}',
           abs(s.Cp / cpi - 1) < 1e-3)

    # 5) Second law: a perfect attached diffuser (eta = 1) makes no entropy, eta < 1 does
    s1, s2 = diffuser_model(dict(W, eta=1)), diffuser_model(dict(W, eta=0.8))
    report('5) Second law (entropy generation)', f'eta = 1 -> {s1.Sgen:.2e} kW/K, eta = 0.8 -> {s2.Sgen:.4f} kW/K',
           abs(s1.Sgen) < 1e-9 and s2.Sgen > 0)

    # 6) Solver independence: same air design with tolerances 1e-4 ... 1e-12
    P = [diffuser_model(A, t).P2 for t in (1e-4, 1e-6, 1e-8, 1e-10, 1e-12)]
    report('6) Solver-tolerance independence (air)', f'P2 spread {max(P) - min(P):.2e} kPa', max(P) - min(P) < 1e-6)

    # 7) The displayed velocity field carries the same mass flow as the 1-D model
    ee, worst = np.linspace(-1, 1, 4001), 0.0
    for t in (4, 12):                                         # attached and separated
        s = diffuser_model(dict(W, theta=t))
        for x in (0, 0.5 * s.L, s.L):
            u, _, r, _ = flow_field(s, np.full_like(ee, x), ee)
            worst = max(worst, abs(trapz(998 * u * np.pi * np.abs(r), r) / s.mdot - 1))
    report('7) Flow-picture mass flow (attached and separated)', f'worst error {100*worst:.3f} %', worst < 0.01)

    # 8) Total pressure: no loss at eta = 1, a loss when eta < 1 (both fluids)
    ok8, det = True, []
    for fl in ('water', 'air'):
        t = dict(A, fluid=fl, V1=5 if fl == 'water' else 100)
        s1, s2 = diffuser_model(dict(t, eta=1)), diffuser_model(dict(t, eta=0.8))
        det.append(f'{fl}: eta = 1 -> {s1.dP0:.1e} kPa, eta = 0.8 -> {s2.dP0:.4f} kPa')
        ok8 = ok8 and abs(s1.dP0) < 1e-6 and s2.dP0 > 0
    report('8) Total pressure lost only when eta < 1', ' | '.join(det), ok8)
    return out


if __name__ == '__main__':
    res = run_checks()
    lines = []
    for r in res:
        lines += [f"{r['name']}\n   {r['detail']}\n   -> {'PASS' if r['ok'] else 'FAIL'}"]
    lines.append(f"\nSUMMARY: {sum(r['ok'] for r in res)} of {len(res)} checks PASS")
    text = '\n'.join(lines)
    print(text)
    with open('validation_results.txt', 'w', encoding='utf-8') as f:
        f.write(text + '\n')
