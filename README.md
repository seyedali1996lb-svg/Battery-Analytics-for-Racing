# F1 2026 Battery & Energy Dynamics Simulation Platform

An independent motorsport engineering analytics, optimal control, and telemetry motion platform modeling the **Formula 1 2026 Technical Regulations** and the unsolved electrical energy deficit.

---

## 🏎️ Key Features

1. **Forward Longitudinal Lap & Energy Simulator (`/physics`, `/simulation`)**
   - **400 kW ICE + 350 kW MGU-K** (up from 120 kW in 2022–2025).
   - **FIA Article 5.4.8 Speed Taper Curve**: Linear derate from 350 kW at 290 km/h to 0 kW at 355 km/h.
   - **FIA Article 5.4.9 Manual Override Mode (MOM)**: Extended push-to-pass override holding 350 kW up to 337 km/h before tapering to 0 kW at 355 km/h.
   - **Active Aerodynamics**: Z-Mode (cornering downforce) vs. X-Mode (~18.3% drag reduction on straights, `CdA` `1.15 -> 0.94 m²`).
   - **Dual-Node Electro-Thermal Battery Dynamics**: 4.0 MJ usable window, C-rate tracking (**184C–210C peak**), calibrated $3.5\text{ m}\Omega$ internal resistance Joule heating ($I^2 R \approx 1.5 - 3.5\text{ kW}$) + 98% SiC inverter loss dissipation, and core-to-surface thermal gradients.
   - **Braking Kinetic Recovery & Plating Risk Proxy**: 350 kW brake-by-wire regeneration monitored against an empirical linear anode plating risk proxy ($\eta_{\text{plating}} < 0\text{ mV}$).
   - **Optimal Control Allocation**: Spatial Pontryagin's Minimum Principle (PMP) numerical optimizer solving for energy-optimal deployment profiles $P^*(s)$ over $1/v^3$ sensitivity.
   - **Empirical Tire Wear & Stints**: Multi-lap stint stepping with quadratic thermal wear across Soft, Medium, and Hard compounds, AR(1) pace noise, cliff detection, and circuit-level wear priors.
   - **CRN Probabilistic Pit-Strategy & OpenF1 Auditing (`simulation/lap_audit.py`, `simulation/race_priors.py`, `simulation/race_strategy.py`)**: Auditable OpenF1 lap-quality flagging (`flag_laps`), measured circuit pit-loss and Poisson-gamma shrunk SC/VSC priors, and Common-Random-Numbers (CRN) expected-regret strategy ranking with 1D/2D sensitivity sweeps over unidentifiable compound pace offsets.

2. **Complete 24-Circuit 2026 Championship Registry (`/tracks`)**
   - Full 2026 calendar (Monza, Spa, Monaco, Silverstone, Suzuka, Interlagos, COTA, etc.) calibrated to exact FIA circuit lengths.
   - Closed-loop geometric polylines integrating $(x, y, z \to 0, 0, 0)$ with 3D elevation and altitude-dependent atmospheric air density ($\rho$).

3. **High-Performance Unified Web Hub & Battle Studio (`/render`)**
   - **Unified 24-Circuit Web Hub (`output/index.html`)**: Complete interactive simulation dashboard with dark/light mode, 60–144 FPS offscreen-cached rendering, 3D elevation ribbon visualization, and live ECU tuning.
   - **Driver Battle Studio**: Head-to-head tactical comparison between all 22 drivers and 11 constructors on the 2026 grid (including Cadillac), with 12-mini-sector dominance fingerprints.
   - **Publication & Content Engine**: 6-slide $1080 \times 1080$ carousel generation and automated technical storytelling briefs.
   - **Synthetic Telemetry Exporter**: Synchronized 17-channel CSV telemetry export (`EXPORT SYNTHETIC TELEMETRY CSV`).
   - **Multi-Provider Weekend Session Ingestion (`simulation/session_data.py`)**: Pulls live weather, lap times, speed traps, and tire compounds from **OpenF1**, **Jolpica-Ergast**, and **Open-Meteo** across all 7 weekend sessions (`fp1`, `fp2`, `fp3`, `sprint_quali`, `sprint`, `quali`, `race`), with calibrated offline fallbacks.

