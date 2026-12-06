# High-Fidelity Physics & Optimal Control Engine Specification

## 1. Overview

The simulation platform implements a physics-first numerical framework modeling coupled 3D longitudinal chassis dynamics, electrochemistry, thermal heat transfer, and optimal control mathematics. This document provides the mathematical derivations, constitutive equations, and numerical integration schemes used in the engine.

---

## 2. Longitudinal Vehicle Dynamics

### 2.1 Governing Equation of Motion
The instantaneous longitudinal acceleration of the vehicle along track coordinate $s$ is governed by Newton's Second Law:

$$m \frac{dv}{dt} = F_{\text{traction}} - F_{\text{drag}} - F_{\text{rolling}} - F_{\text{grade}}$$

Where:
- $m$: Instantaneous vehicle mass ($768\text{ kg}$ minimum chassis + fuel mass $m_{\text{fuel}}(t)$).
- $v$: Vehicle velocity ($m/s$).
- $F_{\text{traction}}$: Net propulsive wheel force ($N$).
- $F_{\text{drag}}$: Aerodynamic drag force ($N$).
- $F_{\text{rolling}}$: Tire rolling resistance ($N$).
- $F_{\text{grade}}$: Gravitational grade force ($N$).

---

### 2.2 Aerodynamic Forces & Barometric Density Scaling
Aerodynamic forces scale with ambient atmospheric density $\rho(h)$, modeled via the International Standard Atmosphere (ISA):

$$\rho(h) = \rho_0 \cdot \left( 1 - \frac{L \cdot h}{T_0} \right)^{\frac{g \cdot M}{R \cdot L}}$$

Where $\rho_0 = 1.225\text{ kg/m}^3$, $T_0 = 288.15\text{ K}$, and $L = 0.0065\text{ K/m}$.

#### Drag & Downforce:
$$F_{\text{drag}} = \frac{1}{2} \rho(h) \cdot (C_d A)_{\text{mode}} \cdot v^2$$
$$F_{\text{downforce}} = \frac{1}{2} \rho(h) \cdot (C_L A)_{\text{mode}} \cdot v^2$$

#### Mode Switching:
$$(C_d A, C_L A) = \begin{cases}
(0.52\text{ m}^2, 1.12\text{ m}^2) & \text{in X-Mode (Straightaways, } v > 180\text{ km/h}) \\
(1.15\text{ m}^2, 3.20\text{ m}^2) & \text{in Z-Mode (Cornering, } v \le 180\text{ km/h})
\end{cases}$$

---

### 2.3 Tire Grip & Cornering Velocity Boundary
Maximum cornering speed through track curvature radius $R(s)$ is governed by tire normal load and lateral friction coefficient $\mu_{\text{lat}}$:

$$F_{\text{normal}} = m \cdot g \cdot \cos(\theta) + F_{\text{downforce}} + F_{\text{banked}}$$

$$v_{\text{corner, max}}(s) = \sqrt{\frac{\mu_{\text{lat}} \cdot F_{\text{normal}} \cdot R(s)}{m}}$$

Where tire friction $\mu_{\text{lat}}$ degrades dynamically based on cumulative Bayesian tire degradation $\gamma(t)$ and compound temperature.

---

### 2.4 Gravitational Grade Resistance
On continuous 3D elevation profiles with track slope angle $\theta(s)$:

$$F_{\text{grade}}(s) = m \cdot g \cdot \sin(\theta(s))$$

$$\theta(s) = \arctan\left(\frac{dz}{ds}\right)$$

On steep uphill ascents (e.g. Raidillon at Spa, 18% slope, $\sin(\theta) \approx 0.179$):
$$F_{\text{grade}} \approx 768 \times 9.807 \times 0.179 \approx 1{,}348\text{ N} \implies P_{\text{grade}} \approx 112.3\text{ kW at } 300\text{ km/h}$$

---

## 3. Dual-Node Electro-Thermal Battery Dynamics

The battery model is parameterized against high-power motorsport cylindrical/pouch cells (Molicel INR-21700-P45B formulation, 216s2p topology, $850\text{ V}$ nominal, $45\text{ A}$ continuous per cell).

### 3.1 Non-Linear Constant-Power Inverter Solver
Because the inverter demands constant electrical power $P_{\text{dc}}$ regardless of voltage, terminal voltage $V_t$ and pack current $I$ are strongly coupled:

$$P_{\text{dc}} = V_t \cdot I = (V_{\text{ocv}}(\text{SoC}) - I \cdot R_{\text{int}}(T, \text{SoC})) \cdot I$$

Rearranging into quadratic form:
$$R_{\text{int}} \cdot I^2 - V_{\text{ocv}} \cdot I + P_{\text{dc}} = 0$$

Solving for instantaneous pack current $I$:
$$I = \frac{V_{\text{ocv}} - \sqrt{V_{\text{ocv}}^2 - 4 \cdot R_{\text{int}} \cdot P_{\text{dc}}}}{2 \cdot R_{\text{int}}}$$

