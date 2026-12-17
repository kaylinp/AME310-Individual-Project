"""MISSION CONTENT - what each stage of Mission Endeavour teaches, at three levels, and its Go / No-Go questions.

LEARN[stage][level] = list of blocks: ('md', markdown) or ('tex', LaTeX). Levels: 0 Beginner, 1 Intermediate,
2 Advanced. QUIZ[stage][level] = list of questions: multiple choice dict(q, o, a, why) or numeric
dict(q, num, tol, unit, why) (tol is the allowed relative error). Every numeric answer is computed here from the
course tables (Borgnakke & Sonntag) or the cited flight data, so the text and the answer key cannot disagree.
"""
import numpy as np
import ascent

# ------------------------------------------------------------------------------------------- numbers used below
RHO_W = 997.0                                    # Table A.4, water
dP_water = 0.5 * RHO_W * (15**2 - 6**2) / 1000                     # kPa, ideal, AR 2.5
dP_water_eta = 0.85 * dP_water
dP_lh2 = 0.9 * ascent.RHO_LH2 * (300**2 - 100**2) / 2 / 1e6       # MPa
V_lox = np.sqrt(dP_lh2 * 1e6 * 2 / (0.9 * ascent.RHO_LOX * (1 - 1 / 9)))
dT_lh2 = 0.1 * (300**2 - 100**2) / 2 / 1000 / 9.7                 # K
P_mq, T_mq, rho_mq = ascent.atmosphere(11.3)
q_mq = 754 * 47.880258 / 1000                                      # 754 psf -> kPa
V_mq = np.sqrt(2 * q_mq * 1000 / rho_mq)
a_mq = np.sqrt(1.4 * 287 * T_mq)
T0_mq = T_mq + V_mq**2 / (2 * 1004)
P_srb, T_srb, rho_srb = ascent.atmosphere(45.1)
F_win = (ascent.CABIN_KPA - P_srb) * 0.25                          # kN
V_noz = np.sqrt(2 * 1.872e3 * (3573 - 1000))                       # water vapour cp, Table A.5
Pc_kpa = 20640.0
Ts_ch = ascent.tsat(Pc_kpa)
Ts_ch_lin = 365.81 + 0.64 * (369.89 - 365.81)                      # linear interpolation as done by hand
Tr_ch, Pr_ch = 3573 / ascent.WATER_TC, 20.64 / ascent.WATER_PC
rho_ch = Pc_kpa / (ascent.R_WATER * 3573)
OF_st = 31.999 / (2 * 2.016)                                       # stoichiometric O/F by mass
y_h2o = (6.03 + 6.03 / OF_st) / 7.03                               # mass fraction of water, O/F = 6.03
m_prop = 106261 + 629340                                           # kg, ET propellant
mdot_tot = m_prop / 509
mdot_h2_eng = mdot_tot / 3 / 7.03
A_feed = mdot_h2_eng / (ascent.RHO_LH2 * 10)
KE_meco = 7870**2 / 2 / 1e6                                        # MJ/kg
boil = 2675.46 - 104.87                                            # hg(100 kPa) - hf(25 C), Tables B.1.2, B.1.1
rho_cab = 101.3 / (0.287 * 295)
V1_cab = 0.176 / (rho_cab * np.pi * 0.1**2 / 4)
dT_cab = (18.7**2 - 5.9**2) / (2 * 1004)
dP_cab = 0.5 * rho_cab * (18.7**2 - 5.9**2)


def mc(q, o, a, why):
    return dict(q=q, o=o, a=a, why=why)


def nm(q, num, tol, unit, why):
    return dict(q=q, num=float(num), tol=tol, unit=unit, why=why)


LEVELS = ['Beginner', 'Intermediate', 'Advanced']
LEVEL_INFO = ['New to engineering: ideas in plain words, no calculator needed.',
              'Have taken some thermo: equations, tables and short calculations.',
              'Ready for the full engineering picture: derivations, assumptions and numbers to compute.']

LEARN, QUIZ = {}, {}

