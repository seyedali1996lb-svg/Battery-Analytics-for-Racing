# F1 2026 Battery & Energy Dynamics Simulation Platform

An independent motorsport engineering analytics, optimal control, and telemetry motion platform modeling the **Formula 1 2026 Technical Regulations** and the unsolved electrical energy deficit.

---

## 🏎️ Key Features

1. **Forward Longitudinal Lap & Energy Simulator (`/physics`, `/simulation`)**
   - **400 kW ICE + 350 kW MGU-K** (up from 120 kW in 2022–2025).
   - **FIA Article 5.4.8 Speed Taper Curve**: Derates boost from 350 kW to 100 kW between 290–340 km/h, cutting off completely at 345 km/h.
   - **FIA Article 5.4.9 Manual Override Mode (MOM)**: Overtake push-to-pass boost up to 355 km/h.
   - **Active Aerodynamics**: Z-Mode (cornering downforce) vs. X-Mode (55% drag reduction on straights).
   - **Dual-Node Electro-Thermal Battery Dynamics**: 4.0 MJ usable window, C-rate tracking (**184C–210C peak**), calibrated $3.5\text{ m}\Omega$ internal resistance Joule heating ($I^2 R \approx 1.5 - 3.5\text{ kW}$) + 98% SiC inverter loss dissipation, and core-to-surface thermal gradients.
   - **Braking Kinetic Recovery & Anode Overpotential**: 350 kW brake-by-wire regeneration monitored against graphite anode lithium plating boundaries ($\eta_{\text{plating}} < 0\text{ mV}$).
   - **Optimal Control Allocation**: Pontryagin's Minimum Principle (PMP) numerical optimizer solving for energy-optimal deployment profiles $P^*(s)$.
   - **Bayesian Tire Degradation & Stints**: Quadratic thermal wear across Soft, Medium, and Hard compounds with cliff detection.

2. **Complete 24-Circuit 2026 Championship Registry (`/tracks`)**
   - Full 2026 calendar (Monza, Spa, Monaco, Silverstone, Suzuka, Interlagos, COTA, etc.) calibrated to exact FIA circuit lengths.
   - Closed-loop geometric polylines integrating $(x, y, z \to 0, 0, 0)$ with 3D elevation and altitude-dependent atmospheric air density ($\rho$).

3. **High-Performance Unified Web Hub & Battle Studio (`/render`)**
   - **Unified 24-Circuit Web Hub (`output/index.html`)**: Complete interactive simulation dashboard with dark/light mode, 60–144 FPS offscreen-cached rendering, 3D elevation ribbon visualization, and live ECU tuning.
   - **Driver Battle Studio**: Head-to-head tactical comparison between all 20 drivers and 10 constructors on the 2026 grid.
   - **Publication & Content Engine**: 6-slide $1080 \times 1080$ carousel generation and automated technical storytelling briefs.
   - **Hardware-in-the-Loop (HIL) Dyno Exporter**: Synchronized 17-channel CSV telemetry export.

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

# Run all 24 championship rounds
python run_engine.py --all-tracks
```

### 3. Build Web Hub Dataset & Compile Interactive Hub
```bash
# Precompute 24-circuit dataset across CPU cores (parallelized)
python render/build_hub_data.py