4. **Incident Reconstruction & Control Failure Modeling (`render/incident_plot.py`)**
   - **Las Vegas Turn 14 Case Study**: First-principles forward dynamics reconstruction of Antonelli's Lap 49/50 energy recovery failure.
   - **ECU Control Strategy Modeling**: Models pedal-blending hysteresis, premature throttle blip inadvertent deployment (+160 kW blip draining buffer), MGU-K regen suppression (0 kW throughout braking), and tactical 0.3 MJ floor reserves.
   - **High-Fidelity Executive 3-Panel Visuals**: Generates publication-grade, mathematically verified comparative charts (`output/antonelli_turn14_incident_reconstruction.png`).

---

## 🚀 Quickstart

### 1. Activate Environment
```bash
.\.venv\Scripts\Activate.ps1
```

### 2. Run Lap Simulation & Generate Visualizations
```bash
# Run simulation on Monza with full telemetry
python run_engine.py --track monza

# Run with Pontryagin Optimal Control Solver
python run_engine.py --track monza --optimize

# Run full multi-stint tire degradation analysis
python run_engine.py --track spa --stint 20

# Run Common-Random-Numbers (CRN) probabilistic pit-strategy & sensitivity grid
python run_engine.py --track monza --strategy

# Run all 24 championship rounds
python run_engine.py --track all

# Run under FIA 2027 Power Unit regulations (420 kW ICE / 300 kW std / 375 kW regen / 4.5 MJ)
python run_engine.py --track yasmarina --reg-year 2027

# Run the dedicated 2026 Las Vegas Turn 14 Incident Reconstruction
python render/incident_plot.py

# Run the 2026 24-Circuit Energy Trap Index audit & editorial chart
python render/season_2026_energy_index.py
```

### 3. Build Web Hub Dataset & Compile Interactive Hub
```bash
# Precompute 24-circuit dataset and compile unified HTML Web Hub
python run_engine.py --build-hub
```

### 4. Open Interactive Telemetry Cockpit
```bash
python run_engine.py --web
```

---

## 📁 Repository Architecture