# =========================================================================================== 0 briefing
LEARN['brief'] = [
    [('md', "**Welcome aboard, Kaylin and Junie.** This game follows the real flight of Space Shuttle **Endeavour** on its last "
            "launch, **STS-134, 16 May 2011, 8:56 a.m. EDT**, from Launch Complex 39A in Florida. As the Shuttle climbs, the air "
            "outside gets thinner and thinner, and at certain points the Shuttle **drops parts it no longer needs**: first the two "
            "solid rocket boosters, then the big orange external tank."),
     ('md', "**What is a diffuser?** A duct that gets **wider**. A flow that enters it **slows down**, and the energy of its "
            "motion turns into **higher pressure**. A **nozzle** is the opposite: it speeds the flow up and the pressure drops."),
     ('md', "**Where are the diffusers on the Shuttle?**\n"
            "1. **Inside every main engine.** Each RS-25 engine has turbopumps. A spinning impeller flings the propellant outward "
            "very fast, then a **diffuser** slows it down so its pressure climbs high enough to force it into the combustion "
            "chamber (about 20.6 MPa, roughly 200 times the air pressure you live in).\n"
            "2. **In the crew cabin.** Fans push air through ducts; a **diffuser** at each vent slows the air into a gentle breeze."),
     ('md', "**How to play:** each stage plays a real moment of the flight in 3D. Read *Learn*, try *Diffuser at work*, then "
            "answer the *Go / No-Go* questions. Get them all right and Mission Control gives you a **GO** for the next stage.")],
    [('md', "Every device in this game is studied as a **control volume in steady state, steady flow (SSSF)**, exactly as in "
            "class (nozzle / diffuser / turbine / compressor notes). For one inlet and one exit:"),
     ('tex', r"\dot m=\rho_1A_1V_1=\rho_2A_2V_2"),
     ('tex', r"\dot Q-\dot W+\dot m\left(h_1+\frac{V_1^2}{2}+gz_1\right)=\dot m\left(h_2+\frac{V_2^2}{2}+gz_2\right)"),
     ('md', "For a diffuser the usual assumptions are: well insulated and fast flow, so **Q̇ ≈ 0**; no shaft, so **Ẇ = 0**; "
            "inlet and exit at the same height, so **ΔPE ≈ 0**. What is left:"),
     ('tex', r"h_1+\frac{V_1^2}{2}=h_2+\frac{V_2^2}{2}"),
     ('md', "The **pressure recovery coefficient** says how much of the inlet dynamic pressure became static pressure:"),
     ('tex', r"C_p=\frac{P_2-P_1}{\tfrac12\rho_1V_1^2}\qquad C_{p,\text{ideal}}=1-\frac{1}{AR^2},\quad AR=\frac{A_2}{A_1}"),
     ('md', "**The stack:** external tank 46.9 m × 8.4 m; each SRB 45.5 m × 3.71 m; orbiter 37.2 m long with a 23.8 m wingspan.")],
    [('md', "For an **incompressible liquid** (the propellant in the pumps) the enthalpy change is h₂ − h₁ = (u₂ − u₁) + v(P₂ − P₁). "
            "If the flow were perfect, u would not change and the energy equation gives the **ideal pressure rise**:"),
     ('tex', r"P_2-P_1\big|_{\text{ideal}}=\frac{\rho}{2}\left(V_1^2-V_2^2\right)=\frac{\rho V_1^2}{2}\left(1-\frac{1}{AR^2}\right)"),
     ('md', "A real diffuser recovers only a fraction **η** of that; the rest of the kinetic energy becomes internal energy "
            "(friction heats the fluid) and the total pressure P₀ = P + ½ρV² falls:"),
     ('tex', r"\eta=\frac{(P_2-P_1)_{\text{actual}}}{(P_2-P_1)_{\text{ideal}}},\qquad \Delta T=\frac{(1-\eta)\,(V_1^2-V_2^2)}{2c}"),
     ('md', "If the wall opens too fast (half-angle above about **5° for a cone**, 4° for a rectangular duct, 7° mean for a "
            "curved trumpet), the slow fluid near the wall cannot climb the rising pressure: the boundary layer **separates**, "
            "backflow forms, η collapses and the outlet flow becomes uneven. That is the trade-off you will design around twice: "
            "in the engine's fuel pump (stage 1) and in the cabin air vent (stage 6).")],
]
QUIZ['brief'] = [
    [mc('What does a diffuser do to a slow (subsonic) flow?', ['Speeds it up and lowers its pressure', 'Slows it down and raises its pressure',
        'Burns it to make thrust', 'Cools it below freezing'], 1, 'A diffuser widens, so the flow slows and its kinetic energy becomes pressure.'),
     mc('Where do diffusers work on the Space Shuttle in this game?', ['In the turbopumps of the main engines and in the cabin air vents',
        'In the nozzles of the solid rocket boosters', 'On the wing tips', 'In the orange foam of the tank'], 0,
        'Pump diffusers raise the propellant pressure; vent diffusers give the crew a gentle breeze.'),
     mc('What is the big orange part of the stack?', ['A solid rocket booster', 'The external tank holding liquid hydrogen and liquid oxygen',
        'The orbiter', 'The launch tower'], 1, 'The external tank feeds the three main engines. The orange color is its foam insulation.')],
    [mc('Which energy equation fits an insulated diffuser with no shaft and no height change?', [r'h₁ + V₁²/2 = h₂ + V₂²/2', 'Q = W',
        'h₁ = h₂', 'P₁V₁ = P₂V₂'], 0, 'Q̇ ≈ 0, Ẇ = 0 and ΔPE ≈ 0 leave only enthalpy and kinetic energy.'),
     mc('Water enters a diffuser whose exit area is 3 times its inlet area. What is V₂?', ['3 V₁', 'V₁ / 3', 'V₁ / 9', 'V₁'], 1,
        'Mass balance with constant density: A₁V₁ = A₂V₂, so V₂ = V₁ A₁/A₂ = V₁/3.'),
     mc('What is the ideal pressure recovery coefficient for an area ratio of 2?', ['0.25', '0.50', '0.75', '1.00'], 2,
        'Cp,ideal = 1 − 1/AR² = 1 − 1/4 = 0.75.')],
    [nm('Water (ρ = 997 kg/m³, Table A.4) enters a diffuser at 15 m/s and leaves at 6 m/s. Ideal pressure rise, in kPa?', dP_water, 0.02, 'kPa',
        f'ΔP = ½ρ(V₁² − V₂²) = ½ · 997 · (225 − 36) = {dP_water*1000:,.0f} Pa = {dP_water:.1f} kPa.'),
     nm('The same diffuser has an efficiency of 0.85. Actual pressure rise, in kPa?', dP_water_eta, 0.02, 'kPa',
        f'ΔP = η ΔP_ideal = 0.85 × {dP_water:.1f} = {dP_water_eta:.1f} kPa.'),
     nm('Ideal pressure recovery coefficient for AR = 3 (give a decimal)?', 1 - 1 / 9, 0.01, '',
        'Cp,ideal = 1 − 1/9 = 0.889.')],
]

