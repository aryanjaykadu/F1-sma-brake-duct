# Re-target: passive SMA cooling control for an electric car

F1 rules ban moving aero parts, and the brake-duct study showed the duct
moves too little air for its louvers to matter for drag. A road EV is the
opposite case. Its front radiator swallows about ten times more air than
the brake duct does, relative to the car's drag, and the battery loop
runs cool enough (25-40 °C) for a low-temperature NiTi alloy. So the same
idea, a spring that opens louvers when it gets warm with no motor, sensor
or wiring, was re-targeted to an EV grille shutter.

The work follows the same order as the F1 project: size it, simulate it,
measure the drag with CFD, then model the device.

**Short version.** The grille shutter (sections 1-4) works, but it is not
new: an SMA-spring grille shutter is already patented. The CFD showed
that most of the cooling drag is made where the hot air **leaves** the
car, not where it enters. So the SMA was moved to the exit (section 5).
The grille stays open, and a flush floor door, opened by the SMA, turns
the hot air rearward.

On the same car at 100 km/h:
* the door gives the drag of a fully shut grille (620 N against 622 N);
* it passes **42 % more cooling air** than an open grille (1.35 against
  0.95 kg/s).

A single door is pushed open by about ten times the force the SMA springs
can give (section 5.6), so the buildable version is a pressure-balanced
cascade of six slats. CFD of the cascade shut, half-open and open puts the
load on its linkage at 3-29 N, against 290-635 N for the door. Open, it gives
**11 % less drag than the baseline and 28 % more cooling air** (650 N,
1.21 kg/s). Shut, it is within 8 N of a shut grille. **Half-open at 20° it
has the drag of a shut grille with 91 % of the open-grille cooling air.** It beats the grille
shutter on every drive cycle (section 5.7).

## 1. Concept and sizing (`ev/ev_concept.py`)

* **Car:** compact EV, 1800 kg, Cd 0.27 with shutters shut, 2.30 m² frontal
  area.
* **Radiator:** 450 x 350 mm low-temperature core, 25 mm deep, loss
  coefficient K = 10.
* **Shutter:** six louvers, 58 mm chord, 80° full opening.
* **Actuator:** five NiTi springs, 1.0 mm wire on a 5 mm coil. Each one
  gives about 19.6 N, which covers the 98 N that the sizing asks for at
  140 km/h.
* **Alloy:** As 35 / Af 40 / Ms 30 / Mf 25 °C. The springs sit in a
  sleeve on the coolant return line, so they follow the coolant
  temperature, not the air.

At 100 km/h the radiator takes about 1 kg/s of air. Its momentum drag
(ṁ V) is roughly 10 % of the car's drag, against 1.1 % for the F1 duct.

![Concept sizing](../ev/EV_Concept_Sizing.png)

## 2. CFD: how much drag does closing the shutters save? (`ev/ev_cad.py`, `ev_mesh.py`, `ev_solve.py`)

**Model:**
* Half car, 4.4 m long, cut on its centre plane.
* A grille opening leads to the radiator, then a duct turns down and
  exits through the floor.
* The radiator is a porous zone with the core's pressure loss.
* The road moves at car speed.
* The closed case seals the first 40 mm of the duct, as if the shutter
  blades were shut.
* Steady k-ω SST.
* 375k cells open, 400k cells closed.
* Each case runs 900 iterations at 100 km/h and 130 km/h.

**Drag accounting:** car drag is the force on every car wall plus the
pressure drop across the radiator core times its area. Both are doubled
for the full car.

| | 100 km/h | 130 km/h |
|---|---|---|
| Drag, shutters open | 727 N | 1233 N |
| Drag, shutters closed | 622 N | 1051 N |
| Saving | **105 N (14.5 %)** | **182 N (14.7 %)** |
| ΔCd | 0.097 | 0.099 |
| Radiator mass flow, open | 0.95 kg/s | 1.22 kg/s |
| Momentum term ṁ V | 26 N | 44 N |
| Saving / ṁ V (κ) | 4.0 | 4.1 |
| Iteration noise (half band) | ±3-6 N | ±4-10 N |