```
Battery Racing/
├── docs/                         # Formal engineering specifications & operator manuals
│   ├── README.md                 # Complete documentation suite index
│   ├── REGULATION_SPECIFICATION.md# FIA 2026 Power Unit & Aero regulation spec
│   ├── PHYSICS_ENGINE.md         # Equations of motion, dual-node battery, PMP solver
│   ├── CIRCUIT_REGISTRY.md       # Master 24-circuit calendar, elevation, air density
│   └── WEB_HUB_USER_GUIDE.md     # Interactive Web Hub & Battle Studio manual
├── physics/                      # Core vehicle dynamics & physical models
│   ├── aero.py                   # Z-Mode / X-Mode aero maps, altitude air density ρ(h)
│   ├── battery.py                # Dual-node electro-thermal, voltage sag, Li plating
│   ├── constants.py              # FIA 2026 & 2027 regulation constants and presets
│   ├── powertrain.py             # SiC inverter efficiency, torque blending, BBW regen
│   ├── teams.py                  # 2026 constructors (11) & drivers (22) database
│   └── vehicle.py                # Vehicle mass, weight transfer, and geometry
├── simulation/                   # Numerical simulation & optimal control engines
│   ├── driver_battle.py          # Sector/mini-sector head-to-head tactical evaluator
│   ├── energy_strategy.py        # Tactical styles (smart clipping, downcharging, MOM)
│   ├── events.py                 # Telemetry event detector (cliffs, plating, tapers)
│   ├── lap_audit.py              # Auditable OpenF1 lap-quality flagging (exclude_reason)
│   ├── lap_sim.py                # Forward Euler numerical lap time & energy integrator
│   ├── optimizer.py              # Pontryagin's Minimum Principle (PMP) optimal solver
│   ├── race_priors.py            # Measured pit-loss, stint audit & Poisson-gamma SC/VSC priors
│   ├── race_strategy.py          # CRN Monte Carlo multi-stint strategy & sensitivity sweeps
│   ├── stint_sim.py              # Empirical quadratic tire wear & multi-lap stint engine
│   └── telemetry_validator.py    # FastF1 spatial kinematic trace validator (v(s), Vmin, braking)
├── tracks/                       # 24 Grand Prix Circuit Registry
│   ├── calendar.py               # Complete 24-round 2026 calendar, geometries & registry validator
│   ├── monza.py                  # Autodromo Nazionale Monza template
│   ├── spa.py                    # Circuit de Spa-Francorchamps template
│   └── track.py                  # Geometric path interpolation & elevation curves
├── render/                       # Visualization & publication engines
│   ├── abudhabi_2026_plot.py     # Yas Marina Lap 57 Overtake Mode energy cost figure
│   ├── animator.py               # 2D motion trail GIF/video renderer
│   ├── build_hub_data.py         # Multi-core parallel precomputation of all 24 GPs
│   ├── editorial_style.py        # Shared light-mode editorial plotting & waterfall module
│   ├── generate_web_hub.py       # Production compiler for Unified Web Hub
│   ├── incident_plot.py          # Dedicated 3-panel Turn 14 incident reconstruction engine
│   ├── interactive_html.py       # Standalone 60 FPS single-race telemetry cockpit
│   ├── season_2026_energy_index.py # 24-circuit Energy Trap Index & break-even sweep
│   ├── telemetry_plot.py         # 5-panel publication-grade dark-mode telemetry charts
│   └── web_hub_template.html     # Responsive 60-144 FPS Web Hub & Battle Studio template
├── briefings/                    # Technical whitepapers & LinkedIn engineering posts
│   ├── linkedin_abudhabi_2026.md # 2026 Abu Dhabi GP Overtake Mode energy cost brief
│   ├── linkedin_final_post.md    # Production copy-paste LinkedIn engineering post
│   ├── technical_analysis.md     # In-depth engineering whitepaper & mathematical proofs
│   ├── linkedin_posts.md         # Technical executive briefings & post templates
│   ├── linkedin_generator.py     # Programmatic post generator from simulation runs
│   ├── lint_briefing.py          # Automated pre-flight linter & scorer (AGENTS.md)
│   ├── briefings_db.py           # SQLite tracker for briefings & simulation runs
│   └── test_briefings_tools.py   # Unit tests for briefing linter & SQLite tracker
├── AGENTS.md                     # Formal engineering, modeling & publication standards
├── output/                       # Compiled assets & precomputed championship datasets
│   ├── abudhabi_2026_lap57_overtake.png # 2-panel light-mode Overtake Mode energy figure
│   ├── antonelli_turn14_incident_reconstruction.png # Executive 3-panel incident figure
│   ├── championship_data.json    # Precomputed master 24-race telemetry dataset
│   ├── championship_data.js      # Full dataset bundle
│   ├── tracks/                   # Per-circuit on-demand JSON/JS chunks + manifest
│   ├── static/                   # Modular Web Hub CSS (hub.css) & JS (hub.js)
│   └── index.html                # Unified Interactive 24-Circuit Web Hub
├── calibrate_benchmark.py        # Multi-provider residual calibration & audit benchmark
├── run_engine.py                 # Unified CLI entrypoint
├── test_sim.py                   # Automated physics-invariant verification suite
├── test_strategy_suite.py        # Unit tests for lap audit, priors & CRN strategy sim
├── test_tier1_upgrades.py        # Unit tests for 22-driver 2026 grid & spatial validator
└── test_tier2_upgrades.py        # Unit tests for mini-sectors, stint audit & calendar check
```

---

## 📚 Dedicated Technical Documentation

For in-depth mathematical formulations, regulatory analyses, and operator guides:

- 📋 **[FIA 2026 Regulation Specification](docs/REGULATION_SPECIFICATION.md):** Complete breakdown of Articles 5.4.1 (4.0 MJ buffer), 5.4.8 (Speed Taper curve), 5.4.9 (Manual Override Mode), Active Aerodynamics (Z/X Modes), and 2024 vs. 2026 comparison tables.
- ⚡ **[Physics & Optimal Control Engine](docs/PHYSICS_ENGINE.md):** Formal derivations of 3D longitudinal dynamics, Molicel INR-21700-P45B electro-thermals, Butler-Volmer lithium plating kinetics ($\eta_{\text{plating}} < 0\text{ mV}$), SiC inverter maps, and Pontryagin Hamiltonian allocation.
- 🏁 **[24-Circuit Championship Calendar Guide](docs/CIRCUIT_REGISTRY.md):** Full technical table of all 24 rounds with calibrated FIA lengths, full throttle %, barometric air density ($\rho$), and archetypal case studies (Monza, Spa, Mexico City, Zandvoort).
- 🖥️ **[Unified Web Hub & Operator Manual](docs/WEB_HUB_USER_GUIDE.md):** Complete guide to the 60–144 FPS offline dashboard, offscreen canvas caching, Driver Battle Studio, live ECU tuning sandbox, 6-slide HD carousel generator, and 17-channel HIL dyno exporter.
- 📑 **[Engineering Whitepaper: The 11.4s Paradox](briefings/technical_analysis.md):** Deep technical paper detailing the 2026 energy deficit, gear-downcharging thermodynamics, and the low-speed kinetic sensitivity law ($\frac{\partial T}{\partial E} \propto \frac{1}{v^3}$).
- 🏁 **[Turn 14 Incident Case Study & Post](briefings/linkedin_final_post.md):** Mathematical reconstruction and LinkedIn publication analyzing Antonelli's 2026 Las Vegas GP harvesting disruption and tactical floor reserve solutions.
- 🔋 **[Abu Dhabi GP Overtake Mode Case Study & Post](briefings/linkedin_abudhabi_2026.md):** Single-straight energy cost analysis (`+0.253 s` vs. `-0.39 MJ` pack deficit, hitting `0.00 MJ` before Turn 9 braking) anchored to OpenF1 Session `#11436` and [abudhabi_2026_lap57_overtake.png](output/abudhabi_2026_lap57_overtake.png).
- 📐 **[Engineering & Modeling Standards](AGENTS.md):** Repository rules governing first-principles modeling, telemetry attribution, physical conservation limits, and visual clarity.
- ✍️ **[Human-Authentic Publication Standard](docs/HUMAN_AUTHENTIC_PUBLICATION_STANDARD.md):** Anti-AI-detector standard detailing surface and deep structural blacklists, MoE classifier mechanics, and human engineering cadence.

---

## 💻 CLI Flags & Execution Guide

The unified CLI entrypoint `run_engine.py` supports comprehensive configuration:

| Flag | Argument | Description | Example |
| :--- | :--- | :--- | :--- |
| `--track` | `<key>` | Select circuit by key (or `all` for all 24 tracks) | `--track monza` / `--track all` |
| `--round` | `<int>` | Select circuit by championship round number (1 to 24) | `--round 16` |
| `--reg-year` | `2026\|2027` | Select FIA Power Unit regulation spec year | `--reg-year 2027` |
| `--session` | `<session>` | Select weekend session (`fp1`..`quali`, `race`) | `--session quali` |
| `--fetch-live` | *(toggle)* | Fetch live weather & benchmarks (`--no-fetch-live` for offline) | `--no-fetch-live` |
| `--downcharge` | *(flag)* | Enable straightaway ICE downcharging (super-clipping) | `--track monza --downcharge` |
| `--optimize` | *(flag)* | Solve energy allocation using Pontryagin's Minimum Principle | `--track monza --optimize` |
| `--stint` | `<laps>` | Run multi-lap stint with empirical quadratic tire wear | `--track spa --stint 20` |
| `--strategy` | *(flag)* | Run CRN Monte Carlo multi-stint pit strategy ranking & 2D sensitivity grid | `--track monza --strategy` |
| `--battle` | `<A> <B>` | Simulate head-to-head driver battle | `--battle verstappen hamilton` |
| `--grid` | *(flag)* | Simulate full 22-car grid qualifying shootout | `--track monza --grid` |
| `--build-hub` | *(flag)* | Precompute 24-race dataset and compile `output/index.html` | `--build-hub` |
| `--web` | *(flag)* | Open the Unified 24-Track Web Hub in browser | `--web` |
| `--linkedin-post` | *(flag)* | Generate a LinkedIn engineering post for the selected circuit | `--track monza --linkedin-post` |
| `--list-tracks` | *(flag)* | List all 24 registered championship circuits and exit | `--list-tracks` |
| `--render-anim` | *(flag)* | Generate 2D animated motion trail GIF/MP4 clip | `--track monza --render-anim` |
| `--no-render-plot` | *(flag)* | Skip generating static matplotlib 5-panel telemetry PNG charts | `--track all --no-render-plot` |
| `--no-render-html` | *(flag)* | Skip generating standalone single-circuit HTML5 HUD | `--track monza --no-render-html` |