# =========================================================================================== 1 main engine start
LEARN['mes'] = [
    [('md', "**T−16 s:** the pad's water tower (about **300,000 gallons**) starts pouring water onto the launch platform and "
            "into the flame trench to soak up the sound. **T−6.6 s:** the three **RS-25 main engines** start, one after another "
            "a fraction of a second apart. Their exhaust boils the water, and that is the giant **white cloud**: wet steam, not smoke."),
     ('md', "**The turbopump.** Liquid hydrogen arrives from the tank at low pressure. The **high-pressure fuel turbopump** "
            "spins at about **35,360 rpm** and raises it to about **45 MPa**. It does this in two moves, again and again:\n"
            "- the **impeller** (spinning blades) flings the liquid outward, giving it a lot of **speed**;\n"
            "- the **diffuser** (fixed channels that widen) **slows it down**, and the speed becomes **pressure**.\n\n"
            "Open the **Engine cut-away** view above to watch it: fast red particles leave the impeller, then turn blue (slow) "
            "in the diffuser while the pressure climbs."),
     ('md', "**Your job in this stage:** design one diffuser channel of the fuel pump in *Diffuser at work* so it meets all "
            "eight engineering standards. Then answer the Go / No-Go questions.")],
    [('md', "The propellant is a **liquid**, so we treat it as **incompressible** (constant density), like water in class. "
            "With the efficiency η of the channel:"),
     ('tex', r"P_2-P_1=\eta\,\frac{\rho}{2}\left(V_1^2-V_2^2\right),\qquad V_2=\frac{V_1}{AR}"),
     ('md', f"**Why the hydrogen pump spins faster.** Liquid hydrogen is very light: ρ ≈ {ascent.RHO_LH2:g} kg/m³, against "
            f"{ascent.RHO_LOX:g} kg/m³ for liquid oxygen. For the same pressure rise, ρV² must be the same, so hydrogen must move "
            f"about √({ascent.RHO_LOX:g}/{ascent.RHO_LH2:g}) ≈ **{np.sqrt(ascent.RHO_LOX/ascent.RHO_LH2):.1f} times faster**. "
            "That is why the fuel pump runs at 35,360 rpm (oxidizer pump: 28,120 rpm) and needs three impeller + diffuser stages."),
     ('md', f"**What phase is the hydrogen in?** Table A.2 gives hydrogen's critical point: T_c = {ascent.H2_TC} K, "
            f"P_c = {ascent.H2_PC} MPa. In the pump it is at about 20 K (−253 °C), below T_c, and at up to 45 MPa, far above "
            "its saturation pressure: a **compressed liquid**. The pad water at 25 °C and 101.3 kPa is also a compressed "
            "(subcooled) liquid, because T < T_sat = 99.6 °C (Table B.1.2 at 100 kPa)."),
     ('md', "*Note: liquid hydrogen and liquid oxygen are not in our course tables, so their densities (70.8 and 1,141 kg/m³) "
            "come from NASA data and are used as constants.*")],
    [('md', "Start from the steady-flow energy equation with Q̇ = Ẇ = 0 and ΔPE = 0 and write h = u + Pv:"),
     ('tex', r"(u_2-u_1)+v\,(P_2-P_1)=\frac{V_1^2-V_2^2}{2}"),
     ('md', "In a perfect channel the internal energy does not change, giving the ideal rise. In a real channel a fraction "
            "(1 − η) of the kinetic energy given up becomes internal energy, so the liquid warms slightly:"),
     ('tex', r"u_2-u_1=c\,\Delta T=(1-\eta)\,\frac{V_1^2-V_2^2}{2}\;\Rightarrow\;\Delta T=\frac{(1-\eta)(V_1^2-V_2^2)}{2c}"),
     ('md', "For hydrogen this heating matters: the liquid is only a few kelvin below boiling at the pump inlet, and any vapor "
            "bubbles (cavitation) would wreck the impeller. A diffuser that **separates** (wall angle too steep) wastes more "
            "energy as heat **and** sends an uneven flow to the next impeller, so pump designers keep the channel angle small."),
     ('md', "The numbers in the design task are **teaching values** sized like one stage of the real pump: liquid leaving the "
            "impeller at 300 m/s into a 3 cm equivalent channel at 15 MPa. The real pump stacks three such stages to reach 45 MPa.")],
]
QUIZ['mes'] = [
    [mc('Inside the fuel turbopump, which part turns speed into pressure?', ['The impeller', 'The diffuser', 'The nozzle', 'The tank'], 1,
        'The impeller adds speed; the widening diffuser channels slow the liquid and its pressure rises.'),
     mc('What is the huge white cloud around the pad at engine start?', ['Smoke from burning fuel', 'Wet steam from the boiled sound-suppression water',
        'Frost falling off the tank', 'Dust from the flame trench'], 1, 'About 300,000 gallons of water are boiled by the exhaust: the cloud is wet steam.'),
     mc('About how fast does the high-pressure fuel turbopump spin?', ['120 rpm', '3,600 rpm', '35,360 rpm', '360,000 rpm'], 2,
        'Roughly 35,360 revolutions per minute: about 590 turns every second.')],
    [mc('Liquid hydrogen at 20 K (−253 °C) and 45 MPa is a…', ['superheated vapor', 'saturated liquid-vapor mixture', 'compressed liquid', 'ideal gas'], 2,
        'T is below hydrogen\'s critical temperature (33.2 K, Table A.2) and P is far above its saturation pressure, so it is a compressed liquid.'),
     mc('For the same pressure rise, how much faster must liquid hydrogen move than liquid oxygen?', ['About the same', 'About 2 times', 'About 4 times', 'About 16 times'], 2,
        f'ρV² must match, so V_H₂ / V_O₂ = √(1141/70.8) ≈ {np.sqrt(ascent.RHO_LOX/ascent.RHO_LH2):.1f}.'),
     mc('Sound-suppression water at 25 °C and 101.3 kPa is a…', ['compressed (subcooled) liquid', 'saturated mixture', 'superheated vapor', 'solid'], 0,
        'At 101.3 kPa water boils at about 100 °C (Table B.1.2). 25 °C is below that, so it is a compressed liquid.')],
    [nm('Liquid hydrogen (ρ = 70.8 kg/m³) enters a pump diffuser at 300 m/s and leaves at 100 m/s with η = 0.90. Pressure rise, in MPa?', dP_lh2, 0.02, 'MPa',
        f'ΔP = η ρ (V₁² − V₂²)/2 = 0.9 · 70.8 · (90,000 − 10,000)/2 = {dP_lh2*1e6:,.0f} Pa = {dP_lh2:.2f} MPa.'),
     nm('Liquid oxygen (ρ = 1,141 kg/m³) must get the same pressure rise in a diffuser with AR = 3 and η = 0.90. Inlet speed, in m/s?', V_lox, 0.03, 'm/s',
        f'ΔP = η ρ V₁² (1 − 1/9)/2 → V₁ = √(2ΔP / (0.9 · 1141 · 8/9)) = {V_lox:.1f} m/s.'),
     nm('In that hydrogen diffuser, 10 % of the kinetic energy given up becomes internal energy. Temperature rise of the LH₂ (c ≈ 9.7 kJ/kg·K), in K?', dT_lh2, 0.05, 'K',
        f'ΔKE = (300² − 100²)/2 = 40 kJ/kg; 10 % is 4 kJ/kg; ΔT = 4/9.7 = {dT_lh2:.2f} K.')],
]

