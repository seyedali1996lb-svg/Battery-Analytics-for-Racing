# FIA Formula 1 2026 Technical Regulations: Engineering Specification

## 1. Overview & Core Philosophy

The 2026 FIA Formula 1 Technical Regulations represent the most radical thermodynamic and aerodynamic transformation in motorsport history. By eliminating the Motor Generator Unit - Heat (MGU-H) and shifting propulsive duties toward a 50/50 split between internal combustion and electrical power, the regulations introduce profound energy management, thermal dissipation, and optimal control challenges.

This document serves as the formal specification and engineering basis for the simulation platform.

---

## 2. Power Unit Architecture Comparison (2024 vs. 2026)

| Parameter | 2022–2025 Regulations | 2026 Technical Regulations | Engineering Impact |
| :--- | :--- | :--- | :--- |
| **Combustion Engine (ICE)** | 1.6L V6 Turbo (~560–600 kW / 750–800 hp) | 1.6L V6 Turbo (~400 kW / 536 hp) | **-30% reduction** in continuous mechanical power |
| **Fuel Flow Rate Limit** | $100\text{ kg/h}$ mass limit | $3{,}000\text{ MJ/h}$ gross energy limit ($\approx 70\text{ kg/h}$) | Direct transition from mass to chemical energy metering |
| **MGU-K Maximum Power** | $120\text{ kW}$ (~161 hp) | **$350\text{ kW}$ (~469 hp)** | **+192% increase** in peak electrical propulsive duty |
| **MGU-K Braking Recovery** | Capped at $2.0\text{ MJ/lap}$ | **$350\text{ kW}$ instantaneous (no lap limit)** | Braking regen nearly tripled |
| **MGU-H (Turbo-Compound)** | Unlimited continuous recovery (~400 kW) | **ELIMINATED** | **No continuous straightaway electrical generation** |
| **Energy Store (ES) Buffer** | $4.0\text{ MJ}$ usable window | **$4.0\text{ MJ}$ usable window** | Buffer capacity unchanged despite 3x higher power draw |
| **Minimum Vehicle Mass** | $798\text{ kg}$ | **$768\text{ kg}$** | **-30 kg reduction** (-4% chassis mass) |
| **Wheelbase & Width** | $3{,}600\text{ mm}$ wheelbase / $2{,}000\text{ mm}$ width | $3{,}400\text{ mm}$ wheelbase / $1{,}900\text{ mm}$ width | Reduced aerodynamic drag area ($C_d A$) |
| **Aerodynamic Concept** | Ground-effect venturi tunnels | Active Aerodynamics (Dual-State Wings: Z/X Modes) | Active drag reduction replacing classic DRS |

---

## 3. Regulatory Governing Articles

### 3.1 Article 5.4.1: Energy Store Usable Capacity Window
$$\Delta E_{\text{ES, usable}} \le 4.0\text{ Megajoules per lap} \quad (\approx 1.111\text{ kWh})$$

- The state of charge (SoC) buffer available for MGU-K deployment between the start and finish lines of any timed lap cannot exceed $4.0\text{ MJ}$.
- At continuous full $350\text{ kW}$ deployment:
  $$\Delta t_{\text{full\_boost}} = \frac{4.0\text{ MJ}}{0.350\text{ MW}} = \mathbf{11.429\text{ seconds}}$$
- High-speed circuits (Monza, Spa, Baku, Silverstone) demand 50 to 58 seconds of full-throttle acceleration per lap, creating an unavoidable **4.5 to 14.0 MJ net electrical deficit** per lap.

---

### 3.2 Article 5.4.8: Speed-Dependent Power Derating Curve (Speed Taper)
To limit straightaway terminal velocities and control kinetic energy accumulation before heavy braking zones, the FIA mandates an automatic, monotonic derating of MGU-K propulsive power above $290\text{ km/h}$ (note: published sources vary slightly between $345\text{ km/h}$ and $355\text{ km/h}$ for the zero-cutoff; the simulator implements $355\text{ km/h}$):

$$P_{\text{MGU-K, max}}(v) = \begin{cases}
350.0\text{ kW} & \text{if } v \le 290.0\text{ km/h} \quad (80.56\text{ m/s}) \\
350.0 \cdot \frac{355.0 - v_{\text{km/h}}}{65.0} & \text{if } 290.0 < v < 355.0\text{ km/h} \\
0.0\text{ kW} & \text{if } v \ge 355.0\text{ km/h} \quad (98.61\text{ m/s})
\end{cases}$$

#### Key Derating Checkpoints:
- At $290\text{ km/h}$ ($80.6\text{ m/s}$): $\mathbf{350.0\text{ kW}}$ (100% boost)
- At $300\text{ km/h}$ ($83.3\text{ m/s}$): $\mathbf{296.2\text{ kW}}$ (84.6% boost)
- At $322.5\text{ km/h}$ ($89.6\text{ m/s}$): $\mathbf{175.0\text{ kW}}$ (50.0% boost)
- At $340\text{ km/h}$ ($94.4\text{ m/s}$): $\mathbf{80.8\text{ kW}}$ (23.1% boost)
- At $355\text{ km/h}$ ($98.6\text{ m/s}$): $\mathbf{0.0\text{ kW}}$ (MGU-K cutoff)

