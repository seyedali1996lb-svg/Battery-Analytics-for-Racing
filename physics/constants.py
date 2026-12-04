"""
FIA 2026 Formula 1 Technical Regulations Constants & Physical Parameters.
References:
- FIA 2026 Technical Regulations (Power Unit & Aerodynamic Regulations)
- Article 5.4.8: Speed-dependent MGU-K Power Taper
- Article 5.4.9: Manual Override Mode
"""

# Physical Constants
AIR_DENSITY_STP = 1.225  # kg/m^3 (sea level, 15°C)
GRAVITY_ACCEL = 9.80665   # m/s^2

# 2026 Vehicle Targets (FIA Draft 2026)
CAR_MIN_MASS = 768.0      # kg (target minimum mass for 2026, down from 798 kg)
DRIVER_MASS = 80.0        # kg included in minimum weight
TIRE_RADIUS = 0.360       # m (approx rolling radius for 18-inch wheels)
DRIVELINE_EFFICIENCY = 0.96  # Mechanical efficiency engine to wheels

# 2026 Internal Combustion Engine (ICE) Parameters
ICE_MAX_POWER_KW = 400.0  # kW (~536 hp)
ICE_MAX_POWER_W = ICE_MAX_POWER_KW * 1000.0
ICE_ENERGY_FLOW_LIMIT_MJ_PER_H = 3000.0  # Fuel energy flow rate limit (MJ/h)

# 2026 MGU-K Electrical Parameters
MGUK_MAX_POWER_KW = 350.0  # kW (~469 hp, up from 120 kW in 2022-2025)
MGUK_MAX_POWER_W = MGUK_MAX_POWER_KW * 1000.0
MGUK_MAX_REGEN_KW = 350.0  # kW (maximum electrical kinetic recovery power under braking)
MGUK_MAX_REGEN_W = MGUK_MAX_REGEN_KW * 1000.0
MGUK_EFFICIENCY_BOOST = 0.95   # Electrical to mechanical efficiency
MGUK_EFFICIENCY_REGEN = 0.92   # Mechanical to electrical recovery efficiency

# 2026 Energy Store (Battery) - FIA Regulations & Notional Pack Architecture
# References: FIA Technical Regulations Article 5.4 (Energy Store)
ES_MIN_MASS_KG = 35.0          # kg (FIA Article 5.4.2 minimum mass for Energy Store)
ES_MASS_KG = 35.0              # kg (model default at FIA minimum mass)
ES_USABLE_CAPACITY_MJ = 4.0   # MJ (FIA Article 5.4.1 usable energy buffer window per lap)
ES_USABLE_CAPACITY_J = ES_USABLE_CAPACITY_MJ * 1.0e6
ES_USABLE_CAPACITY_KWH = ES_USABLE_CAPACITY_MJ / 3.6  # ~1.11 kWh usable delta
ES_MAX_HARVEST_PER_LAP_MJ = 8.5  # MJ/lap (FIA 2026 baseline per-lap MGU-K kinetic recovery cap)

# Pack Topology (Single Source of Truth: 216s1p high-power motorsport pack)
ES_PACK_SERIES = 216
ES_PACK_PARALLEL = 1
ES_CELL_NOMINAL_VOLTAGE = 3.70  # V per cell
ES_CELL_CAPACITY_AH = 4.5       # Ah per cell (e.g. Molicel INR-21700-P45B class)
ES_NOMINAL_CELL_AH = ES_CELL_CAPACITY_AH * ES_PACK_PARALLEL  # 4.5 Ah pack string
ES_NOMINAL_VOLTAGE = ES_PACK_SERIES * ES_CELL_NOMINAL_VOLTAGE  # 799.2 V nominal
ES_TOTAL_CAPACITY_KWH = (ES_NOMINAL_VOLTAGE * ES_NOMINAL_CELL_AH) / 1000.0  # ~3.596 kWh
ES_INTERNAL_RESISTANCE = 0.0035 # Ohms (3.5 mΩ pack DC internal resistance, consistent with teams.py 2.9-3.8 mΩ)
ES_SPECIFIC_HEAT = 900.0       # J/(kg*K) (approximate thermal capacity of Li-ion pack)
INVERTER_EFFICIENCY_PEAK = 0.985 # Peak SiC inverter electrical efficiency

# FIA 2026 Article 5.4.8 Speed-Dependent Power Taper Boundaries (km/h)
TAPER_START_SPEED_KMH = 290.0  # Below 290 km/h, MGU-K can deploy full 350 kW
TAPER_CUTOFF_SPEED_KMH = 355.0 # Tapers linearly from 350 kW @ 290 km/h to 0 kW @ 355 km/h

# FIA 2026 Article 5.4.9 Manual Override Mode Boundaries (km/h)
OVERRIDE_START_SPEED_KMH = 337.0 # Chaser retains full 350 kW boost up to 337 km/h
OVERRIDE_CUTOFF_SPEED_KMH = 355.0 # Tapers from 350 kW @ 337 km/h to 0 kW @ 355 km/h

# Active Aerodynamics Parameters (2026 Z-Mode vs X-Mode)
# Z-Mode: High Downforce Mode (Corners & Braking)
# X-Mode: Low Drag Mode (Straights, active flap reduction)
AERO_Z_MODE_CDA = 1.15         # m^2 (Effective drag area in cornering Z-Mode)
AERO_Z_MODE_CLA = 3.60         # m^2 (Effective downforce area in cornering Z-Mode)

AERO_X_MODE_CDA = 0.94         # m^2 (~20% drag reduction on straights, calibrated to 320-325 km/h terminal speeds)
AERO_X_MODE_CLA = 1.10         # m^2 (Reduced downforce in low drag X-Mode)

# Tire Mechanical Grip Model (longitudinal & lateral coefficients)
TIRE_MU_LATERAL_BASE = 1.70    # Base friction coefficient
TIRE_MU_LONGITUDINAL = 1.75    # Peak longitudinal grip (acceleration & braking)
TIRE_ROLLING_RESISTANCE = 0.015 # Rolling resistance coefficient Crr