# =========================================================================================== 2 liftoff to max Q
LEARN['maxq'] = [
    [('md', "**T+0:** the solid rocket boosters ignite. Unlike the main engines they cannot be turned off, so this is the "
            "moment of liftoff. **T+0:11:** the roll program turns the Shuttle toward its path to the International Space Station."),
     ('md', "As the Shuttle speeds up, the air pushes harder on it. That push is called **dynamic pressure**, q = ½ρV². "
            "Speed makes it grow, but the air also gets thinner, so q rises, peaks and falls. The peak is **Max Q**: on STS-134 it "
            f"came at **T+1:02**, about 11 km up, at **754 lb/ft² ≈ {q_mq:.1f} kPa**. To protect the vehicle the engines "
            "**throttled down to 72 %** at T+0:34 and back up to 104.5 % at T+0:49."),
     ('md', "**The diffuser connection:** ½ρV² is exactly the quantity a diffuser converts into static pressure. Remember "
            "C_p = ΔP / (½ρV₁²). Air rushing at the nose of a fast vehicle is slowed in the same way, which is why the front "
            "of the Shuttle feels the highest pressure."),
     ('md', "Watch for the **vapor cone** around the stack near T+0:40 to T+0:55, as the Shuttle passes the speed of sound: "
            "the air expands and cools so much that its water vapor briefly condenses into a cloud.")],
    [('md', "Outside air is an **ideal gas**. With the U.S. Standard Atmosphere at the Max Q altitude:"),
     ('tex', rf"\rho=\frac{{P}}{{RT}}=\frac{{{P_mq:.2f}\ \text{{kPa}}}}{{0.287\ \tfrac{{\text{{kJ}}}}{{\text{{kg·K}}}}\times{T_mq:.2f}\ \text{{K}}}}={rho_mq:.3f}\ \tfrac{{\text{{kg}}}}{{\text{{m}}^3}}"),
     ('md', "Knowing q, the speed relative to the air follows:"),
     ('tex', rf"V=\sqrt{{\frac{{2q}}{{\rho}}}}=\sqrt{{\frac{{2\times{q_mq*1000:,.0f}}}{{{rho_mq:.3f}}}}}\approx{V_mq:.0f}\ \tfrac{{\text{{m}}}}{{\text{{s}}}}"),
     ('md', f"The speed of sound there is a = √(kRT) = √(1.4 · 287 · {T_mq:.1f}) ≈ {a_mq:.0f} m/s, so Max Q came at about "
            f"**Mach {V_mq/a_mq:.1f}**. Meanwhile the cabin stays at 101.3 kPa: the hull carries Δp = 101.3 − {P_mq:.1f} = "
            f"**{101.3-P_mq:.1f} kPa**.")],
    [('md', "**Stagnation temperature.** Imagine a perfect diffuser on the nose that brings the outside air to rest relative "
            "to the Shuttle. The adiabatic energy equation with V₂ = 0 gives the **stagnation (total) temperature**:"),
     ('tex', rf"T_0=T+\frac{{V^2}}{{2c_p}}={T_mq:.2f}+\frac{{{V_mq:.0f}^2}}{{2\times1004}}\approx{T0_mq:.0f}\ \text{{K}}"),
     ('md', "That is why fast vehicles heat up even in freezing air: the kinetic energy of the air becomes enthalpy where the "
            "flow is stopped. At Mach 1.5 the air is compressible, so the ideal-gas form of the energy equation (cp ΔT) is the "
            "right one here, not the liquid form ρV²/2 we used for the pump."),
     ('md', "**Why throttle down?** The structural load scales with q and with the angle of attack. Reducing thrust before "
            "Max Q makes the Shuttle accelerate less while q is near its peak, keeping the loads inside the design limits.")],
]
QUIZ['maxq'] = [
    [mc('What is "Max Q"?', ['The highest speed of the flight', 'The moment of greatest aerodynamic (dynamic) pressure', 'The engines\' maximum thrust', 'The coldest outside air'], 1,
        'Max Q is the peak of q = ½ρV²: speed is rising but the air is getting thinner.'),
     mc('Why do the main engines throttle down before Max Q?', ['To save fuel for orbit', 'To limit the aerodynamic loads on the vehicle', 'Because the air has no oxygen', 'To make the boosters separate'], 1,
        'Less thrust means less acceleration while q is near its peak, which keeps the loads safe.'),
     mc('Dynamic pressure ½ρV² is the same quantity that a diffuser…', ['turns into static pressure', 'turns into thrust', 'freezes', 'removes from the fluid as heat'], 0,
        'C_p = ΔP / (½ρV₁²): a diffuser converts dynamic pressure into static pressure.')],
    [mc(f'Air at 11.3 km: P = {P_mq:.2f} kPa, T = {T_mq:.2f} K. Its density is about…', ['1.225 kg/m³', f'{rho_mq:.3f} kg/m³', f'{rho_mq/10:.4f} kg/m³', '3.48 kg/m³'], 1,
        f'Ideal gas: ρ = P/(RT) = {P_mq:.2f}/(0.287 × {T_mq:.2f}) = {rho_mq:.3f} kg/m³.'),
     mc('Which formula gives dynamic pressure?', ['ρgh', '½ρV²', 'P/RT', 'mV'], 1, 'q = ½ρV².'),
     mc(f'At Max Q the cabin is at 101.3 kPa and the outside air at {P_mq:.1f} kPa. The pressure difference across the hull is about…', ['21.7 kPa', f'{101.3-P_mq:.1f} kPa', '101.3 kPa', '123 kPa'], 1,
        f'Δp = 101.3 − {P_mq:.1f} = {101.3-P_mq:.1f} kPa.')],
    [nm(f'At Max Q, q = {q_mq:.1f} kPa and ρ = {rho_mq:.3f} kg/m³. Speed relative to the air, in m/s?', V_mq, 0.02, 'm/s',
        f'V = √(2q/ρ) = √(2 × {q_mq*1000:,.0f} / {rho_mq:.3f}) = {V_mq:.0f} m/s.'),
     nm(f'With T = {T_mq:.2f} K (k = 1.4, R = 287 J/kg·K), what Mach number is that?', V_mq / a_mq, 0.03, '',
        f'a = √(kRT) = {a_mq:.0f} m/s, so M = {V_mq:.0f}/{a_mq:.0f} = {V_mq/a_mq:.2f}.'),
     nm('Stagnation temperature if a perfect diffuser brought that air to rest (cp = 1.004 kJ/kg·K), in K?', T0_mq, 0.015, 'K',
        f'T₀ = T + V²/(2cp) = {T_mq:.2f} + {V_mq:.0f}²/2008 = {T0_mq:.0f} K.')],
]

