# Unified Web Hub & Driver Battle Studio: User & Operator Guide

## 1. Architecture Overview

The **Unified 24-Circuit Web Hub (`output/index.html`)** is a zero-dependency, single-file HTML5/Canvas interactive telemetry platform. It is engineered for 100% offline compatibility, allowing engineers, commentators, and fans to launch the hub directly via `file:///` in any modern web browser (Chrome, Edge, Firefox, Safari) without requiring local Node.js or Python web servers.

### Performance Engine:
- **Offscreen Canvas Caching:** Static track ribbon geometry, 3D stilts, centerline, corner badges, grid lines, and telemetry traces are pre-rendered onto offscreen buffers (`trackBgCanvas`, `stripBgCanvas`). Per-frame rendering simply blits these cached buffers and draws dynamic playheads and vehicle markers, achieving smooth **60–144 FPS** with $>90\%$ reduction in draw calls.
- **Lazy Carousel Generation:** The six $1080 \times 1080$ publication slide canvases are rendered on-demand only when opening the Carousel tab or clicking download, avoiding any main UI thread freeze.

---

## 2. Navigating the Cockpit

### 2.1 Header & Track Navigation
- **Grand Prix Selector (`#track-select`):** Quickly switch between all 24 championship rounds (R01 Bahrain to R24 Abu Dhabi). Press `<` and `>` arrow buttons to step through the calendar.
- **Driver Matchup Selector:** Choose Driver A (main car, bold team color) and Driver B (tactical ghost competitor) from all 22 drivers across 11 constructors on the 2026 grid (including Cadillac).
- **Race Comparison Modes:**
  - `SOLO`: Driver A running against the unconstrained baseline.
  - `TACTICAL`: Compares aggressive full boost vs. optimal lift & coast.
  - `DOWNCHARGE`: Compares straightaway generator charging strategy.
  - `MOM OVERRIDE`: Shows the FIA Art. 5.4.9 push-to-pass overtaking mode.
  - `2024 V6 BENCHMARK`: Overlays the historical 2024 turbo-hybrid car (630 kW ICE + 120 kW MGU-K + MGU-H continuous power).
- **Theme Toggle (`#btn-theme-toggle`):** Instant switch between dark-mode carbon cockpit and high-contrast light mode.
- **Pit Wall Audio (`#btn-audio`):** Toggle interactive Web Audio API engine synthesized sawtooth and high-frequency MGU-K inverter whine. Automatically silences when paused or when switching tabs.

---

## 3. Interactive Track Map & Visual Modes

The central stage renders the circuit using dynamic visualization chips:

| View Chip | Mode | What It Shows |
| :--- | :--- | :--- |
| **FIA STATES** | `energy4` | Precomputed 4-State classifier: **Green** (750 kW Boost), **Yellow** (Art 5.4.8 Speed Taper), **Cyan** (350 kW BBW Regen), **Purple** (MOM Override), **Red** (Starvation Cutoff). |
| **STARVATION** | `starvation` | Battery buffer state along the lap: Green (>60% SoC), Yellow (25–60%), Orange (<25%), Red (0.00 MJ Cliff). |
| **VELOCITY** | `speed` | Color gradient mapping track speed from Blue (<160 km/h) up to Magenta (>320 km/h). |
| **3D ELEVATION** | `elevation` | Isometric 3D terrain ribbon with colored vertical stilt pillars displaying uphill climbs (Red) and downhill plunges (Cyan). |

### Multi-Car Constructor Overlay:
Click the **20-CAR GRID** button to display all 20 constructors simultaneously on the circuit in real-time, color-coded by authentic team liveries.

---

## 4. Synchronized Telemetry Strip

Docked directly beneath the track map, the telemetry strip provides dual Y-axis real-time trace analysis:
- **Left Y-Axis (Cyan):** Vehicle velocity (0 to 380 km/h).
- **Right Y-Axis (Gold):** Usable battery buffer energy (0.0 to 4.0 MJ).
- **Interactive Scrubber & Playhead:** Click or drag anywhere along the telemetry strip to scrub simulation time.
- **Hover Inspection Crosshair:** Hover over any point on the strip to inspect exact distance (m), instantaneous speed (km/h), and battery SoC (%).

---

## 5. Right Cockpit HUD Panels

### 5.1 Flight Telemetry Ribbon
- **Large Digital Speedometer:** Displays vehicle speed in km/h with shift light LEDs.
- **Real-Time Delta Badge:** Displays instantaneous delta vs. the unconstrained baseline (e.g. `+3.4 KM/H` or `-35.8 KM/H` during starvation).
- **Gear Indicator:** Current transmission gear (Gears 2 to 8) calculated from wheel rpm.
- **Active Aero Badge:** Displays instantaneous wing state: `X-MODE (LOW DRAG)` vs. `Z-MODE (DOWNFORCE)`.
- **Topography Badge:** Displays altitude above sea level (m) and slope grade (%).

### 5.2 MGU-K Power & Battery Circular Gauge
- **Bi-Directional Power Bar:** Displays electrical flow:
  - Green bar extending right: MGU-K deployment ($0\text{ to }+350\text{ kW}$).
  - Cyan bar extending left: Kinetic recovery ($0\text{ to }-350\text{ kW}$).
  - Yellow bar extending left: Generator downcharging ($0\text{ to }-100\text{ kW}$).