#### Terminal Voltage Sag:
$$V_t = V_{\text{ocv}}(\text{SoC}) - I \cdot R_{\text{int}}(T, \text{SoC})$$

If the discriminant $V_{\text{ocv}}^2 - 4 R_{\text{int}} P_{\text{dc}} < 0$, or if $V_t < 650\text{ V}$ (inverter undervoltage floor), the inverter is voltage-sag limited and forced to clip propulsive power.

---

### 3.2 Internal Resistance Dynamics
Calibrated pack nominal internal resistance is **$3.5\text{ m}\Omega$** ($0.0035\ \Omega$), which scales dynamically with cell core temperature $T_{\text{core}}$ and State of Charge (SoC):

$$R_{\text{int}}(T_{\text{core}}, \text{SoC}) = R_{\text{nom}} \cdot f_T(T_{\text{core}}) \cdot f_{\text{SoC}}(\text{SoC})$$

$$f_T(T_{\text{core}}) = \exp\left( \frac{E_a}{R_g} \left( \frac{1}{T_{\text{core}} + 273.15} - \frac{1}{298.15} \right) \right)$$

$$f_{\text{SoC}}(\text{SoC}) = 1.0 + 0.6 \cdot \exp(-12.0 \cdot \text{SoC}) + 0.3 \cdot \exp(15.0 \cdot (\text{SoC} - 0.95))$$

---

### 3.3 Dual-Node Thermal Balance (Core vs. Surface)
Due to low transverse thermal conductivity through the jelly-roll electrode layers, the cell exhibits a significant internal thermal gradient between the active core and outer surface:

$$\begin{aligned}
m_{\text{core}} C_{p,\text{core}} \frac{dT_{\text{core}}}{dt} &= P_{\text{Joule}} + P_{\text{entropic}} - \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th, internal}}} \\
m_{\text{surf}} C_{p,\text{surf}} \frac{dT_{\text{surface}}}{dt} &= \frac{T_{\text{core}} - T_{\text{surface}}}{R_{\text{th, internal}}} - \dot{Q}_{\text{coolant}}
\end{aligned}$$

Where:
- $P_{\text{Joule}} = I^2 \cdot R_{\text{int}}(T_{\text{core}}, \text{SoC})$ (Bernardi irreversible heating).
- $P_{\text{entropic}} = I \cdot T_{\text{core}} \cdot \frac{\partial V_{\text{ocv}}}{\partial T}$ (Reversible entropic heating).
- $R_{\text{th, internal}} \approx 0.0022\text{ K/W}$ (core-to-casing conduction resistance).
- $\dot{Q}_{\text{coolant}} = \dot{m} C_p (T_{\text{out}} - T_{\text{in}})$ (forced dielectric liquid cooling).

---

## 4. Butler-Volmer Lithium Plating Kinetic Boundary

Under $350\text{ kW}$ kinetic energy recovery (charging currents $>420\text{ A}$), the graphite anode surface overpotential $\eta_{\text{plating}}$ is monitored against the metallic lithium reduction potential:

$$\eta_{\text{plating}} = \Phi_{\text{solid}} - \Phi_{\text{electrolyte}} - U_{\text{eq}}(\text{SoC})$$

The local current density $j_{\text{chg}}$ is related to overpotential via the Butler-Volmer equation:

$$j_{\text{chg}} = j_0 \left[ \exp\left( \frac{\alpha_a F}{R_g T} \eta \right) - \exp\left( -\frac{\alpha_c F}{R_g T} \eta \right) \right]$$

When $\eta_{\text{plating}} < 0\text{ mV vs Li/Li}^+$:
- Lithium ions reduce onto the anode surface as metallic dendrites rather than intercalating into graphite.
- The Battery Management System (BMS) triggers an immediate plating alert and derates kinetic recovery.

---

## 5. Inverter Silicon Carbide (SiC) Efficiency Model

The 3-phase traction inverter utilizes a Silicon Carbide (SiC) MOSFET bridge operating at $98\%$ nominal efficiency:

$$P_{\text{loss, inverter}} = P_{\text{conduction}} + P_{\text{switching}}$$

$$P_{\text{conduction}} = 3 \cdot I_{\text{rms}}^2 \cdot R_{\text{ds(on)}}(T_{\text{inv}})$$

$$P_{\text{switching}} = f_{\text{sw}} \cdot (E_{\text{on}} + E_{\text{off}}) \cdot \frac{V_{\text{dc}}}{V_{\text{ref}}} \cdot \frac{I_{\text{rms}}}{I_{\text{ref}}}$$

At full $350\text{ kW}$ load, inverter thermal dissipation generates $\sim 7.0\text{ kW}$ of heat which must be evacuated by the low-temperature liquid cooling circuit.

---

## 6. Pontryagin's Minimum Principle (PMP) Optimal Energy Allocation

To determine the mathematically optimal deployment trajectory $P_{\text{MGU-K}}^*(s)$, the engine formulates the problem as a continuous Hamiltonian minimization:

