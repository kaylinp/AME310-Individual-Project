"""FLUID PROPERTIES - working-fluid property values.

air   : ideal gas, constant specific heats (Table A.5), critical point (Table A.2)
water : incompressible liquid near 20 C (Table B.1.1: v = 0.001002 m^3/kg; Table A.4: c)
lh2, lox : liquid hydrogen / liquid oxygen for the Space Shuttle turbopumps, treated as incompressible liquids
"""


def fluid_props(fluid):
    if fluid == 'air':
        cp, cv = 1.004, 0.717                       # kJ/kg-K (Table A.5)
        return dict(cp=cp, cv=cv, R=cp - cv, k=cp / cv,
                    Tc=132.5, Pc=3770.0)            # critical point K, kPa (Table A.2)
    if fluid == 'lh2':                              # liquid hydrogen near 20 K (not in the course tables)
        return dict(rho=70.8, c=9.7)
    if fluid == 'lox':                              # liquid oxygen near 90 K (not in the course tables)
        return dict(rho=1141.0, c=1.7)
    return dict(rho=998.0, c=4.18)                  # kg/m^3, kJ/kg-K
