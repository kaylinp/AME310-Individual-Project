"""SHAPES - the three diffuser geometries and their (simplified) separation behaviour.

All three use the same 1-D thermodynamics; the shape only changes
  * the wall contour (what the picture draws and how long the diffuser is), and
  * when the boundary layer separates (onset / full separation half-angle) and the attached-flow quality.

conical      round cone, straight wall. Separation starts above 5°, full separation above 8°.
rectangular  square duct whose four flat walls all diverge (pyramid). For the same area ratio and angle it is
             shorter than a cone (a square of the same area is narrower than the circle), but the slow fluid in
             the four corners separates first: onset 4°, full 7°, and 5 % lower attached efficiency.
curved       round "trumpet" whose wall is shaped so the static pressure rises at a CONSTANT rate along the
             length (ideal flow). The adverse pressure gradient is spread evenly instead of being strongest at
             the inlet, so the boundary layer survives a larger MEAN half-angle: onset 7°, full 11°.
             θ is the mean half-angle: L = (D2 - D1) / (2 tan θ).
These limits are teaching values in the spirit of the classic diffuser stall maps, not CFD results.
"""
import numpy as np

SHAPES = {
    'conical': dict(name='Conical', icon='', onset=5.0, full=8.0, k=1.00, c=np.pi,
                    blurb='Round cone with straight walls. The classic design: simple and well understood.'),
    'rectangular': dict(name='Rectangular', icon='', onset=4.0, full=7.0, k=0.95, c=4.0,
                        blurb='Square duct, four flat diverging walls. Shortest for a given angle and easy to '
                              'build from sheet metal, but the corners separate first.'),
    'curved': dict(name='Curved (trumpet)', icon='', onset=7.0, full=11.0, k=1.00, c=np.pi,
                   blurb='Wall contour that makes the pressure rise at a constant rate. Spreads the adverse '
                         'pressure gradient evenly, so the flow stays attached at a larger mean angle.'),
}
SHAPE_KEYS = list(SHAPES)


def shape_of(s):
    return SHAPES[getattr(s, 'shape', 'conical') if not isinstance(s, dict) else s.get('shape', 'conical')]


def half_sizes(s):
    """Inlet and exit half-size seen in the side view: radius (round) or half-side (square)."""
    sh = shape_of(s)
    if sh['c'] == 4.0:                                   # square: side a = sqrt(A)
        a1 = np.sqrt(np.pi) * s.D1 / 2
        return a1 / 2, a1 / 2 * s.D2 / s.D1
    return s.D1 / 2, s.D2 / 2


def length(shape, D1, D2, theta):
    """Diffuser length for wall (mean) half-angle theta [deg]."""
    h1, h2 = D1 / 2, D2 / 2
    if SHAPES[shape]['c'] == 4.0:
        h1, h2 = h1 * np.sqrt(np.pi) / 2, h2 * np.sqrt(np.pi) / 2
    return (h2 - h1) / np.tan(np.radians(theta))


def wall(s, x):
    """Wall half-size R(x) and slope dR/dx along the duct (straight pipes before 0 and after L)."""
    x = np.asarray(x, dtype=float)
    R1, R2 = half_sizes(s)
    L = s.L
    xi = np.clip(x / L, 0, 1)
    inside = (x >= 0) & (x <= L)
    if getattr(s, 'shape', 'conical') == 'curved':
        cpi = 1 - (R1 / R2) ** 4                         # = 1 - 1/AR^2
        base = 1 - cpi * xi
        R = R1 * base ** -0.25                           # A ~ 1/V and V^2 falls linearly -> dP/dx constant
        dR = R1 * 0.25 * cpi / L * base ** -1.25 * inside
    else:
        R = R1 + (R2 - R1) * xi
        dR = (R2 - R1) / L * inside
    return R, dR


def separation(shape, theta):
    """(state 0/1/2, efficiency factor, risk 0..1) for a shape and half-angle."""
    sh = SHAPES[shape]
    on, fu = sh['onset'], sh['full']
    state = int(theta > on) + int(theta > fu)
    factor = sh['k'] * max(0.2, 1 - 0.05 * max(0.0, theta - on))
    risk = float(np.clip((theta - 0.6 * on) / (fu - 0.6 * on), 0, 1))
    return state, factor, risk


RISK_TXT = ['LOW', 'MODERATE', 'HIGH', 'SEPARATED']


def risk_level(shape, theta):
    """0 low (< 80 % of onset), 1 moderate (near the limit), 2 high (starting), 3 separated."""
    sh = SHAPES[shape]
    if theta > sh['full']:
        return 3
    if theta > sh['onset']:
        return 2
    return 1 if theta > 0.8 * sh['onset'] else 0