**Checks:**
* The saving grows 1.73 times from 100 to 130 km/h. V² grows 1.69 times,
  so the result scales like a real drag force.
* The noise is under 10 % of the saving, so, unlike the F1 wheel case,
  the difference is clearly resolved.

![Open vs closed drag](../ev/EV_Aero_Open_vs_Closed.png)

**What κ ≈ 4 means.** Closing the shutters saves four times the air
momentum the radiator takes in. The rest is interference:
* The open duct dumps a jet through the floor.
* That jet disturbs the underbody and wake flow.

This CFD body is simple: a box nose, a plain floor exit, and Cd 0.67
against 0.27 for a real car. Its interference is therefore much larger
than on a production car, where engineers shape the cooling exit to
recover pressure. Published production-car cooling drag is usually about
equal to ṁ V or a little less.

**So the system model is run at two settings:**
* κ = 1, a production-car estimate;
* κ = 4.06, this CFD.

The truth for a real car lies between them, nearer the low end.

## 3. Drive-cycle model (`ev/ev_system.py`)

**What it covers:** a lumped battery and coolant loop over four scenarios,
with heat from:
* motor and inverter losses (7 % of drive power);
* the battery's I²R loss;
* a 100 W auxiliary load.

**How the radiator is modelled:**
* Air mass flow uses the CFD flow coefficient (ṁ / ρAV = 0.176 with the
  shutters fully open).
* 8 % of the flow leaks past the shutters when they are shut.
* Cooling drag is part of the road load, so it shows up in battery energy.

**Shutter strategies compared:**
* Always open (no shutter).
* Always closed.
* A motorised thermostat shutter: opens at 38 °C, closes at 32 °C.
* The passive SMA shutter. Its springs follow the coolant through a 40 s
  sleeve lag and use the alloy's hysteresis with return-point memory.

| Scenario | SMA shutter | Coolant max (SMA / always open) | Battery energy saved, κ = 1 | κ = 4.06 |
|---|---|---|---|---|
| City, WLTC-like x2, 25 °C | stays shut | 33.3 / 28.7 °C | 3.4 % (524 Wh/100 km) | 12.5 % |
| Motorway 130 km/h, 30 °C | stays shut | 37.1 / 33.1 °C | 5.4 % (1032 Wh/100 km) | 18.1 % |
| Hot day 130 km/h, 38 °C | opens fully | 41.1 / 41.1 °C | 0 % (correctly gives way to cooling) | 0 % |
| Cold day, WLTC-like x2, 5 °C | stays shut | 13.3 / 8.7 °C | 3.4 % | 12.5 % |

Baseline consumption with the shutters always open is 16.5 kWh/100 km in
the city and 21.4 kWh/100 km on the motorway, which is in the normal
range for a compact EV.

![Motorway, 30 °C](../ev/EV_System_motorway_130_30C.png)

**What it shows:**

* **It does no harm when cooling is needed.** On the 38 °C day the SMA
  shutter opens fully. The coolant peak is the same 41.1 °C as the
  always-open grille, and the time above 40 °C is only 5 s longer
  (286 s against 281 s). Always-closed reaches 48 °C.
* **It beats the motorised thermostat on the motorway.** It saves 5.4 %
  against 4.5 %, and holds the coolant 0.9 °C lower (37.1 against
  38.0 °C). Its 35-40 °C band plus the sleeve lag avoid the on-off
  cycling of a 32/38 °C thermostat.
* **It saves energy without power.** It uses no motor, no wiring and no
  control unit, and keeps working if the 12 V system fails.
* **The realistic gain is 3-5 % of battery energy** at κ = 1. The 12-18 %
  at κ = 4 belongs to the crude CFD body, not to a real car.

Drive cycles are synthetic. "WLTC-like" uses the WLTC class-3 phase
lengths and top speeds, not the official speed trace.

## 4. Shutter module CAD (`ev/ev_shutter_cad.py`)

