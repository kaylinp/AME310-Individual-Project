"""SKY - where the Sun, Moon and planets really were at Endeavour's last launch (STS-134).

Launch: 16 May 2011, 8:56:28 a.m. EDT = 12:56:28 UTC, Launch Complex 39A, Kennedy Space Center.
Planet positions use NASA/JPL's "approximate positions of the major planets" orbital elements (Standish), good to
a fraction of a degree for 1800-2050. The Moon uses a short low-precision series. Results were checked against
known events: Mercury's greatest western elongation (26.6 deg, 7 May 2011), the Venus-Jupiter conjunction
(0.6 deg, 11 May 2011), Saturn's opposition (3-4 Apr 2011) and the full Moon (17 May 2011).
Everything is returned as unit vectors in an Earth-fixed frame (x: 0 deg lon on the equator, z: north pole),
which is the frame the 3-D globe is drawn in.
"""
import datetime as dt
import numpy as np

LAUNCH_UTC = dt.datetime(2011, 5, 16, 12, 56, 28, tzinfo=dt.timezone.utc)
KSC = (28.6084, -80.6043)                        # Launch Complex 39A latitude, longitude (deg)
OBLIQ = np.radians(23.439)                       # tilt of Earth's axis to the ecliptic

# a [AU], e, I, L, long. perihelion, long. node [deg], then their rates per Julian century
EL = {
    'Mercury': [0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593,
                0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081],
    'Venus': [0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255,
              0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418],
    'EM': [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0,
           0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0],
    'Mars': [1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891,
             0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343],
    'Jupiter': [5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909,
                -0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106],
    'Saturn': [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448,
               -0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794],
}


def _jd(t):
    return t.timestamp() / 86400 + 2440587.5


def _helio(name, T):
    """Heliocentric ecliptic position [AU] from the orbital elements (Kepler's equation)."""
    a, e, I, L, w, O, da, de, dI, dL, dw, dO = EL[name]
    a, e, I, L, w, O = a + da * T, e + de * T, I + dI * T, L + dL * T, w + dw * T, O + dO * T
    om, M = np.radians(w - O), np.radians((L - w) % 360)
    E = M
    for _ in range(30):
        E -= (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    x, y = a * (np.cos(E) - e), a * np.sqrt(1 - e * e) * np.sin(E)
    O, I = np.radians(O), np.radians(I)
    co, so, cO, sO, cI, sI = np.cos(om), np.sin(om), np.cos(O), np.sin(O), np.cos(I), np.sin(I)
    return np.array([(co * cO - so * sO * cI) * x + (-so * cO - co * sO * cI) * y,
                     (co * sO + so * cO * cI) * x + (-so * sO + co * cO * cI) * y,
                     (so * sI) * x + (co * sI) * y])


def _ecl_to_eq(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]])


def _eq_to_ecef(v, t):
    """Rotate by Greenwich mean sidereal time (Earth's spin)."""
    d = _jd(t) - 2451545.0
    g = np.radians((280.46061837 + 360.98564736629 * d) % 360)
    c, s = np.cos(g), np.sin(g)
    return np.array([c * v[0] + s * v[1], -s * v[0] + c * v[1], v[2]])


def _moon_ecl(t):
    d = _jd(t) - 2451545.0
    L, M, F = 218.316 + 13.176396 * d, 134.963 + 13.064993 * d, 93.272 + 13.229350 * d
    lam, bet = np.radians(L + 6.289 * np.sin(np.radians(M))), np.radians(5.128 * np.sin(np.radians(F)))
    return np.array([np.cos(bet) * np.cos(lam), np.cos(bet) * np.sin(lam), np.sin(bet)])


def _unit(v):
    return v / np.linalg.norm(v)


def _elong(a, b):
    return float(np.degrees(np.arccos(np.clip(np.dot(_unit(a), _unit(b)), -1, 1))))


def sky(t=LAUNCH_UTC):
    """Unit vectors (Earth-fixed) to the Sun, Moon and five naked-eye planets, plus their angle from the Sun."""
    T = (_jd(t) - 2451545.0) / 36525
    earth = _helio('EM', T)
    sun = _eq_to_ecef(_ecl_to_eq(-earth), t)
    out = {'Sun': dict(v=_unit(sun).tolist(), elong=0.0)}
    for n in ['Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn']:
        v = _eq_to_ecef(_ecl_to_eq(_helio(n, T) - earth), t)
        out[n] = dict(v=_unit(v).tolist(), elong=round(_elong(v, sun), 1))
    m = _eq_to_ecef(_ecl_to_eq(_moon_ecl(t)), t)
    out['Moon'] = dict(v=_unit(m).tolist(), elong=round(_elong(m, sun), 1))
    return out


def local_altaz(v, lat=KSC[0], lon=KSC[1]):
    """Altitude / azimuth (deg) of an Earth-fixed direction seen from a place on the ground."""
    la, lo = np.radians(lat), np.radians(lon)
    e = np.array([-np.sin(lo), np.cos(lo), 0])
    n = np.array([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)])
    u = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    v = np.asarray(v)
    return (float(np.degrees(np.arcsin(np.dot(v, u)))),
            float(np.degrees(np.arctan2(np.dot(v, e), np.dot(v, n))) % 360))


if __name__ == '__main__':
    S = sky()
    for k, d in S.items():
        print(f"{k:8s} angle from Sun {d['elong']:6.1f} deg   alt/az at KSC {local_altaz(d['v'])}")
