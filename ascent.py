"""ASCENT - the real flight of Space Shuttle Endeavour, STS-134 (16 May 2011), and the air it flew through.

Sources (all checked):
  * Ascent timeline, altitudes and inertial velocities: CBS News STS-134 flight data (NASA flight plan).
  * Engine data: RS-25 / SSME (chamber 20.64 MPa, ~3,300 C, O/F 6.03, HPFTP 35,360 rpm and 45 MPa,
    HPOTP 28,120 rpm and 30 MPa).
  * SRBs: 123 s burn, jettisoned at ~2 min and ~45 km, 8 separation motors each, parachute recovery.
  * External tank: 46.9 m x 8.4 m, LH2 at -253 C, LOX at -183 C, jettisoned seconds after MECO.
  * Cabin: 14.7 psia (101.3 kPa), O2 partial pressure ~3.2 psia, each cabin fan ~1,400 lb/h (0.176 kg/s).
  * Pad: sound-suppression water tower of ~300,000 US gal, white clouds at liftoff are wet steam.
  * Air outside: U.S. Standard Atmosphere 1976.
"""
import numpy as np

G0, R_AIR, RE = 9.80665, 287.053, 6356.766          # m/s^2, J/kg-K, effective Earth radius km (US76)

# --------------------------------------------------------------------------------------------- atmosphere
_LAYERS = [  # base geopotential altitude km, base T K, lapse K/km, base P Pa  (US Standard Atmosphere 1976)
    (0.0, 288.15, -6.5, 101325.0), (11.0, 216.65, 0.0, 22632.06), (20.0, 216.65, 1.0, 5474.889),
    (32.0, 228.65, 2.8, 868.0187), (47.0, 270.65, 0.0, 110.9063), (51.0, 270.65, -2.8, 66.93887),
    (71.0, 214.65, -2.0, 3.956420)]
_HIGH = np.array([  # geometric km, P Pa, T K (US76 tables above 86 km)
    (86, 0.3734, 186.87), (90, 0.1836, 186.87), (100, 0.03201, 195.08), (110, 0.007104, 240.0),
    (120, 0.002538, 360.0), (150, 4.542e-4, 634.4), (200, 8.474e-5, 854.6), (300, 8.770e-6, 976.0),
    (400, 1.452e-6, 995.8)])


def atmosphere(z_km):
    """Pressure [kPa], temperature [K] and density [kg/m^3] of the air outside at geometric altitude z."""
    z = max(0.0, float(z_km))
    if z >= 86.0:
        zz = min(z, 400.0)
        P = float(np.exp(np.interp(zz, _HIGH[:, 0], np.log(_HIGH[:, 1]))))
        T = float(np.interp(zz, _HIGH[:, 0], _HIGH[:, 2]))
        Mbar = 28.9644 if z < 100 else 28.9644 - (min(z, 200) - 100) * 0.06     # air gets lighter up high
        rho = P / (8314.46 / Mbar * T)
        return P / 1000, T, rho
    h = RE * z / (RE + z)                               # geopotential altitude
    for hb, Tb, L, Pb in reversed(_LAYERS):
        if h >= hb:
            break
    T = Tb + L * (h - hb)
    if L == 0:
        P = Pb * np.exp(-G0 * (h - hb) * 1000 / (R_AIR * Tb))
    else:
        P = Pb * (T / Tb) ** (-G0 / (R_AIR * L / 1000))
    return P / 1000, T, P / (R_AIR * T)


# --------------------------------------------------------------------------------------------- the real flight
# Time after liftoff [s], altitude [km], inertial velocity [mph] (STS-134 flight data; 123 s value interpolated)
TRAJ = np.array([
    (0, 0.0, 623), (10, 0.24, 920), (20, 1.22, 1010), (30, 3.4, 1150), (40, 5.4, 1290), (50, 7.9, 1440),
    (62, 11.3, 1664), (90, 26.0, 2400), (123, 45.1, 3550), (133, 51.5, 3743), (180, 75.0, 4600),
    (234, 96.0, 5523), (302, 107.5, 7432), (364, 108.3, 9682), (430, 106.5, 13200), (509, 104.6, 17605),
    (527, 104.8, 17605)])
CABIN_KPA, CABIN_PSIA = 101.3, 14.7


def flight_state(t):
    """Altitude km, velocity m/s, outside P kPa, T K, rho at time t after liftoff (t < 0: on the pad)."""
    t = float(t)
    if t <= 0:
        z, v = 0.0, 0.0
    else:
        z = float(np.interp(t, TRAJ[:, 0], TRAJ[:, 1]))
        v = float(np.interp(t, TRAJ[:, 0], TRAJ[:, 2])) * 0.44704
    P, T, rho = atmosphere(z)
    return dict(t=t, z=z, v=v, P=P, T=T, rho=rho, dP=CABIN_KPA - P)


def met(t):
    s = 'T−' if t < 0 else 'T+'
    t = abs(int(round(t)))
    return f'{s}{t // 60:02d}:{t % 60:02d}'