---

### 3.3 Article 5.4.9: Manual Override Mode (MOM) / Push-to-Pass
To replace the traditional Drag Reduction System (DRS) and promote on-track overtaking, Article 5.4.9 provides an extended electrical power envelope for a trailing car within 1.0 second of a competitor:

$$P_{\text{MOM, max}}(v) = \begin{cases}
350.0\text{ kW} & \text{if } v \le 337.0\text{ km/h} \\
350.0 - 19.44 \cdot (v_{\text{km/h}} - 337.0) & \text{if } 337.0 < v \le 355.0\text{ km/h} \\
0.0\text{ kW} & \text{if } v > 355.0\text{ km/h}
\end{cases}$$

#### Strategic Implication:
Between $290\text{ km/h}$ and $345\text{ km/h}$, an attacking car using MOM maintains up to **$+150\text{ kW}$ to $+250\text{ kW}$ of propulsive surplus** over the leading defending car, creating an overspeed advantage of **$+15\text{ to }+25\text{ km/h}$** into primary braking zones.

---

### 3.4 Active Aerodynamics Framework: Dual-Mode Wings

Instead of classic DRS wing flap rotation, 2026 regulations prescribe active front and rear wings operating synchronously between two discrete states:

#### Z-Mode (Cornering / High Downforce):
- Activated below $180\text{ km/h}$ and in all cornering zones.
- Coefficient of Drag Area: $C_d A = 1.15\text{ m}^2$
- Coefficient of Lift Area: $C_L A = 3.60\text{ m}^2$
- Maximum lateral cornering grip: up to $4.5g\text{ to }5.2g$.

#### X-Mode (Straightaways / Low Drag):
- Activated automatically on straightaways when steering angle is centered and velocity exceeds $180\text{ km/h}$.
- Aerodynamic drag is reduced by **$\approx 18.3\%$** (calibrated to $320\text{–}340\text{ km/h}$ terminal speeds):
  $$C_d A_{\text{X-Mode}} = 0.94\text{ m}^2$$
- Downforce is reduced ($C_L A = 1.10\text{ m}^2$), minimizing aerodynamic drag power loss:
  $$P_{\text{drag}} = \frac{1}{2} \rho C_d A v^3$$

---

### 3.5 FIA 2027 Power Unit Package (`--reg-year 2027`)
To ease qualifying energy starvation and shift the nominal ICE/MGU-K power split from ~53/47 toward **58/42**, the simulator supports the agreed 2027 Power Unit regulation preset via `get_regulation_spec(2027)` / `--reg-year 2027`:
- **ICE Max Power:** $420\text{ kW}$ ($+5\%$ fuel energy flow limit to $3{,}150\text{ MJ/h}$).
- **Standard MGU-K Deployment:** $300\text{ kW}$ (tapering linearly from $290$ to $355\text{ km/h}$ by default, or flat $300\text{ kW}$ when `enable_speed_taper=False`).
- **Overtake Mode / Peak MGU-K:** Retains $350\text{ kW}$ up to $337\text{ km/h}$.
- **Max Braking Harvest:** Increased from $350\text{ kW}$ to $375\text{ kW}$.
- **Energy Store Usable Window:** Expanded from $4.0\text{ MJ}$ to $4.5\text{ MJ}$.
- **Configurable Aero & Taper Sensitivity:** `F12026Vehicle` and `ActiveAeroModel` accept `enable_speed_taper`, `aero_drag_scale`, and `aero_downforce_scale` (e.g., `0.95` for a $-5\%$ drag and downforce package), and `SimulationResult` / `compute_time_delta()` expose `clipping_time_s`, `starvation_time_s`, `taper_time_s`, and spatial $\Delta t(s)$ traces.

---

## 4. The 2026 Energy Paradox

In the absence of the continuous turbo-compounding MGU-H, the vehicle's electrical energy balance per lap is:

$$\Delta E_{\text{net}} = E_{\text{harvested}} - E_{\text{deployed}}$$

Where:
- $E_{\text{harvested}} = \int_{\text{braking}} P_{\text{regen}} \, dt + \int_{\text{downcharge}} P_{\text{ICE}\to\text{ES}} \, dt$
- $E_{\text{deployed}} = \int_{\text{accel}} P_{\text{MGU-K}} \, dt$

On low-downforce, high-speed tracks like Monza:
- Kinetic braking recovery yields: **$\approx 2.45\text{ MJ}$**
- Maximum usable buffer allowed: **$4.00\text{ MJ}$**
- Energy required to sustain full boost on all straights: **$\approx 19.30\text{ MJ}$**
- **Net Energy Deficit:** **$16.85\text{ MJ}$ per lap**!

This irreversible deficit forces engineers to implement tactical control policies:
1. **Lift & Coast:** Early throttle lift before braking to recover kinetic energy without friction brake dissipation.
2. **Smart Speed-Clipping:** Cutting electrical boost at $280\text{–}290\text{ km/h}$ to preserve buffer for high-acceleration corner exits.
3. **ICE Generator Downcharging:** Running the ICE at full throttle to drive the MGU-K as a generator on straights, burning chemical fuel to charge the battery.