- **Circular SVG SoC Gauge:** Displays battery State of Charge percentage, usable energy in MJ, cell core temperature, surface temperature, and peak C-rate.
- **Dynamic Immersion Cooling:** Displays dielectric fluid inlet ($T_{\text{in}} \approx 40^\circ\text{C}$) and outlet ($T_{\text{out}} \approx 45.2^\circ\text{C}$) temperatures.

---

## 6. Live ECU Tuning & What-If Regulatory Sandbox

Located in the bottom panels, operators can adjust powertrain and regulatory parameters in real-time to observe dynamic changes on vehicle speed and starvation cliff locations:

1. **Battery Usable Buffer Slider (`0.0 to 8.0 MJ`):** Test the impact of relaxing the FIA 4.0 MJ limit. Setting buffer to $>5.5\text{ MJ}$ completely eliminates the Monza starvation cliff!
2. **MGU-K Power Slider (`200 to 500 kW`):** Observe how increasing electric power to 500 kW creates even more rapid energy depletion.
3. **Active Aero X-Mode Drag Reduction (`30% to 75%`):** Test extreme low-drag wing configurations.
4. **Live Powertrain Clipping Velocity (`slider-clip-vel`):** Adjust the speed threshold ($260\text{–}340\text{ km/h}$) where the ECU stops boosting down straights.
5. **ICE Downcharging Rate (`slider-downcharge-rate`):** Adjust straightaway generator harvesting ($0\text{–}100\text{ kW}$).
6. **Brake-by-Wire Hydraulic Bias (`slider-bbw-target`):** Adjust front-to-rear hydraulic brake bias migration ($50\%\text{–}70\%$).
7. **Dielectric Coolant Flow Rate (`slider-dielectric-flow`):** Adjust immersion pump flow ($10\text{–}40\text{ LPM}$) to manage battery core thermal headroom.
8. **2027 Comparison Modes (`+2027 PU`, `+2027 AERO`):** Toggle precomputed 2027 Power Unit (`420 kW` ICE / `300 kW` MGU-K / `4.5 MJ`, no high-speed taper) and 2027 PU + `-5%` Aero (`CdA`/`ClA` scaled to `0.95`) overlays on the track map, telemetry speed strip, cumulative $\Delta t(s)$ trace, and clipping duration readout (`Clip: ...s`).
9. **Aero Package Scale (`-10%` to `+5%`) & High-Speed Taper Toggle (`ON / OFF`):** Adjust overall `CdA`/`ClA` scaling and toggle the `290–355 km/h` speed taper live in the What-If Regulatory Sandbox.

---

## 7. Driver Battle Studio & Social Content Engine

Click **DRIVER BATTLE STUDIO** in the header or sidebar to open the full modal suite:

### 7.1 Head-to-Head Comparison Card
Provides sector-by-sector lap time delta, top speed comparison, energy deficit breakdown, and tactical summary between Driver A and Driver B.

### 7.2 Programmatic LinkedIn Post Generator
Automatically formats a publication-grade, technical breakdown explaining the engineering story of the matchup (with mathematical formulas, C-rates, and tactical tradeoffs). Click **COPY POST TO CLIPBOARD** for instant social sharing.

### 7.3 High-Definition 6-Slide Carousel Studio
Generates six publication-ready $1080 \times 1080$ PNG slides:
- **Slide 1:** Title Hero & Key Regulatory Paradox.
- **Slide 2:** Technical Telemetry Comparison & Speed Delta.
- **Slide 3:** Circuit Map with Starvation & Energy State Colorization.
- **Slide 4:** Electro-Thermal Battery Dynamics (C-rates, voltage sag, core temps).
- **Slide 5:** 20-Car Constructor Championship Standings.
- **Slide 6:** The Chief Powertrain Engineer Strategic Dilemma.

Click **DOWNLOAD ALL 6 SLIDES (PNG)** to initiate safe, sequential downloading (spaced by 500ms intervals with real-time progress toasts to prevent browser popup blocking).

---

## 8. Hardware-in-the-Loop (HIL) Dyno Exporter

Click **EXPORT HIL DYNO (CSV)** to export a synchronized 17-channel telemetry dataset ready for direct ingestion into chassis dynos, battery cyclers, and motorsport simulation software (e.g. MoTeC i2, ATLAS, AVL):

```csv
Timestamp_ms,Distance_m,VehicleSpeed_kmh,WheelSpeed_rpm,EngineSpeed_rpm,ICE_Torque_Nm,MGUK_Torque_Nm,DC_Bus_Voltage_V,DC_Bus_Current_A,Battery_SoC_pct,Battery_CoreTemp_C,Dielectric_Coolant_In_C,Dielectric_Coolant_Out_C,Inverter_Loss_kW,BBW_HydraulicBias_pct,Throttle_pct,Brake_pct
```

---

## 9. Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| **Spacebar** | Toggle simulation Play / Pause |
| **Left Arrow ($\leftarrow$)** | Step simulation backward 1.0 second |
| **Right Arrow ($\rightarrow$)** | Step simulation forward 1.0 second |
| **Up Arrow ($\uparrow$)** | Jump to start of lap |
| **Escape** | Close open modals |