# =========================================================================================== 3 SRB separation
LEARN['srb'] = [
    [('md', "**T+2:03, about 45 km up (148,000 ft).** The boosters have burned for about two minutes and are empty. Carrying "
            "them further would only waste energy, so they are **dropped**. Eight small **booster separation motors** on each "
            "booster (16 in all) fire for about a second to push them clear."),
     ('md', f"Look at the outside pressure now: only about **{P_srb:.2f} kPa**, roughly 0.15 % of the air pressure at sea "
            "level. The boosters fall back, open parachutes, splash into the Atlantic about 130 nautical miles off Florida, and "
            "ships tow them home to be reused."),
     ('md', "**Two very different exhausts.** The boosters burn a solid mix of ammonium perchlorate, aluminum powder and "
            "rubbery binder: their exhaust carries tiny **solid aluminum-oxide particles**, so it is bright and leaves a thick "
            "**white smoke** trail. The main engines burn hydrogen and oxygen, so their exhaust is **water vapor**: much "
            "clearer. Now that the air is so thin, watch the main-engine plume **balloon outward**."),
     ('md', "**Nozzle or diffuser?** The engine bell is a **nozzle**: it speeds the exhaust up to make thrust. The diffusers "
            "are upstream, inside the pumps, where speed is turned into pressure. Same energy equation, opposite direction.")],
    [('md', "Energy equation, same assumptions, two devices:"),
     ('tex', r"\text{nozzle: } V_2=\sqrt{V_1^2+2(h_1-h_2)}\quad(h\downarrow,\ V\uparrow,\ P\downarrow)\qquad"
             r"\text{diffuser: } h_2=h_1+\frac{V_1^2-V_2^2}{2}\quad(V\downarrow,\ h\uparrow,\ P\uparrow)"),
     ('md', f"Outside the cabin at 45.1 km (U.S. Standard Atmosphere): P = {P_srb:.3f} kPa, T = {T_srb:.0f} K, so "
            f"ρ = P/RT = {rho_srb:.5f} kg/m³, about **{1.225/rho_srb:,.0f} times thinner** than at sea level. The cabin is still "
            f"at 101.3 kPa, so the hull carries **Δp = {101.3-P_srb:.1f} kPa**: almost a full atmosphere."),
     ('md', "**Booster propellant by mass:** ammonium perchlorate 69.8 %, aluminum 16 %, PBAN binder 12.04 %, epoxy curing "
            "agent 1.96 %, iron oxide catalyst 0.2 %. Each booster: about 500 t of propellant, 91 t empty.")],
    [('md', "**Why the plume balloons.** A rocket nozzle is designed for one outside pressure. Near sea level the exhaust leaves "
            "below ambient pressure and the air squeezes it into a narrow plume with shock diamonds. Up here the exhaust leaves "
            "**far above** the tiny outside pressure, so it keeps expanding sideways after the nozzle: the plume widens dramatically."),
     ('md', "**A nozzle estimate with course tools.** Treat the exhaust as water vapor, an ideal gas with constant "
            "c_p = 1.872 kJ/kg·K (Table A.5), cooling from 3,573 K to 1,000 K in an adiabatic nozzle that starts from rest:"),
     ('tex', rf"V_2=\sqrt{{2c_p(T_1-T_2)}}=\sqrt{{2\times1872\times2573}}\approx{V_noz:,.0f}\ \tfrac{{\text{{m}}}}{{\text{{s}}}}"),
     ('md', "The real RS-25 does better: about 4.4 km/s in vacuum (specific impulse 452 s). Our estimate is low because c_p of "
            "steam grows a lot at high temperature (Table A.6 / A.9 would capture that) and because the exhaust also carries "
            "light unburned hydrogen. A good reminder of when the constant-c_p assumption from class stops being accurate.")],
]
QUIZ['srb'] = [
    [mc('Why are the solid rocket boosters dropped?', ['They are empty, so they are just extra weight', 'They are too hot', 'The crew needs to see out', 'They would block the radio'], 0,
        'After 123 s of burning they carry no propellant. Dropping 2 × 91 t of empty casing lets the main engines accelerate a lighter vehicle.'),
     mc('The outside air pressure at booster separation (45 km) is about…', ['101 kPa', '50 kPa', '0.15 kPa', 'exactly 0'], 2,
        f'About {P_srb:.2f} kPa, roughly 0.15 % of sea level.'),
     mc('What makes the booster smoke so white?', ['Water vapor', 'Tiny solid aluminum-oxide particles', 'Ice crystals from the tank', 'Paint'], 1,
        'The aluminum in the booster propellant burns to aluminum oxide, a solid that forms a thick white cloud.')],
    [mc('In a nozzle, the flow…', ['slows down and its pressure rises', 'speeds up and its pressure drops', 'keeps the same speed', 'freezes'], 1,
        'A nozzle is the opposite of a diffuser: enthalpy and pressure fall as velocity rises.'),
     mc('Cabin 101.3 kPa, outside 0.15 kPa: the pressure difference across the hull is about…', ['0.15 kPa', '50 kPa', '101 kPa', '202 kPa'], 2,
        f'Δp = 101.3 − {P_srb:.2f} ≈ {101.3-P_srb:.0f} kPa.'),
     mc('How many booster separation motors fire in total?', ['2', '4', '8', '16'], 3, 'Eight on each booster (four at each end), 16 in all.')],
    [nm('Force on a 0.25 m² window at 45.1 km (cabin 101.3 kPa), in kN?', F_win, 0.02, 'kN',
        f'F = Δp · A = ({101.3:.1f} − {P_srb:.3f}) kPa × 0.25 m² = {F_win:.1f} kN, the weight of about {F_win/9.81:.1f} tonnes.'),
     nm(f'Air density at 45.1 km (P = {P_srb:.4f} kPa, T = {T_srb:.1f} K, R = 0.287), in kg/m³?', rho_srb, 0.03, 'kg/m³',
        f'ρ = P/(RT) = {P_srb:.4f}/(0.287 × {T_srb:.1f}) = {rho_srb:.5f} kg/m³.'),
     nm('Ideal nozzle: steam (cp = 1.872 kJ/kg·K) cools from 3,573 K to 1,000 K starting from rest. Exit speed, in m/s?', V_noz, 0.02, 'm/s',
        f'V = √(2 cp ΔT) = √(2 × 1872 × 2573) = {V_noz:,.0f} m/s.')],
]

