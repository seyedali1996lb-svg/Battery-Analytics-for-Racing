In my simulation of Lap 57 in Abu Dhabi, using 2026 Overtake Mode on one straight left the battery at 0.00 MJ before the braking zone.

Overtake Mode replaced DRS in 2026: get within 1.0 s and you get a push-to-pass. Unlike old DRS, though, it is paid for in electrical energy.

Under the 2026 rules, standard MGU-K output tapers from 350 kW at 290 km/h to zero at 355 km/h (the curve implemented in my model). Overtake Mode holds the full 350 kW up to 337 km/h, which pushes electrical draw into the highest-drag part of the straight. It also allows up to 0.5 MJ of additional harvesting that lap.

I modelled the Turn 7–9 straight at Yas Marina, using Max Verstappen's chase of Oscar Piastri as the example. Verstappen entered Lap 57 0.93 s behind in OpenF1 intervals, and OpenF1 car data shows a 347 km/h peak (partly slipstream-aided), above the 337.2 km/h the standard taper reaches in my model. Compared with that taper, Overtake Mode gave +10.6 km/h (347.8 vs 337.2 km/h) and 0.253 s on the straight. It cost an extra 0.39 MJ from the pack, which hit 0.00 MJ at 1,004 m, about 184 m before Turn 9 braking. Once the pack emptied, the car lost 10.1 km/h to drag (347.8 down to 337.7 km/h) before braking, erasing most of the peak speed edge by the corner. After regeneration at Turn 9, it ended on 0.61 MJ instead of 1.00 MJ.

What one straight can't tell me is whether that costs the car anything later in the lap. That depends on how teams budget that extra harvesting allowance across the rest of the circuit. The next thing I want to model is whether teams burn to zero on the first attack or hold a reserve against the counter-pass.

Simulation output, not team telemetry. Inputs: OpenF1 #11436 conditions, assumed 7 kg fuel, 3.60 MJ at Turn 6-7 exit.

#Formula1 #F12026 #Powertrain #BatteryTech