| Part | Detail |
|---|---|
| Frame | Glass-filled PA66, 490 x 390 x 40 mm, opening 450 x 350 mm to match the core |
| Louvers x6 | 58 mm chord, 448 mm span, 3 mm thick, Ø6 mm pivot pins at a 58.3 mm pitch; each has a 15 mm crank and a Ø4 mm crank pin |
| Yoke bar | Aluminium, with six slots (scotch yoke): the bar moves straight up 15 sin θ, 14.8 mm at 80° |
| SMA pack | Five NiTi springs inside a clear coolant sleeve with two hose spigots, hung from the sleeve cap and pulling the bar up |
| Bias spring | Steel tension spring under the bar, pulling the louvers shut |
| Brackets | Anodised actuator bracket and bias-spring anchor |

**How it moves:**
* **Warm coolant:** the springs shorten from 76 to 61 mm. The bar lifts and
  turns all six louvers open together.
* **Cooling down:** the bias spring stretches them back.

**Spring strain:** the shear strain at full stroke is about 1.2 %. This is
well inside the range NiTi can repeat for many cycles.

**Checks:** the model was assembled shut (0°) and fully open (80°), and
interference detection found zero clashes in both poses.

The first build attempt did find a clash, and it was a real one. Three
pivot bores and three yoke slots had not been cut, because cutting several
tools in one operation silently skips some of them. Each feature is now
cut on its own.

![Shutter closed and open](../ev/EV_Shutter_Closed_vs_Open.png)

## 5. The new idea: an SMA valve at the radiator exit

### 5.1 Why the exit

The grille-shutter CFD (section 2) showed that closing the shutters
saves about four times the momentum of the air the radiator takes in.
The extra drag is not made at the grille. It is made where the warm air
is dumped straight down through the floor, which disturbs the flow
under the car.

So the target became the exit: let the air in, and control how it leaves.

### 5.2 Prior art (checked before building)

* **SMA grille shutters already exist.**
  * GM patented an SMA-actuated louver system (US 7,866,737 B2).
  * GM also patented a shutter driven by an SMA spring with a bias spring
    (US 11,458,808 B2), the same layout as the module in section 4.
  * Motorised grille shutters are on production cars.
* **The outlet side is covered only by:**
  * an old non-SMA design with one-way flap valves in a radiator outlet
    duct (GB 2,174,652 A);
  * SMA ramps that vary aircraft cooling inlets.
* **No passive, coolant-driven SMA valve at a car radiator's air exit was
  found.** This was a web and patent search, not a professional freedom-to-
  operate search.

### 5.3 The device (`ev/ev_exit_valve_cad.py`)

![Exit valve section](../ev/EV_Exit_Valve_Section.png)

* **The chute:** behind the radiator, the air leaves through a chute angled
  40° rearward.
* **The door, shut:** a 234 x 446 mm door, hinged on its rear edge, lies
  flush with the floor and seals the chute.
* **The door, open:** when the coolant warms, three NiTi springs in a
  coolant sleeve pull a 20 mm crank on the hinge 12.9 mm rearward. The door
  swings up 40° and lies against the rear wall of the chute. **The door
  itself becomes the turning wall.** It never sticks out into the flow
  under the car, in either position.
* **Closing:** a steel bias spring pulls it shut when the coolant cools.
* **Springs:** 71 mm long shut, 58 mm open.
* **Clash check:** zero interferences shut and open.

![Exit valve shut and open](../ev/EV_Exit_Valve_Shut_vs_Open.png)

### 5.4 CFD (same half car, mesh and settings as section 2)

| Configuration | Drag, 100 km/h | Drag, 130 km/h | Radiator air, 100 km/h |
|---|---|---|---|
| Grille open, air dumped straight down (baseline) | 727 N | 1233 N | 0.95 kg/s |
| Grille shutter shut | 622 N | 1051 N | 0.01 kg/s |
| **Exit valve open, air turned 40° rearward** | **620 N** | **1041 N** | **1.35 kg/s** |
| Exit valve shut | taken as 622 N | taken as 1051 N | 0 |

**What it shows:**
* With the exit valve open the car has the drag of a shut grille, 14.8 %
  less than the baseline at 100 km/h and 15.6 % less at 130 km/h.
* It still passes 42 % more air through the radiator than the open grille.
  The rearward exit sits in low pressure under the floor and pulls air
  through the core instead of fighting the underbody flow.
* Iteration noise is ±5 N at 100 km/h and ±8 N at 130 km/h, small next to
  the 108 N and 192 N differences.