### 6.1 Objective Function
Minimize total lap time $T$ subject to boundary conditions and battery capacity:

$$J = \int_0^L \frac{1}{v(s)} \, ds \quad \text{subject to} \quad \Delta E_{\text{ES}} \le 4.0\text{ MJ}$$

### 6.2 Hamiltonian Function
$$\mathcal{H} = \frac{1}{v} + \lambda_v(s) \cdot \frac{dv}{ds} + \lambda_E(s) \cdot \frac{dE}{ds}$$

Where:
- $\lambda_v(s)$: Costate variable for velocity.
- $\lambda_E(s)$: Costate variable (marginal shadow price of battery energy).

### 6.3 Optimal Control Law
From Pontryagin's stationarity condition $\frac{\partial \mathcal{H}}{\partial P_{\text{MGU-K}}} = 0$:

$$\frac{\lambda_v(s)}{m \cdot v(s)} = \frac{\lambda_E(s)}{\eta_{\text{elec}}}$$

Because kinetic sensitivity decays as $\frac{1}{v^3}$, the optimal control solver dictates an exponential tapering of electrical power as vehicle speed approaches $280\text{–}290\text{ km/h}$, reserving buffer energy exclusively for slow-speed corner exits.

---

## 7. Bayesian Quadratic Tire Degradation & Stint Simulator

Tire degradation $\gamma(t)$ is modeled as a non-linear quadratic function of cumulative frictional energy work $W_{\text{friction}}$ and thermal history:

$$\Delta t_{\text{deg}}(k) = \alpha \cdot k + \beta \cdot k^2 + \delta_{\text{thermal}}(T_{\text{tread}})$$

Where:
- $k$: Lap number in current stint.
- $\alpha$: Linear mechanical abrasion coefficient.
- $\beta$: Non-linear thermal degradation coefficient.
- Cliff Lap $k_{\text{cliff}}$: The inflection point where $\frac{d^2(\Delta t)}{dk^2}$ exceeds critical grip threshold ($>0.15\text{ s/lap}^2$).

### Compound Calibration:
- **Soft (C5):** $\alpha = 0.045\text{ s/lap}$, $\beta = 0.012$, $k_{\text{cliff}} \approx 14\text{ laps}$.
- **Medium (C3):** $\alpha = 0.025\text{ s/lap}$, $\beta = 0.005$, $k_{\text{cliff}} \approx 22\text{ laps}$.
- **Hard (C1):** $\alpha = 0.012\text{ s/lap}$, $\beta = 0.002$, $k_{\text{cliff}} \approx 34\text{ laps}$.

---

## 8. Probabilistic CRN Multi-Stint Strategy & Empirical Priors

To bridge single-lap physics with full Grand Prix race strategy without conflating unidentifiable parameters with physical truth, the simulation suite includes three empirical modules:

1. **Auditable OpenF1 Lap Cleaning (`simulation/lap_audit.py`):**
   - Retains every lap row and assigns an explicit `exclude_reason` (`missing_time`, `lap_one`, `in_lap`, `out_lap`, `non_dry_compound`, `missing_tyre_life`, `non_green`, `deleted`, `slow`, or `ok`).
   - Reconstructs `TrackStatus` from OpenF1 `race_control` messages and tests slow laps against a `1.07 * race_median` threshold.

2. **Measured Pit-Loss & Neutralization Priors (`simulation/race_priors.py`):**
   - Green-flag pit loss is measured as $(t_{\text{in}} + t_{\text{out}}) - 2 \cdot \tilde{t}_{\text{clean}}$ using surrounding clean laps on both sides of the stop, aggregated per circuit via MAD-clipped medians (global median $22.2\text{ s}$; e.g. Spa $18.2\text{ s}$, Imola $28.1\text{ s}$).
   - Safety Car ($\approx 0.61/\text{race}$) and VSC ($\approx 0.43/\text{race}$) frequencies are shrunk toward the global mean using a Poisson-gamma empirical-Bayes prior strength estimator (`estimate_prior_strength`).

3. **Common-Random-Numbers (CRN) Strategy Evaluation (`simulation/race_strategy.py`):**
   - Linear wear slopes are anchored to empirical 2023–2025 hierarchical priors (Soft $0.058$, Medium $0.049$, Hard $0.037\text{ s/lap}$) scaled by `CIRCUIT_WEAR_MULTIPLIERS`, alongside optional 2026 quadratic thermal cliff terms ($\gamma_{\text{base}}$).
   - Fresh compound pace offset ($\alpha$, soft vs. hard) is not uniquely identified by race lap times alone and is therefore treated as an explicit assumption swept across 1D and 2D `(soft_adv_s × deg_scale)` grids.
   - All candidate multi-stint strategies are evaluated on identical random draws of degradation, compound offset, pit loss, and SC/VSC neutralizations, then ranked by expected regret ($\mathbb{E}[T_s - \min_{s'} T_{s'}]$).