# =========================================================================================== 4 superheated exhaust
LEARN['steam'] = [
    [('md', "**T+2:13 to T+5:02.** With the boosters gone, only the three main engines push. Their exhaust is what people "
            "call **superheated steam**: hydrogen burns with oxygen and makes **water**, but at about **3,300 °C**."),
     ('md', "**Remember the three phases from class:**\n"
            "- **Compressed liquid**: colder than the boiling temperature at that pressure (T < T_sat).\n"
            "- **Saturated liquid-vapor mixture**: exactly at the boiling temperature, part liquid and part vapor (quality x).\n"
            "- **Superheated vapor**: hotter than the boiling temperature (T > T_sat)."),
     ('md', "In the combustion chamber the pressure is **20.6 MPa**. Table B.1.2 says water boils at about **368 °C** at that "
            "pressure. The gas is at about 3,300 °C, nearly ten times hotter, so it is **superheated vapor**. Water vapor is "
            "clear, which is why the main-engine plume looks almost invisible next to the boosters. The white cloud on the "
            "pad was different: wet steam, a **saturated mixture** full of tiny droplets you can see."),
     ('md', "**Why is there no diffuser on the exhaust?** The engine needs the exhaust to go **faster** to push the "
            "Shuttle, so it uses a nozzle. A diffuser would slow the exhaust and waste thrust. The diffusers belong "
            "upstream, in the pumps, where pressure is what the engine needs.")],
    [('md', "**Finding the phase, the class way:** look up T_sat at the given P (Table B.1.2) and compare with T. For the "
            "chamber, P = 20.64 MPa falls between the 20 MPa and 21 MPa rows, so we interpolate:"),
     ('tex', rf"T_{{sat}}=365.81+\frac{{20.64-20}}{{21-20}}\,(369.89-365.81)\approx{Ts_ch_lin:.1f}\ ^\circ\text{{C}}"),
     ('md', "3,300 °C ≫ 368 °C, so the exhaust is **superheated vapor**. Table B.1.3 stops at 1,300 °C, so we cannot read its "
            "properties there. Instead we check whether the **ideal gas** model is allowed, using the generalized "
            "compressibility chart, as in the week 8 notes:"),
     ('tex', rf"T_r=\frac{{T}}{{T_c}}=\frac{{3573}}{{647.3}}={Tr_ch:.2f},\qquad P_r=\frac{{P}}{{P_c}}=\frac{{20.64}}{{22.12}}={Pr_ch:.2f}"),
     ('md', f"With T_r ≈ {Tr_ch:.1f} and P_r < 1 the chart gives **Z ≈ 1**, so the ideal gas law works:"),
     ('tex', rf"\rho=\frac{{P}}{{RT}}=\frac{{20{{,}}640}}{{0.4615\times3573}}\approx{rho_ch:.1f}\ \tfrac{{\text{{kg}}}}{{\text{{m}}^3}}")],
    [('md', "**The chemistry behind the exhaust** (a preview beyond AME 310):"),
     ('tex', r"2\,\mathrm{H_2}+\mathrm{O_2}\rightarrow 2\,\mathrm{H_2O}"),
     ('md', f"By mass that is 4.032 kg of hydrogen for 31.999 kg of oxygen, a stoichiometric oxidizer-to-fuel ratio of "
            f"**{OF_st:.2f}**. The RS-25 runs at **O/F = 6.03**, deliberately **fuel-rich**: all the oxygen burns and some "
            f"hydrogen is left over. Per 7.03 kg of propellant, 6.03/{OF_st:.2f} = {6.03/OF_st:.3f} kg of hydrogen burns, so the "
            f"exhaust is **{100*y_h2o:.1f} % water vapor and {100*(1-y_h2o):.1f} % hydrogen by mass**. The light leftover "
            "hydrogen lowers the average molar mass of the exhaust, which raises its exhaust velocity, and it keeps the "
            "turbines cooler."),
     ('md', "**Energy released.** Table A.10 lists the enthalpy of formation of water vapor as −241,826 kJ/kmol, i.e. about "
            f"{241826/18.015:,.0f} kJ for every kilogram of water formed. That is the energy the nozzle turns into speed."),
     ('md', "**Where does it stop being superheated?** As the plume expands and mixes with cold air high up, its temperature "
            "drops below the saturation temperature at its (tiny) partial pressure and the water condenses or freezes into "
            "ice crystals: the thin trail you sometimes see high above the launch site.")],
]
QUIZ['steam'] = [
    [mc('The main-engine exhaust is mostly…', ['black smoke', 'water vapor', 'carbon dioxide', 'liquid water'], 1,
        'Hydrogen + oxygen → water. At 3,300 °C it is a superheated vapor.'),
     mc('Water at 20.6 MPa and 3,300 °C is a…', ['compressed liquid', 'saturated mixture', 'superheated vapor', 'solid'], 2,
        'It is far above the saturation temperature at that pressure (about 368 °C).'),
     mc('The white cloud at the pad (about 100 °C, droplets and vapor together) is a…', ['compressed liquid', 'saturated liquid-vapor mixture', 'superheated vapor', 'ideal gas'], 1,
        'Liquid and vapor together at the boiling temperature: a saturated mixture, quality between 0 and 1.')],
    [mc('From Table B.1.2, the saturation temperature of water at 20 MPa is…', ['100 °C', '212.42 °C', '365.81 °C', '374.14 °C'], 2,
        'Table B.1.2, 20,000 kPa row: 365.81 °C.'),
     mc('Reduced temperature of the chamber gas (T = 3,573 K, T_c = 647.3 K)?', ['0.18', '1.00', '5.52', '55.2'], 2, 'T_r = 3573 / 647.3 = 5.52.'),
     mc('With T_r ≈ 5.5 and P_r ≈ 0.93, can we use the ideal gas law?', ['Yes: Z ≈ 1 on the generalized chart', 'No: it is a liquid', 'No: Z ≈ 0.3', 'Only below 0 °C'], 0,
        'At high reduced temperature and P_r below 1 the compressibility factor is close to 1.')],
    [nm('Interpolate Table B.1.2: saturation temperature of water at 20.64 MPa, in °C?', Ts_ch_lin, 0.005, '°C',
        f'T_sat = 365.81 + 0.64 × (369.89 − 365.81) = {Ts_ch_lin:.2f} °C.'),
     nm('Density of the chamber gas as an ideal gas (P = 20,640 kPa, T = 3,573 K, R = 0.4615 kJ/kg·K), in kg/m³?', rho_ch, 0.03, 'kg/m³',
        f'ρ = P/(RT) = 20,640/(0.4615 × 3573) = {rho_ch:.2f} kg/m³.'),
     nm('The engine runs at O/F = 6.03 (stoichiometric 7.94). Mass fraction of water vapor in the exhaust (decimal)?', y_h2o, 0.015, '',
        f'H₂ burned = 6.03/7.94 = {6.03/OF_st:.3f} kg per 7.03 kg; water = 6.03 + {6.03/OF_st:.3f} = {6.03+6.03/OF_st:.3f} kg → {y_h2o:.3f}.')],
]