![Exit valve CFD](../ev/EV_Exit_Valve_CFD.png)

**The shut case is an assumption, not a CFD result.** The sealed duct did
not give a usable steady solution in three tries:
* Two runs diverged near iteration 300.
* A third, stopped at 260, still had an unsettled pressure field: 124 Pa
  ahead of the core with no flow, where about 470 Pa is expected.

A sealed duct carries no air, so the shut valve is taken as equal to the
shut grille. The failed runs are kept in `ev/cfd/diverged/`.

### 5.5 Drive-cycle result

The exit valve was added to the drive-cycle model as a fifth strategy:
* the same SMA springs and coolant sleeve;
* the grille always open;
* radiator flow and drag taken directly from the CFD above, scaled with the
  same κ as the other strategies.

| Scenario | Grille shutter (SMA) | Exit valve (SMA) |
|---|---|---|
| City 25 °C, κ = 1 | 3.4 % battery energy saved | 3.7 % |
| Motorway 130 km/h 30 °C, κ = 1 | 5.4 % | 6.2 % |
| Hot day 38 °C, κ = 1 | 0.1 %; coolant above 40 °C for 286 s | **6.5 % saved and cooler: 21 s above 40 °C, peak 40.5 °C against 41.1 °C** |
| Motorway, κ = 4.06 (this CFD body) | 18.1 % | 21.3 % |

**The hot day is where the two designs split.**
* A grille shutter must stay fully open when cooling is needed, so it pays
  the full cooling drag.
* The exit valve opens and gets more air at shut-grille drag. On this car
  it improves cooling and energy use at the same time, with no motor,
  sensor or wiring.

**Honest scale.** The baseline here dumps the air straight down, which is
crude. A production car's exit is already shaped better, so its gain will
be smaller than on this body. The result that carries over is the
comparison on the same car: controlling the exit beat controlling the inlet
on drag, on cooling air, and on the hot day.

### 5.6 Door load: the open problem, and the fix (`ev/ev_exit_door_load.py`)

**The problem.** With the door shut at speed, the sealed chute sits near
stagnation pressure while the floor outside is at suction, so the door is
pushed **open**. Taking the outside pressure coefficient as 0 to -0.3:

| | 100 km/h | 130 km/h |
|---|---|---|
| Pressure across the door | 470-610 Pa | 800-1040 Pa |
| Moment about the rear hinge | 5.8-7.5 N·m | 9.8-12.7 N·m |
| Force needed at the 20 mm crank | 290-375 N | 490-635 N |
| Three SMA springs | 59 N | 59 N |

The single hinged door, as drawn, cannot be held shut by a bias spring at
speed, and it is about ten times beyond what the SMA pack can move. The
CAD shows the geometry and the kinematics. The actuator force does not
close.

**The fix: a pressure-balanced cascade.**
* Replace the one door with six 39 mm slats, each pivoting at its
  mid-chord.
* A uniform pressure then gives no moment, and only the chordwise pressure
  gradient is left. Taking that as 20 % of the pressure difference, the
  crank load is 1.6-3.5 N. The CFD in section 5.7 later put it at 3-12 N.
* That is well inside the SMA springs' force, so the same springs work,
  with margin for friction and icing.
* Open at 40°, the slats act as turning vanes and send the jet rearward,
  as the chute does. Each slat's rear half dips about 12 mm below the floor.

### 5.7 The cascade, built and simulated (`ev/ev_exit_cascade_cad.py`)

**CAD.** The cascade reuses the door's chute and floor panel, with the
panel re-drilled for six pivots.
* Each slat has a 15 mm crank on one end. One link bar joins all six
  cranks, so they move together as a parallel linkage.
* Two SMA springs in the coolant sleeve pull the bar rearward to open the
  slats. A steel bias spring pulls it forward to shut them.
* Bar travel is 9.6 mm. The SMA springs go from 70 to 60.4 mm, the bias
  spring from 34 to 43.6 mm.
* 15 components. Interference detection finds **zero clashes** shut and
  open.

![Cascade section](../ev/EV_Exit_Cascade_Section.png)
![Cascade shut and open](../ev/EV_Exit_Cascade_Shut_vs_Open.png)