# Compile unified HTML Web Hub
python render/generate_web_hub.py
```

### 4. Open Interactive Telemetry Cockpit
Simply open `output/index.html` in any web browser!
```bash
Start-Process output/index.html
```

---

## 📁 Repository Architecture

```
Battery Racing/
├── physics/                      # Core vehicle dynamics & physical models
│   ├── aerodynamics.py           # Z-Mode / X-Mode aero maps, altitude air density ρ(h)
│   ├── battery.py                # Dual-node electro-thermal, voltage sag, Li plating
│   ├── constants.py              # FIA 2026 technical constants (400kW ICE, 350kW MGU-K)
│   ├── engine.py                 # Combustion thermal efficiency & BSFC fuel flow
│   ├── powertrain.py             # SiC inverter efficiency, torque blending, BBW regen
│   └── teams.py                  # 2026 constructors & drivers database
├── simulation/                   # Numerical simulation & optimal control engines
│   ├── energy_strategy.py        # Tactical styles (smart clipping, downcharging, MOM)
│   ├── lap_sim.py                # Forward Euler numerical lap time & energy integrator
│   ├── optimizer.py              # Pontryagin's Minimum Principle (PMP) optimal solver
│   └── stint_sim.py              # Bayesian tire degradation & multi-lap stint wear
├── tracks/                       # 24 Grand Prix Circuit Registry
│   ├── calendar.py               # Complete 2026 FIA World Championship calendar
│   ├── circuits.py               # Closed 3D geometries, corner apexes, elevation profiles
│   └── track.py                  # Geometric path interpolation & elevation curves
├── render/                       # Visualization & publication engines
│   ├── animator.py               # 2D motion trail GIF/video renderer
│   ├── build_hub_data.py         # Multi-core parallel precomputation of all 24 GPs
│   ├── generate_web_hub.py       # Production compiler for Unified Web Hub
│   ├── interactive_html.py       # Standalone 60 FPS single-race telemetry cockpit
│   ├── telemetry_plot.py         # 4-panel publication-grade dark-mode telemetry charts
│   └── web_hub_template.html     # Responsive 60-144 FPS Web Hub & Battle Studio template
├── briefings/                    # Technical whitepapers & LinkedIn engineering posts
│   ├── technical_analysis.md     # In-depth engineering whitepaper & mathematical proofs
│   ├── linkedin_posts.md         # Technical executive briefings & post templates
│   └── linkedin_generator.py     # Programmatic post generator from simulation runs
├── output/                       # Compiled assets & precomputed championship datasets
│   ├── championship_data.json    # Precomputed master 24-race telemetry dataset
│   ├── championship_data.js      # Direct file:/// browser bundle
│   └── index.html                # Unified Interactive 24-Circuit Web Hub
├── run_engine.py                 # Unified CLI entrypoint
└── test_sim.py                   # Verification suite & baseline benchmark tests
```

---

## 🔬 Mathematical Formulations

### 1. Longitudinal Propulsive Acceleration
$$m \frac{dv}{dt} = \frac{P_{\text{ICE}} + P_{\text{MGU-K}}}{v} - \frac{1}{2} \rho(h) C_d A v^2 - C_{rr} m g - m g \sin(\theta)$$

### 2. Dual-Node Battery Electro-Thermal Balance
$$\begin{aligned}
m_{\text{core}} C_{p} \frac{dT_{\text{core}}}{dt} &= I^2 R_{\text{int}}(T, \text{SoC}) - \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th}}} \\
m_{\text{surf}} C_{p} \frac{dT_{\text{surface}}}{dt} &= \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th}}} - \dot{Q}_{\text{coolant}}
\end{aligned}$$

### 3. Butler-Volmer Lithium Plating Boundary
$$\eta_{\text{plating}} = \Phi_{\text{solid}} - \Phi_{\text{electrolyte}} - U_{\text{eq}}(\text{SoC}) < 0\text{ mV vs Li/Li}^+ \implies \text{Metallic Dendrite Plating}$$

### 4. FIA Article 5.4.8 Speed Tapering Envelope
$$P_{\text{max}}(v) = \begin{cases} 
350\text{ kW} & v \le 290\text{ km/h} \\
1800 - 5.0 \cdot v & 290 < v < 345\text{ km/h} \\
0\text{ kW} & v \ge 345\text{ km/h}
\end{cases}$$

---

## 🧪 Verification & Benchmarking

To run the verification test suite:
```bash
python test_sim.py
```
To run benchmarks on any Grand Prix:
```bash
python run_engine.py --track spa --optimize
```
