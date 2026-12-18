Methodology, assumptions, and full numbers behind the 2026 24-Circuit Energy Trap Index:

1. Model vs. data separation
- Observed inputs: cached 2026 OpenF1 qualifying session air density on 13 of 24 circuits; calibrated altitude/standard-atmosphere air density on the remaining 11 circuits.
- Assumed baseline inputs: 50 kg fuel load (mid-race standardization across all 24 tracks), 4.00 MJ starting usable battery energy (full FIA Article 5.4.1 window), and FIA Article 5.4.8 linear speed taper from 350 kW at 290 km/h to 0 kW at 355 km/h (published sources vary slightly on the zero-point between 345 and 355 km/h).
- Model outputs: unconstrained electrical demand, pure braking regen harvested (350 kW MGU-K cap, no straightaway downcharging), naive depletion distance, and the Lusail break-even power cap sweep (70 to 350 kW in 17 steps).

2. Top 5 harvesting traps (lowest braking-regen coverage)
- Qatar (Lusail): 13.7% (1.44 MJ regen / 10.49 MJ demand), empty at 51.1% lap
- Baku: 13.8% (1.64 / 11.83 MJ), empty at 41.0% lap
- Melbourne: 14.7% (1.59 / 10.80 MJ), empty at 27.8% lap
- Spa: 15.0% (2.57 / 17.16 MJ), empty at 14.5% lap (+5.33 s naive penalty)
- Monza: 15.6% (2.08 / 13.40 MJ), empty at 34.6% lap

3. Top 3 regen-rich circuits
- Mexico City: 30.9% (1.95 / 6.29 MJ)
- Monaco: 25.7% (2.35 / 9.17 MJ)
- Austin (COTA): 23.0% (2.06 / 8.97 MJ)

Full reproducible simulation and plotting code lives in render/season_2026_energy_index.py and render/editorial_style.py.
