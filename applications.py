"""APPLICATIONS - design profiles for the "Design for" menu.

set  : inputs (shape, D1 in cm, AR = A2/A1, theta deg, V1 m/s, P1 kPa, T1 K, eta)
lock : inputs fixed by the application (greyed out); the player designs the rest
std  : performance standards for the dashboard lights (see rate_design)
   velRed  min velocity reduction [%]          Cp      min pressure recovery coefficient
   eta     min actual efficiency [%]           lossP   max total pressure loss [% of inlet dynamic P]
   lossE   max energy loss [% of inlet KE]     uniform min outlet uniformity [0-1]
   L       max length [m]                      (the flow must also stay attached)
"""
GIVEN = ['fluid', 'D1', 'V1', 'P1', 'T1', 'eta']

APPLICATIONS = [
    dict(name='Free design (general standards)', icon='🛠️', short='Free design',
         info=('Change any input. The dashboard rates the design with general good-practice '
               'standards for a subsonic diffuser.'),
         set=dict(fluid='air', shape='conical', D1=10, AR=2.0, theta=4, V1=20, P1=101.3, T1=300, eta=0.9),
         lock=[],
         std=dict(velRed=50, Cp=0.60, eta=80, lossP=15, lossE=15, uniform=0.90, L=2.0)),
    dict(name='Rocket engine: propellant feed', icon='🚀', short='Rocket engine',
         info=('Liquid propellant leaves the turbopump fast (15 m/s in a 5 cm line). The diffuser slows it '
               'and raises its pressure before the injector. It must be SHORT and LIGHT (0.30 m max), waste '
               'little pressure, and give the injector an EVEN flow. Water is the test fluid, as in cold-flow tests.'),
         set=dict(fluid='water', shape='conical', D1=5, AR=1.96, theta=10, V1=15, P1=300, T1=293, eta=0.9),
         lock=GIVEN,
         std=dict(velRed=60, Cp=0.70, eta=85, lossP=10, lossE=10, uniform=0.90, L=0.30)),
    dict(name='Air conditioning / refrigeration duct', icon='❄️', short='Air conditioning',
         info=('Cooled air (15 °C) leaves a 30 cm duct at 12 m/s. The diffuser slows it so the room outlet is '
               'QUIET with no drafts (about 4 m/s or less), while wasting little fan pressure. Space above the '
               'ceiling limits the length to 1.5 m, and the air should leave evenly.'),
         set=dict(fluid='air', shape='conical', D1=30, AR=1.78, theta=10, V1=12, P1=101, T1=288, eta=0.9),
         lock=GIVEN,
         std=dict(velRed=65, Cp=0.70, eta=85, lossP=10, lossE=10, uniform=0.90, L=1.5)),
]
