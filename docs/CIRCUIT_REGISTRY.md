# Complete 2026 Formula 1 Championship Circuit Registry & Energy Profiles

## 1. Overview

The platform features the complete 24-race 2026 FIA Formula 1 World Championship calendar. Every circuit is modeled as a continuous, mathematically closed 3D polyline $(x, y, z \to 0, 0, 0)$ calibrated to exact official FIA lengths, integrated with real-world elevation profiles, corner apex coordinates, and altitude-dependent atmospheric air density ($\rho$).

---

## 2. Master 24-Circuit Technical Table

| Rnd | Grand Prix | Host Country | Circuit Name | Length (m) | Full Throttle % | Alt (m) | Air Density $\rho$ | Energy Severity Class |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **01** | Bahrain GP | Bahrain | Bahrain International Circuit | 5,412 | 64% | 7 | 1.224 kg/m³ | Severe Braking Regen |
| **02** | Saudi Arabian GP | Saudi Arabia | Jeddah Corniche Circuit | 6,174 | 79% | 12 | 1.223 kg/m³ | High-Speed Continuous |
| **03** | Australian GP | Australia | Albert Park Circuit | 5,278 | 73% | 10 | 1.223 kg/m³ | Flowing Transition |
| **04** | Japanese GP | Japan | Suzuka International Racing Course | 5,807 | 68% | 45 | 1.218 kg/m³ | High Lateral Load / Deg |
| **05** | Chinese GP | China | Shanghai International Circuit | 5,451 | 60% | 5 | 1.224 kg/m³ | Long Straight (1.2 km) |
| **06** | Miami GP | United States | Miami International Autodrome | 5,412 | 58% | 3 | 1.225 kg/m³ | Stop-and-Go Traction |
| **07** | Emilia Romagna GP | Italy | Autodromo Enzo e Dino Ferrari (Imola) | 4,909 | 71% | 45 | 1.218 kg/m³ | Undulating Up/Down |
| **08** | Monaco GP | Monaco | Circuit de Monaco | 3,337 | 45% | 48 | 1.218 kg/m³ | Tight Mechanical Grip |
| **09** | Canadian GP | Canada | Circuit Gilles Villeneuve | 4,361 | 68% | 15 | 1.223 kg/m³ | Heavy Braking / Chicanes |
| **10** | Spanish GP | Spain | Circuit de Barcelona-Catalunya | 4,657 | 65% | 120 | 1.207 kg/m³ | Aero Benchmark |
| **11** | Austrian GP | Austria | Red Bull Ring | 4,318 | 77% | 677 | 1.135 kg/m³ | Short Lap / High Power |
| **12** | British GP | Great Britain | Silverstone Circuit | 5,891 | 78% | 155 | 1.202 kg/m³ | High-Speed Apexes |
| **13** | Hungarian GP | Hungary | Hungaroring | 4,381 | 55% | 230 | 1.192 kg/m³ | Low-Speed Twist / Thermal |
| **14** | Belgian GP | Belgium | Circuit de Spa-Francorchamps | 7,004 | 75% | 415 | 1.168 kg/m³ | Extreme Raidillon Ascent |
| **15** | Dutch GP | Netherlands | Circuit Zandvoort | 4,259 | 65% | 5 | 1.224 kg/m³ | Banked Curves (18° T3/T14) |
| **16** | Italian GP | Italy | Autodromo Nazionale Monza | 5,793 | 78% | 185 | 1.198 kg/m³ | **Extreme Starvation Cliff** |
| **17** | Azerbaijan GP | Azerbaijan | Baku City Circuit | 6,003 | 62% | -28 | 1.229 kg/m³ | Longest Straight (2.2 km) |
| **18** | Singapore GP | Singapore | Marina Bay Street Circuit | 4,940 | 50% | 15 | 1.223 kg/m³ | High Thermal Soak / Heat |
| **19** | United States GP | United States | Circuit of the Americas (COTA) | 5,513 | 64% | 160 | 1.201 kg/m³ | 41m Turn 1 Ascent |
| **20** | Mexico City GP | Mexico | Autódromo Hermanos Rodríguez | 4,304 | 62% | 2,229 | **0.965 kg/m³** | **High Altitude / Thin Air** |
| **21** | São Paulo GP | Brazil | Autódromo José Carlos Pace (Interlagos)| 4,309 | 70% | 785 | 1.122 kg/m³ | Counter-Clockwise / Senna S |
| **22** | Las Vegas GP | United States | Las Vegas Strip Circuit | 6,201 | 77% | 610 | 1.144 kg/m³ | Cold Night Tire Grain |
| **23** | Qatar GP | Qatar | Losail International Circuit | 5,419 | 72% | 10 | 1.223 kg/m³ | Continuous Lateral Load |
| **24** | Abu Dhabi GP | United Arab Emirates | Yas Marina Circuit | 5,281 | 64% | 5 | 1.224 kg/m³ | Twilight Season Finale |

