# Formula 1 2026 Simulation Platform: Documentation Index

Welcome to the technical documentation suite for the **F1 2026 Battery & Energy Dynamics Simulation Platform**. This documentation is divided into specialized manuals covering engineering regulations, mathematical formulations, circuit specifications, and frontend operations.

---

## 📚 Dedicated Documentation Modules

### 1. [FIA 2026 Regulation Specification](file:///d:/Work/Ideas/Battery%20Racing/docs/REGULATION_SPECIFICATION.md)
Detailed engineering breakdown of the official FIA 2026 Power Unit and active aerodynamics regulations:
- **Article 5.4.1:** $4.0\text{ MJ}$ usable Energy Store buffer constraint & the 11.4s boost limit.
- **Article 5.4.8:** Speed-dependent power derating curve ($P_{\text{max}} = 350 \times \frac{355 - v}{65}\text{ kW}$, $290$–$355\text{ km/h}$).
- **Article 5.4.9:** Manual Override Mode (MOM) push-to-pass overtaking envelope ($350\text{ kW}$ up to $337\text{ km/h}$).
- **Fuel Flow Energy Limits:** $3{,}000\text{ MJ/h}$ gross chemical rate vs. $400\text{ kW}$ combustion baseline (`--reg-year 2027`: $420\text{ kW}$ ICE, $300\text{ kW}$ standard / $350\text{ kW}$ overtake MGU-K, $375\text{ kW}$ regen, $4.5\text{ MJ}$ buffer).
- **Active Aerodynamics:** Synchronized dual-state Z-Mode (cornering, $C_d A = 1.15\text{ m}^2$) vs. X-Mode (~18.3% drag reduction, $C_d A = 0.94\text{ m}^2$).

### 2. [Physics & Optimal Control Engine](file:///d:/Work/Ideas/Battery%20Racing/docs/PHYSICS_ENGINE.md)
Mathematical derivations, constitutive equations, and numerical solvers:
- **Longitudinal Chassis Dynamics:** 3D forces, road grade, and ISA barometric air density coupling ($\rho(h)$).
- **Dual-Node Battery Electro-Thermals:** Active jelly-roll core vs. outer surface casing gradients, Molicel INR-21700-P45B parameters, non-linear constant-power inverter solver, and voltage sag.
- **Butler-Volmer Kinetic Plating Limits:** Graphite anode overpotential boundaries ($\eta_{\text{plating}} < 0\text{ mV}$) on 350 kW braking regen.
- **Inverter Silicon Carbide (SiC) Model:** Dynamic conduction and switching loss maps.
- **Pontryagin's Minimum Principle (PMP):** Continuous Hamiltonian formulation for optimal energy allocation $P^*(s)$.
- **Bayesian Quadratic Tire Degradation:** Multi-compound (Soft, Medium, Hard) thermal degradation, cliff models, and circuit wear priors.
- **CRN Probabilistic Pit-Strategy, Spatial Validation & OpenF1 Auditing:** Lap-quality flagging (`lap_audit.py`), measured pit-loss, stint extraction/auditing, and Poisson-gamma shrunk SC/VSC priors (`race_priors.py`), FastF1 distance-aligned kinematic trace validation (`telemetry_validator.py`), and Common-Random-Numbers (CRN) expected-regret strategy ranking (`race_strategy.py`).

### 3. [24-Circuit Championship Calendar & Energy Profiles](file:///d:/Work/Ideas/Battery%20Racing/docs/CIRCUIT_REGISTRY.md)
Comprehensive technical guide to all 24 Grand Prix tracks on the 2026 FIA World Championship calendar:
- Master specification table with calibrated lengths, full throttle %, altitude, air density, and energy severity classes.
- Archetypal case studies: Monza starvation cliff, Spa Raidillon gravitational penalty, Mexico City thin air aerodynamics, and Zandvoort banked corner equilibrium.
- Automated 24-round registry & prior integrity validation via `validate_calendar_registry()` in `tracks/calendar.py`.

### 4. [Unified Web Hub & Battle Studio Operator Guide](file:///d:/Work/Ideas/Battery%20Racing/docs/WEB_HUB_USER_GUIDE.md)
Operator and user manual for the interactive HTML5/Canvas visualization suite:
- Offscreen canvas caching architecture for silky-smooth 60–144 FPS playback.
- Synchronized dual-axis telemetry strips and hover inspection crosshairs.
- 4-State energy classification, starvation heatmaps, and isometric 3D elevation terrain ribbons.
- Driver Battle Studio (22 drivers across 11 constructors including Cadillac, with 12-mini-sector dominance fingerprints), programmatic LinkedIn story exporter, and high-definition 6-slide carousel generator.
- Live ECU tuning, What-If regulatory sandbox, and Hardware-in-the-Loop (HIL) Dyno 17-channel CSV exporter.

### 5. [Technical Whitepaper: The 11.4-Second Paradox](file:///d:/Work/Ideas/Battery%20Racing/briefings/technical_analysis.md)
The foundational technical whitepaper analyzing the thermodynamic deficit, gear-downcharging physics, and the low-speed energy allocation sensitivity law ($\frac{\partial T}{\partial E} \propto \frac{1}{v^3}$).

### 6. [Human-Authentic Publication Standard](file:///d:/Work/Ideas/Battery%20Racing/docs/HUMAN_AUTHENTIC_PUBLICATION_STANDARD.md)
The authoritative engineering standard for writing human-authentic technical posts that bypass modern AI detectors (e.g. Pangram 4, MoE classifiers):
- Classifier mechanics: hard-negative mining, synthetic mirrors, and statistical cadence.
- Surface-level lexical and punctuation blacklists (banned buzzwords, em-dash caps, zero emojis).
- Deep-level structural blacklists (banning observational hooks, symmetrical numbered lists, restatement pivots, and polite polling questions).
- Technical grounding playbook and before/after case study (including Abu Dhabi 2026 single-thesis and light-mode editorial graphic standards).
- **Editorial Graphics & Season Audits:** Shared light-mode editorial plotting module (`render/editorial_style.py`) with visual provenance encoding, energy-conservation waterfalls, break-even sensitivity curves, and the 24-circuit Energy Trap Index (`render/season_2026_energy_index.py`).
- Automated enforcement via `briefings/lint_briefing.py` (pre-flight scorer) and `briefings/briefings_db.py` (SQLite briefings & simulation runs tracker).

---

*F1 2026 Battery & Energy Dynamics Simulation Platform — Independent Motorsport Dynamics Group.*