**CFD, open and shut.** The same half car. Open: the six slats at 40°,
meshed at 3 mm. Shut: the slats lie flat, recessed 2 mm into the opening,
with 3 mm gaps between them and at the chute walls, meshed at 1.5 mm
(880 000 cells). The first shut run diverged on 1 mm slivers in the
geometry; the gaps were widened to 3 mm, and the solve was started
first-order for 250 iterations before switching to second order.

| Configuration | Drag, 100 km/h | Drag, 130 km/h | Radiator air, 100 km/h |
|---|---|---|---|
| Grille open (baseline) | 727 N | 1233 N | 0.95 kg/s |
| Single door open | 620 N | 1041 N | 1.35 kg/s |
| **Cascade open** | **650 N (-10.7 %)** | **1091 N (-11.6 %)** | **1.21 kg/s** |
| **Cascade shut, 3 mm gaps** | **630 N (-13.4 %)** | **1060 N (-14.0 %)** | **0.29 kg/s** |
| Grille shutter shut | 622 N | 1051 N | 0.01 kg/s |

* Open, the slats block part of the chute. About a quarter of the cooling
  drag comes back (r = 0.24, against -0.04 for the clean door), and the air
  through the core drops from 1.35 to 1.21 kg/s.
* Shut, the cascade is 8-9 N above a shut grille (r = 0.06). That is inside
  the iteration noise of this case (±11 N at 100 km/h, ±19 N at 130 km/h),
  so the shut cascade is as good as a shut grille on drag.
* The 3 mm gaps leak: 0.29 kg/s, about 30 % of the open-grille flow, still
  passes the core with the valve shut. A real seal would leak less.

**Load on the linkage, from the CFD** (`ev/ev_slat_moments.py`). The
pressure and shear moment on each slat about its pivot, summed over the six
slats and divided by the 15 mm crank:

| | 100 km/h | 130 km/h |
|---|---|---|
| Shut: holds the slats shut | 7.2 N | 11.5 N |
| Open: pushes the slats open | 3.4 N | 6.1 N |
| Single door (section 5.6), for comparison | 290-375 N | 490-635 N |

* The shut load is two to four times the 20 % estimate, but it is still
  only 7-12 N against the two-spring pack's 39 N. Half-open the load is
  higher (17-29 N, see the 20° results below), and that sets the spring
  sizing.
* Shut, the air holds the valve closed, so a stop on the link bar takes the
  load and the valve does not creep open at speed. Open, it holds the valve
  open, so the bias spring must give at least 6 N to shut it.
* The rear slat carries 57-62 % of the shut moment. It is trimmed to clear
  the slanted chute wall, so its blade runs 819.5-846.9 mm while its pivot
  sits on the pitch at 837.5 mm, 4.3 mm behind its mid-chord.

**Centred rear pivot** (`ev/ev_pivot_shift.py`). Moving a pivot needs no new
flow solution: about the new point the moment is the old moment plus the
pivot shift times the slat's vertical force. With the rear pivot at the
trimmed blade's centre (833.2 mm):

| Bar load | 100 km/h | 130 km/h |
|---|---|---|
| Shut, pivot on the pitch | 7.2 N | 11.5 N |
| **Shut, rear pivot centred** | **3.6 N** | **5.3 N** |
| Open, rear pivot centred (estimate) | 2.7 N | 4.8 N |

* Centring the rear pivot halves the shut load, and the rear slat's share
  falls to 13-18 %. The air still holds the shut valve closed.
* The open figure applies the same shift to the solved open slats, so it is
  an estimate: the open rear blade would also move 4.3 mm.

**Part-open, 20°** (`CASE=Cascade20`, same mesh settings, 900 iterations). The slats were set halfway, at
20°, and solved at both speeds:

| Valve state | Drag, 100 km/h | Radiator air, 100 km/h | Drag, 130 km/h | Radiator air, 130 km/h |
|---|---|---|---|---|
| Open grille, plain exit (baseline) | 727 N | 0.95 kg/s | 1233 N | 1.22 kg/s |
| Grille shut | 622 N | 0.01 kg/s | 1051 N | 0.02 kg/s |
| Cascade shut | 630 N | 0.29 kg/s | 1060 N | 0.38 kg/s |
| **Cascade 20°** | **624 N** | **0.87 kg/s** | **1053 N** | **1.13 kg/s** |
| Cascade 40° | 650 N | 1.21 kg/s | 1091 N | 1.59 kg/s |