# --------------------------------------------------------------------------------------------- course tables
# Table B.1.2 (Borgnakke & Sonntag): saturated water, pressure entry. P kPa, Tsat C, hf, hfg, hg kJ/kg
B12 = np.array([
    (0.6113, 0.01, 0.00, 2501.3, 2501.3), (1, 6.98, 29.29, 2484.89, 2514.18), (2, 17.50, 73.47, 2460.02, 2533.49),
    (5, 32.88, 137.79, 2423.66, 2561.45), (10, 45.81, 191.81, 2392.82, 2584.63), (15, 53.97, 225.91, 2373.14, 2599.06),
    (20, 60.06, 251.38, 2358.33, 2609.70), (50, 81.33, 340.47, 2305.40, 2645.87), (100, 99.62, 417.44, 2258.02, 2675.46),
    (200, 120.23, 504.68, 2201.96, 2706.63), (500, 151.86, 640.21, 2108.47, 2748.67), (1000, 179.91, 762.79, 2015.29, 2778.08),
    (2000, 212.42, 908.77, 1890.74, 2799.51), (5000, 263.99, 1154.21, 1640.12, 2794.33),
    (10000, 311.06, 1407.53, 1317.14, 2724.67), (15000, 342.24, 1610.45, 1000.04, 2610.49),
    (20000, 365.81, 1826.18, 583.56, 2409.74), (22089, 374.14, 2099.26, 0.0, 2099.26)])
WATER_TC, WATER_PC = 647.3, 22.12                       # Table A.2: K, MPa
R_WATER, R_H2, R_O2 = 0.4615, 4.1243, 0.2598           # Table A.5, kJ/kg-K
H2_TC, H2_PC, O2_TC, O2_PC = 33.2, 1.30, 154.6, 5.04   # Table A.2: K, MPa
RHO_LH2, RHO_LOX = 70.8, 1141.0                         # liquid densities, kg/m^3 (not in the course tables)


def tsat(P_kpa):
    """Saturation temperature [C] of water at P, interpolated in Table B.1.2 (log P)."""
    P = float(np.clip(P_kpa, B12[0, 0], B12[-1, 0]))
    return float(np.interp(np.log(P), np.log(B12[:, 0]), B12[:, 1]))


def water_phase(P_kpa, T_c):
    """Compressed liquid / saturated mixture / superheated vapor / supercritical, as decided in class."""
    if P_kpa > B12[-1, 0] and T_c > B12[-1, 1]:
        return 'supercritical fluid'
    if P_kpa > B12[-1, 0]:
        return 'compressed liquid'
    Ts = tsat(P_kpa)
    if abs(T_c - Ts) < 0.25:
        return 'saturated liquid-vapor mixture'
    return 'superheated vapor' if T_c > Ts else 'compressed liquid'


# --------------------------------------------------------------------------------------------- game stages
STAGES = [
    dict(id='brief', te=-540, n='0', title='Crew briefing', when='T−9:00 hold', tag='Meet the stack',
         t0=-30, t1=-20, cam='pad', event='On Pad 39A, fueled and ready',
         drop=None),
    dict(id='mes', te=-6.6, n='1', title='Main engine start', when='T−6.6 s', tag='Turbopump diffusers',
         t0=-17, t1=2, cam='engines', event='Three RS-25 engines light; sound-suppression water flashes to steam',
         drop=None),
    dict(id='maxq', te=62, n='2', title='Liftoff to Max Q', when='T+0 to T+1:02', tag='Dynamic pressure',
         t0=-1, t1=66, cam='climb', event='SRBs ignite, roll program, throttle bucket, Max Q at 754 psf',
         drop=None),
    dict(id='srb', te=123, n='3', title='SRB separation', when='T+2:03', tag='Drop the boosters',
         t0=96, t1=150, cam='srb', event='Booster burnout at ~45 km; 16 separation motors push them away',
         drop='SRB'),
    dict(id='steam', te=302, n='4', title='Superheated exhaust', when='T+2:13 to T+5:02', tag='Phase of the exhaust',
         t0=150, t1=310, cam='plume', event='OMS assist, negative return, press to ATO: only the orbiter engines burn',
         drop=None),
    dict(id='meco', te=509, n='5', title='MECO and tank separation', when='T+8:29', tag='Drop the tank',
         t0=470, t1=560, cam='et', event='Main engine cut-off at 7.9 km/s; the external tank is jettisoned',
         drop='ET'),
    dict(id='orbit', te=2216, n='6', title='Orbit: Junie\'s air vent', when='T+36:56 OMS-2', tag='Cabin diffuser',
         t0=2216, t1=2300, cam='cabin', event='In orbit: suits off, cabin fans on, design the vent diffuser',
         drop=None),
]
STAGE_IDS = [s['id'] for s in STAGES]
ORBIT_KM = 350.0                                        # ISS-height orbit for the docking (51.6 deg inclination)
for _s in STAGES:                                       # outside air at the event of every stage
    _s['state'] = flight_state(_s['te'])
STAGES[-1]['state'] = dict(flight_state(527), z=ORBIT_KM, v=7700.0,
                           **{k: v for k, v in zip(('P', 'T', 'rho'), atmosphere(ORBIT_KM))})
STAGES[-1]['state']['dP'] = CABIN_KPA - STAGES[-1]['state']['P']