---

## 🔬 Mathematical Formulations

### 1. Longitudinal Propulsive Acceleration
$$m \frac{dv}{dt} = \frac{P_{\text{ICE}} + P_{\text{MGU-K}}}{v} - \frac{1}{2} \rho(h) C_d A v^2 - C_{rr} m g - m g \sin(\theta)$$

### 2. Dual-Node Battery Electro-Thermal Balance
$$\begin{aligned}
m_{\text{core}} C_{p} \frac{dT_{\text{core}}}{dt} &= I^2 R_{\text{int}}(T, \text{SoC}) - \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th}}} \\
m_{\text{surf}} C_{p} \frac{dT_{\text{surface}}}{dt} &= \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th}}} - \dot{Q}_{\text{coolant}}
\end{aligned}$$

### 3. Empirical Lithium Plating Risk Proxy
$$\eta_{\text{plating}} \approx 140 - 0.65\,I_{\text{cell}} + 0.8\,(T_{\text{core}} - 25) < 0\text{ mV} \implies \text{Plating Risk Flag}$$

### 4. FIA Article 5.4.8 Speed Tapering Envelope
Under the FIA 2026 Power Unit regulations, electric boost is speed-derated on straights:
$$P_{\text{max}}(v) = \begin{cases} 
350\text{ kW} & v \le 290\text{ km/h} \\
350 \times \frac{355 - v}{355 - 290}\text{ kW} & 290 < v < 355\text{ km/h} \\
0\text{ kW} & v \ge 355\text{ km/h}
\end{cases}$$

Under Article 5.4.9 (Manual Override Mode / Overtake), the trailing car retains 350 kW up to 337 km/h before tapering linearly to 0 kW at 355 km/h.

---

## 📌 Model Assumptions & Regulatory Baseline
- **Simulation Type:** Forward numerical longitudinal lap simulator (Forward-Euler integrator with 2.0m spatial resolution).
- **Public vs. Proprietary Data:** F1 teams do not publish live battery SoC, ERS energy flows, or cell thermal telemetry. All energy traces, SoC percentages, cell C-rates, and internal Joule heating losses ($I^2R$) in this repository are **synthetic first-principles model outputs**, not ingested telemetry from private constructor ECUs.
- **Regulatory Baseline:** Calibrated against the published FIA 2026 Technical Regulations (Power Unit Art 5.4, Active Aero Art 3, minimum car mass 768 kg, minimum Energy Store mass 35 kg), with `--reg-year 2027` support for the agreed 2027 Power Unit package (420 kW ICE, 300 kW standard / 350 kW overtake MGU-K, 375 kW regen, 4.5 MJ usable buffer), configurable high-speed taper (`enable_speed_taper`) and aero package scaling (`aero_drag_scale`, `aero_downforce_scale`), and `+2027 PU` / `+2027 AERO` comparison modes in the Web Hub.

---

## 🧪 Verification & Benchmarking

To run the verification test suites:
```bash
python test_sim.py
python test_reg_2027.py
python test_audit_fixes.py
python test_strategy_suite.py
python test_tier1_upgrades.py
python test_tier2_upgrades.py
python render/test_editorial_style.py
python briefings/test_briefings_tools.py
```
To run scalar and spatial calibration benchmarks:
```bash
python calibrate_benchmark.py --session quali
python calibrate_benchmark.py --session quali --spatial --driver VER
```
To lint briefings against `AGENTS.md` and update the local SQLite tracker:
```bash
python briefings/lint_briefing.py --all
python briefings/briefings_db.py scan
python briefings/briefings_db.py list
```
To run benchmarks on any Grand Prix:
```bash
python run_engine.py --track spa --optimize
```