---

## 3. Deep Dives into Archetypal Energy Challenges

### 3.1 Autodromo Nazionale Monza (Round 16) · The Temple of Starvation
- **The Physical Challenge:** 78% full-throttle duty cycle across Curva Grande, Lesmo 1 & 2, Variante Ascari, and the Parabolica.
- **Starvation Meter:** Meter 1,400 to 1,640 (Curva Grande Entry).
- **Tactical Solution:** Unconstrained deployment exhausts the 4.0 MJ buffer before reaching the first chicane exit. The optimal control strategy clamps MGU-K boost above $285\text{ km/h}$, reserving electrical torque for exits from slow chicanes (Variante del Rettifilo and Variante Roggia), saving **0.89s per lap**.

---

### 3.2 Circuit de Spa-Francorchamps (Round 14) · The Raidillon Gravitational Penalty
- **The Physical Challenge:** Extreme 42m vertical elevation climb from Eau Rouge to Raidillon crest, followed by the 2.0 km Kemmel Straight.
- **Gravitational Power Drag:** $112.3\text{ kW}$ of pure grade drag on top of high aerodynamic drag.
- **Tactical Solution:** Drivers who dump full 350 kW up Raidillon suffer early battery exhaustion, dropping top speed on Kemmel from $366\text{ km/h}$ down to $315\text{ km/h}$. Managing throttle up the hill and triggering Manual Override Mode (MOM) on the Kemmel straight delivers decisive overtaking opportunities.

---

### 3.3 Autódromo Hermanos Rodríguez, Mexico City (Round 20) · Thin Air Aerodynamics
- **The Physical Challenge:** Situated at an altitude of $2{,}229\text{ meters}$, barometric air density drops to **$\rho = 0.965\text{ kg/m}^3$** (a $21.2\%$ reduction compared to sea level).
- **Aerodynamic & Thermal Impact:**
  - Straightaway drag is drastically reduced, allowing the 400 kW ICE to achieve terminal speeds $>355\text{ km/h}$ despite lower power.
  - Cornering downforce is reduced by $21.2\%$, making braking stability fragile.
  - Air cooling capacity is diminished, requiring higher dielectric coolant flow rates ($>26\text{ LPM}$) to prevent battery core temperatures exceeding $70^\circ\text{C}$.

---

### 3.4 Circuit Zandvoort (Round 15) · Banked Corner Equilibrium
- **The Physical Challenge:** Turn 3 (Hugenholtz) and Turn 14 (Arie Luyendykbocht) feature steep $18^\circ$ banking angles.
- **Physics Coupling:** The banking angle provides a normal load component $F_{\text{bank}} = m \cdot g \cdot \sin(18^\circ)$, allowing cars to carry $20\text{–}30\text{ km/h}$ higher apex speeds without scrubbing front tire energy, preserving kinetic momentum onto the straight.