# =========================================================================================== 5 MECO and ET separation
LEARN['meco'] = [
    [('md', "**T+8:29: MECO, main engine cut-off.** Endeavour is about 105 km up and moving at about **7.9 km/s "
            "(28,300 km/h)**: fast enough to orbit. In the last minute the engines **throttled back** so the crew never felt "
            "more than **3 g** (three times their weight)."),
     ('md', "Seconds later the empty **external tank is released**. The orbiter fires small thruster jets (the RCS) to back "
            "away. The tank falls back, breaks up high over the ocean, and the pieces land far from shipping lanes. It is the "
            "only major part of the Shuttle that was never reused."),
     ('md', "**What the pumps (and their diffusers) just did:** in 8½ minutes they moved about **735 tonnes** of liquid "
            "hydrogen and oxygen out of this tank and into the engines.")],
    [('md', f"**Mass balance on the whole flight.** The tank held about 106 t of LH₂ and 629 t of LOX, **{m_prop/1000:.0f} t** in "
            f"all, used in about 509 s:"),
     ('tex', rf"\dot m\approx\frac{{{m_prop:,.0f}\ \text{{kg}}}}{{509\ \text{{s}}}}\approx{mdot_tot:,.0f}\ \tfrac{{\text{{kg}}}}{{\text{{s}}}}"
             rf"\quad\Rightarrow\quad\approx{mdot_tot/3:,.0f}\ \tfrac{{\text{{kg}}}}{{\text{{s}}}}\text{{ per engine}}"),
     ('md', f"At O/F = 6.03, the hydrogen part per engine is {mdot_tot/3:,.0f}/7.03 ≈ **{mdot_h2_eng:.1f} kg/s**. The same "
            "SSSF mass balance used for diffusers sizes the feed line:"),
     ('tex', rf"A=\frac{{\dot m}}{{\rho V}}=\frac{{{mdot_h2_eng:.1f}}}{{70.8\times10}}\approx{A_feed:.3f}\ \text{{m}}^2\quad(D\approx{np.sqrt(4*A_feed/np.pi)*100:.0f}\ \text{{cm}})"),
     ('md', "The real tank's feed lines were 17 inches (43 cm) across: the same size range our quick mass balance predicts.")],
    [('md', "**How much energy does orbit take?** Kinetic energy per kilogram at MECO:"),
     ('tex', rf"\frac{{V^2}}{{2}}=\frac{{7870^2}}{{2}}\approx{KE_meco*1000:,.0f}\ \tfrac{{\text{{kJ}}}}{{\text{{kg}}}}"),
     ('md', f"Compare with boiling water: heating liquid water from 25 °C to saturated vapor at 100 kPa takes "
            f"h_g − h_f = 2,675.46 − 104.87 = **{boil:,.1f} kJ/kg** (Tables B.1.2 and B.1.1). Every kilogram of orbiter carries "
            f"about **{KE_meco*1000/boil:.0f} times** that energy, just in its motion. That is the energy the heat shield must "
            "get rid of during re-entry."),
     ('md', "**The 3 g limit:** a = F/m. Thrust stays nearly constant while the mass keeps falling as propellant is used, so "
            "the acceleration would keep climbing. Near the end the engines throttle back to hold a ≤ 3 g = 29.4 m/s².")],
]
QUIZ['meco'] = [
    [mc('MECO stands for…', ['Main engine cut-off', 'Maximum energy climb orbit', 'Mid-course engine check', 'Main external cargo opening'], 0,
        'The moment the three main engines shut down, about T+8:29.'),
     mc('What happens to the external tank?', ['It is parachuted back and reused', 'It breaks up over the ocean and is not reused', 'It stays in orbit', 'It docks to the space station'], 1,
        'The tank re-enters and breaks up; the pieces fall in a remote part of the ocean.'),
     mc('The engines throttle back near MECO so the acceleration stays below…', ['1 g', '3 g', '10 g', '30 g'], 1,
        'About 3 g, to protect the crew and the structure.')],
    [mc('Average total propellant flow from the tank during the climb is about…', ['14 kg/s', '144 kg/s', '1,440 kg/s', '14,400 kg/s'], 2,
        f'{m_prop:,.0f} kg / 509 s ≈ {mdot_tot:,.0f} kg/s.'),
     mc('Which relation sizes a pipe or diffuser inlet for a given mass flow?', ['ṁ = ρAV', 'P = ρRT', 'Q = mcΔT', 'F = ma'], 0,
        'The SSSF mass balance: ṁ = ρAV.'),
     mc('Speed at MECO is closest to…', ['2,800 km/h', '28,000 km/h', '280,000 km/h', 'the speed of sound'], 1, '7.87 km/s ≈ 28,300 km/h.')],
    [nm(f'LH₂ flow of {mdot_h2_eng:.1f} kg/s at 10 m/s (ρ = 70.8 kg/m³). Required feed-line area, in m²?', A_feed, 0.03, 'm²',
        f'A = ṁ/(ρV) = {mdot_h2_eng:.1f}/(70.8 × 10) = {A_feed:.4f} m².'),
     nm('Kinetic energy per kilogram at 7,870 m/s, in MJ/kg?', KE_meco, 0.02, 'MJ/kg', f'V²/2 = 7870²/2 = {KE_meco*1e6:,.0f} J/kg = {KE_meco:.2f} MJ/kg.'),
     nm('How many times larger is that than h_g(100 kPa) − h_f(25 °C) = 2,570.6 kJ/kg?', KE_meco * 1000 / boil, 0.03, '',
        f'{KE_meco*1000:,.0f} / {boil:,.1f} = {KE_meco*1000/boil:.1f}.')],
]

