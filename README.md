# Mission Endeavour + Diffuser Virtual Lab (AME 310), Python version

**Individual project: Kaylin Patatanian** · AME 310 Engineering Thermodynamics I · built on the group Diffuser Lab.

## Mission Endeavour (opening page)
A game that follows Space Shuttle Endeavour's last launch, **STS-134 (16 May 2011)**, from Launch Complex 39A to orbit,
with Kaylin and her dog Junie aboard. Seven stages, each a real moment of the flight shown in 3D:

| # | Stage | Real event | Diffuser connection |
|---|---|---|---|
| 0 | Crew briefing | T−9:00 hold on Pad 39A | What a diffuser is; nozzle vs diffuser |
| 1 | Main engine start | T−6.6 s, sound-suppression steam | **Design task:** a diffuser channel of the hydrogen turbopump |
| 2 | Liftoff to Max Q | T+1:02, 754 psf | Dynamic pressure ½ρV², stagnation temperature |
| 3 | SRB separation | T+2:03, ~45 km | Boosters dropped; nozzle vs diffuser; hull pressure load |
| 4 | Superheated exhaust | T+2:13 to T+5:02 | Phase of water from Table B.1.2, ideal-gas check (Tr, Pr) |
| 5 | MECO and tank separation | T+8:29 | Mass balance ṁ = ρAV for the feed lines; kinetic energy |
| 6 | Orbit: Junie's air vent | OMS-2, T+36:56 | **Design task:** the cabin-air vent diffuser (1,400 lb/h fan) |

**How it plays:** everything happens inside one 3D window. Pick a level (Beginner, Intermediate, Advanced) and press
Start. The real flight plays and slows into a hold; a briefing card with an animated picture (it moves with the flight)
appears on the left, and Mission Control's Go / No-Go questions appear on the right, while the Shuttle keeps moving
behind them. Answer them (63 questions in all, answers computed from the course tables), press GO and watch the event
happen: engine start, liftoff, booster separation, tank separation. In stages 1 and 6 you also design a diffuser with
sliders until all 8 lights are green; the in-game diffuser model uses the same equations as `diffuser_model.py`.
The 3D views (WebGL, written for this project) show Kennedy Space Center, the exhaust plumes and smoke, staging, the
Earth (NASA Blue Marble when it can load), the atmosphere, stars, and the Sun, Moon and planets where they really were
at launch; the crew cabin with Kaylin and Junie; and a turbopump cut-away whose diffuser follows the player's design.

New files: `endeavour_page.py`, `mission_content.py`, `ascent.py`, `sky.py`, `shuttle3d.py`, `eng_core.js`,
`eng_models.js`, `eng_main.js`, `eng_game.js`. `fluid_props.py` gained liquid hydrogen and liquid oxygen (incompressible).

An interactive SSSF lab for a subsonic **diffuser** (a divergent duct that slows a flow and raises its pressure).
Built with Streamlit (interface), Plotly (interactive graphs and animation), NumPy and SciPy (model and solver).

## How to run
1. Install Python 3.10 or newer (python.org). On Windows, tick "Add Python to PATH" during install.
2. **Windows:** double-click `run_lab.bat`. **Mac:** double-click `Launch_Lab.command`
   (first time: right-click → Open). Or, in a terminal inside this folder:
   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. The lab opens in your web browser (http://localhost:8501).

Validation and investigations also run without the interface:
```
python run_validation.py       # 8 PASS/FAIL checks -> validation_results.txt
python run_investigations.py   # inv1.png ... inv6.png for the report
```

## Interface
- **Top bar** = where you are: Home, Guided tour, Sandbox, Applications, Missions, Compare, and a Reference menu
  (Investigations, Model & equations, Validation). Each page has its own address, e.g. `localhost:8501/missions`.
- **Sidebar** = the instrument panel, shown on the lab pages only. Inputs fixed by an application or mission are listed
  read-only; only the inputs you may change appear as controls.
- **Lab view**: instrument strip (Cp first, then ΔP, velocities, area ratio, length, score, standards met),
  separation-risk gauge, the live flow picture, then tabs for standards, graphs, results and export.
- Visual system: teal = flow/velocity, amber = pressure; Archivo typeface; logo in `assets/`.

## What is in the app
| Page | What it does |
|---|---|
| 🏠 Main Menu | What a diffuser is (for everyone) and the game modes |
| 🧭 Guided Tour | 7 steps: nozzle vs diffuser, applications, physics, controls, the 8 lights, graphs, how to play |
| 🚀 Design for an Application | Rocket-engine propellant feed or air-conditioning duct, with fixed inputs and performance standards |
| 🛠️ Engineer Sandbox | Free play: water or air, conical / rectangular / curved, area ratio and angle (default air 20 m/s, 2 : 1) |
| 🏆 Engineering Challenges | Mission board with 10 scored missions: Cp ≥ 0.60, Bernoulli prediction, ΔP > 150 Pa, 3 : 1 without separation, 28 m/s Cp > 0.50 and > 0.55, air vs water, best area ratio + angle (design map), shape shoot-out, final mission "Under the Building" (overall Diffuser Score) |
| ⚖️ Compare Designs | Store designs A and B and compare them (table, radar chart, pressure along the duct) |
| 🔬 Investigations | 6 parameter studies with the physical meaning of each |
| 📘 Model & Assumptions | Every equation used |
| ✅ Validation | 8 quantitative checks, plus a live conservation check of the current design |

Lab view: live readout (Cp, ΔP, V₁ → V₂, expansion ratio, length, Diffuser Score), separation-risk meter and warnings, 8 dashboard lights, DESIGN APPROVED banner, "you changed → result" line, animated flow picture
(START / PAUSE / STOP, moving black arrows whose length and speed follow the local velocity, velocity or pressure colors with 4 palettes, separation marker, inlet/exit velocity profiles), pressure–velocity
distribution along the duct, exit velocity profile, performance vs angle, energy budget, results table, CSV/HTML export.
The inlet-state box under the sliders explains live how temperature and pressure change air density and mass flow.

## Program structure (model separate from the interface)
| File | Role |
|---|---|
| `fluid_props.py` | Fluid properties (Tables A.2, A.4, A.5, B.1.1) |
| `shapes.py` | Conical, rectangular and curved geometry, wall contour, separation limits and risk |
| `diffuser_model.py` | Mass and energy balances, efficiency, exit state, indicators, overall Diffuser Score; root finding (Brent) for air |
| `flow_field.py` | Qualitative velocity field for the picture (carries the same mass flow) |
| `check_limits.py` | Operating-limit warnings |
| `rate_design.py` | Dashboard lights (performance standards) |
| `applications.py`, `challenges.py` | Missions and scored levels |
| `visuals.py` | Plotly figures and the animation |
| `app.py` | Streamlit interface only |
| `run_validation.py`, `run_investigations.py` | Validation checks and parameter studies |