The noise band over the last 200 iterations is ±8 N at 100 km/h and ±14 N at 130 km/h.

* **Half-open is the cruising sweet spot.** At 20° the drag equals a shut grille, within the noise. Yet
  91-93 % of the open-grille cooling air still passes the radiator, about 0.6 kg/s more than the shut
  cascade. On a mild motorway day the car can cool with no drag penalty at all.
* **The linkage load peaks part-open.** At 20° the air pushes the slats shut with 17 N at 100 km/h and
  29 N at 130 km/h (bar force; the rear slat no longer dominates). That is more than when fully shut
  (7-12 N), while fully open the air pushes them open (3-6 N).
  * The SMA pack has to lift the valve through this hump. With two springs (39 N) less the bias spring,
    there is little margin at 130 km/h. Above that the valve would tend to close itself. That is safe for
    drag, but the cooling falls back to the shut leakage.
  * A third spring in the pack, or moving all six pivots about 1 mm forward, helps. The pivot move is
    estimated from the solved forces, with no new CFD: it lowers the 20° load to about 13 N at 100 km/h,
    and the shut valve is still held closed, by about 2 N.

**Drive cycle** (κ = 1, battery energy saved against an always-open grille;
the cascade now uses its own shut CFD):

| Scenario | Grille shutter | Single door | Cascade |
|---|---|---|---|
| City 25 °C | 3.4 % | 3.7 % | 3.5 % |
| Motorway 130 km/h 30 °C | 5.4 % | 6.2 % | 5.8 % |
| Hot day 38 °C | 0.1 %, 286 s above 40 °C | 6.5 %, 21 s | **4.8 %, 26 s** |

The cascade beats the grille shutter in every scenario. In normal driving
it is shut and loses a little to the door through its leaking gaps. On the
hot day it is open and pays its extra drag, but it is still far ahead of
the grille shutter, on both energy and cooling. At κ = 4.06 the motorway
figures are 18.1 % for the shutter, 21.3 % for the door and 19.9 % for the
cascade; the hot-day figures are 0.1 %, 22.0 % and 16.3 %.

**Trade.** The door is the better flow device but cannot be actuated at
speed. The cascade gives up about a quarter of the door's open-valve drag gain and
in return needs only a few newtons from the same springs. That makes it
the version to build.

## 6. Staged alloys (tested, rejected)

**The idea:** give each louver pair its own alloy grade, with switching
temperatures 4 °C apart (As 31 / 35 / 39 °C), so the shutter opens in steps.

**The result:** it was worse than a single grade.
* **Motorway:** the early pair opens at 31 °C, so the saving falls from
  5.4 % to 4.5 %.
* **Hot day:** the late pair never fully opens, so the time above 40 °C
  rises from 286 s to 1324 s.

One grade, with its natural 5 °C hysteresis and the sleeve lag, already
gives smooth control.

## 7. Limits

* **The CFD car is crude:** a box nose, a plain floor exit, Cd 0.67. The
  absolute drag and the size of the interference (κ ≈ 4) do not carry over
  to a production car, but the open-against-closed method does.
* **The thermal model is lumped,** and its heat loads are estimates.
* **The cycles are synthetic.**
* **The alloy temperatures are a design target:** As 35 / Af 40 °C needs a
  Ni-rich NiTi or a NiTiCu grade that must be sourced and characterised.
* **Unmodelled real-world issues:** the sleeve lag, the spring fatigue
  life, and the seal on the coolant sleeve all need bench testing.
* **The single door's shut case is assumed,** not solved (section 5.4).
  The cascade's shut case is solved, with 3 mm leakage gaps; a tighter seal
  is not modelled.
* **The single exit door cannot be actuated at speed** (section 5.6). The
  cascade is solved shut, at 20° and at 40°. Other angles, the transient
  while it moves, and the friction and icing loads on the linkage are not
  computed.