# =========================================================================================== 6 orbit and the cabin diffuser
LEARN['orbit'] = [
    [('md', "**In orbit.** Endeavour climbs to the space station's height (about 350 km). Outside there is almost no air at "
            "all. Inside, the cabin is kept at **101.3 kPa (14.7 psia)**, 21 % oxygen and 79 % nitrogen, just like sea level. "
            "The crew take off the orange launch-and-entry suits (the ACES \"pumpkin suits\") and change into everyday clothes, "
            "like Kaylin's USC sweatshirt."),
     ('md', "**Why fans matter in space.** In class we said free convection needs three things: a temperature difference, a "
            "density difference, and **gravity**. In orbit there is no felt gravity, so warm air does not rise and the breath you "
            "breathe out would just hang around your face. **Fans** must move the air. Each cabin fan pushes about 1,400 lb of air "
            "per hour (0.176 kg/s)."),
     ('md', "**Your job:** design the **vent diffuser** at the end of that duct. Slow the air to **6 m/s or less** so it is quiet "
            "and gentle (no blasting Junie's ears), keep the flow attached and even, and fit it in **0.5 m** of wall space. "
            "Watch Junie in the 3D cabin: her fur flutters more when your outlet air is faster.")],
    [('md', "Air is an **ideal gas**. With the cabin at 101.3 kPa and a comfortable 22 °C (295 K):"),
     ('tex', rf"\rho=\frac{{P}}{{RT}}=\frac{{101.3}}{{0.287\times295}}={rho_cab:.3f}\ \tfrac{{\text{{kg}}}}{{\text{{m}}^3}},\qquad"
             rf"V_1=\frac{{\dot m}}{{\rho A_1}}=\frac{{0.176}}{{{rho_cab:.3f}\times\tfrac{{\pi}}{{4}}(0.10)^2}}={V1_cab:.1f}\ \tfrac{{\text{{m}}}}{{\text{{s}}}}"),
     ('md', "To reach V₂ ≤ 6 m/s you need A₂/A₁ ≥ about 3.1. The length follows from the geometry, and that is the squeeze:"),
     ('tex', r"L=\frac{D_2-D_1}{2\tan\theta}\le0.5\ \text{m}\;\Rightarrow\;\tan\theta\ge\frac{D_2-D_1}{1.0\ \text{m}}"),
     ('md', "A big area ratio in a short length needs a **steeper wall**, but steep walls make the flow **separate** "
            "(conical above 5°, rectangular above 4°, curved above 7° mean). Find the window where both are satisfied. "
            "Hint: one shape has much more room than the others.")],
    [('md', "The solver treats the air as compressible: it finds V₂ by root-finding so that the mass balance and the "
            "energy equation hold at the same time (ρ₂ depends on V₂). The ideal temperature rise is tiny:"),
     ('tex', rf"T_2-T_1=\frac{{V_1^2-V_2^2}}{{2c_p}}=\frac{{18.7^2-5.9^2}}{{2\times1004}}\approx{dT_cab:.3f}\ \text{{K}}"),
     ('md', f"and the pressure rise is only about {dP_cab:.0f} Pa, because air is light: ½ρV₁² ≈ {0.5*rho_cab*18.7**2:.0f} Pa. "
            "Compare with the **hydrogen pump diffuser** of stage 1: same equations, but ρV² there is about 15,000 times larger, "
            "giving megapascals. The physics scales; the design rules (area ratio, angle, separation) stay the same."),
     ('md', "The entropy generated by the losses, s₂ − s₁ = c_p ln(T₂/T₁) − R ln(P₂/P₁), is positive whenever η < 1: the "
            "second-law signature of the kinetic energy that was not recovered as pressure.")],
]
QUIZ['orbit'] = [
    [mc('Why do astronauts need fans to move the cabin air in orbit?', ['The air is too cold', 'Without felt gravity there is no free convection, so warm air does not rise', 'Fans make oxygen', 'To push the Shuttle'], 1,
        'Free convection needs gravity. In orbit, air only moves if fans move it.'),
     mc('The cabin pressure in orbit is…', ['0 kPa', '10 kPa', '101.3 kPa (14.7 psia), like sea level', '1,000 kPa'], 2, 'The Shuttle kept a sea-level atmosphere: 14.7 psia.'),
     mc('What does the vent diffuser do for Kaylin and Junie?', ['Heats the air', 'Slows the air into a quiet, gentle breeze', 'Removes the oxygen', 'Makes the air faster'], 1,
        'It widens, so the air slows down before it enters the cabin.')],
    [mc('Density of cabin air at 101.3 kPa and 295 K (R = 0.287 kJ/kg·K)?', ['0.348 kg/m³', f'{rho_cab:.3f} kg/m³', '1.225 kg/m³', '11.96 kg/m³'], 1,
        f'ρ = P/(RT) = 101.3/(0.287 × 295) = {rho_cab:.3f} kg/m³.'),
     mc('Air enters at 18.7 m/s and AR = 3.2. About how fast does it leave?', ['3.2 m/s', '5.8 m/s', '18.7 m/s', '59.8 m/s'], 1,
        'Air barely changes density here, so V₂ ≈ V₁/AR = 18.7/3.2 ≈ 5.8 m/s.'),
     mc('Which diffuser shape tolerates the steepest (mean) wall angle before separating?', ['Rectangular (4°)', 'Conical (5°)', 'Curved trumpet (7° mean)', 'They are all the same'], 2,
        'The curved wall spreads the pressure rise evenly, so the boundary layer survives a larger mean angle.')],
    [nm(f'ṁ = 0.176 kg/s of air (ρ = {rho_cab:.3f} kg/m³) in a 10 cm duct. Inlet speed, in m/s?', V1_cab, 0.02, 'm/s',
        f'V₁ = ṁ/(ρA) = 0.176/({rho_cab:.3f} × 0.007854) = {V1_cab:.2f} m/s.'),
     nm('Ideal temperature rise when the air slows from 18.7 to 5.9 m/s (cp = 1.004 kJ/kg·K), in K?', dT_cab, 0.05, 'K',
        f'ΔT = (18.7² − 5.9²)/(2 × 1004) = {dT_cab:.3f} K.'),
     nm(f'Ideal pressure rise for that slow-down, treating the air as incompressible (ρ = {rho_cab:.3f}), in Pa?', dP_cab, 0.04, 'Pa',
        f'ΔP = ½ρ(V₁² − V₂²) = 0.5 × {rho_cab:.3f} × (349.7 − 34.8) = {dP_cab:.0f} Pa.')],
]

SOURCES = [
    ('STS-134 flight data and ascent timeline (CBS News / NASA flight plan)', 'https://www.cbsnews.com/network/news/space/home/flightdata/sts134.html'),
    ('RS-25 main engine: chamber pressure, temperature, mixture ratio, turbopumps', 'https://en.wikipedia.org/wiki/RS-25'),
    ('Space Shuttle Solid Rocket Booster: propellant, burn time, separation, recovery', 'https://en.wikipedia.org/wiki/Space_Shuttle_Solid_Rocket_Booster'),
    ('Space Shuttle external tank: size, propellants, separation', 'https://en.wikipedia.org/wiki/Space_Shuttle_external_tank'),
    ('Sound suppression system: water volume, steam clouds', 'https://en.wikipedia.org/wiki/Sound_suppression_system'),
    ('Orbiter ECLSS crew training manual: 14.7 psia cabin, 1,400 lb/h cabin fans', 'https://ibiblio.org/apollo/Shuttle/Crew%20Training/Environmental%20Control%20and%20Life%20Support%20System.pdf'),
    ('MIT 16.885 ECLSS lecture: cabin pressure and oxygen partial pressure', 'https://ocw.mit.edu/courses/16-885j-aircraft-systems-engineering-fall-2005/919a708a2e195e992156f22030621285_guy_eclss.pdf'),
    ('May 2011 sky: planet grouping and Moon phases', 'https://obliquity.com/skyeye/archive/2011/may2011.html'),
    ('Four planets before dawn, May 2011 (Space.com)', 'https://www.space.com/11581-4-planets-visible-mercury-venus-mars-jupiter.html'),
    ('Earth imagery: NASA Blue Marble / Black Marble (loaded from the three-globe package)', 'https://www.jsdelivr.com/package/npm/three-globe'),
]
