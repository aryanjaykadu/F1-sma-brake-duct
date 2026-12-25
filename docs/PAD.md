# Self-compensating brake pad: SMA pins that follow the coned disc

**The short version.** In a hard stop a ventilated disc cones: its friction
faces tilt by up to about 0.16 mm across the pad. A normal pad cannot follow,
so it lifts off part of its face and loads the rest up to 2.9 times the mean
pressure. That gives hot bands, tapered pad wear and judder.

This pad has 25 NiTi pins under its backing plate, each on a small stack of
disc springs. Ordinary cold brake applications keep the pins squashed flat. As
the pad warms they recover 3 % of their length, and more NiTi sits at the edge
where the pad must follow the disc, so the pad tilts with the disc. The disc
springs let the pad float on light stops and add a little compliance on hard
ones.

The design was chosen by running every candidate through the same 18 brake
applications in ANSYS: a cold stop, ten hard stops, light stops through the
cool-down and two medium stops. The plain pad reaches 4.36 times the mean
pressure. The chosen pad (0.05 mm pin stroke on disc springs that go flat at
8 MPa after 0.3 mm) stays at or below 1.27 in every state, with about 0.15 mm
of extra piston travel. At the same extra travel the best pad without SMA,
disc springs plus a 0.04 mm ground taper, reaches 1.34 (section 7a).

There is no sensor, no power and no moving part beyond the pins and springs.
The pins cannot help the first stops from cold, the springs have a finite
fatigue life, and none of it is built yet (section 9).

## 1. The problem: coning

A ventilated disc is a hot friction ring held by a cooler hat. When the ring
heats it grows, the hat holds its inner edge back, and the friction faces turn
into shallow cones. During a stop the friction surfaces also run hotter than
the core and the outer edge hotter than the inner.

The pad sits in a piston or caliper finger that stays square to the caliper,
so it cannot tilt with the disc. Pads and discs are designed around this with
**fixed** geometry:
* a tapered disc plate ([US20170292575A1](https://patents.google.com/patent/US20170292575A1/en));
* a pad whose outline is wider at the leading edge, with the piston placed to
  suit ([US5284227A](https://patents.google.com/patent/US5284227)). This
  addresses uneven wear along the pad, not coning;
* groove patterns on the rotor ([US8146719](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8146719)).

A fixed correction is right at one temperature only. Coning is zero on a cold
disc and grows with every degree.

**Prior-art search.** The search covered pad and rotor patents. It found SMA
used for brake ducts and shields, for pad retraction (GM
[US8720652B2](https://patents.google.com/patent/US8720652)) and as a damping
plate ([EP1767804B1](https://patents.google.com/patent/EP1767804B1)). A bimetal
plate is used in a brake, but only against corrosion
([US10914352](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10914352)).
Pads on disc springs exist, for example on high-speed trains and in
US11536329B2, but with fixed springs only. None makes a pad follow disc coning
with temperature.

This was not the first idea. A disc with vanes that adjust with temperature was
checked first and dropped: temperature-controlled disc air inlets, including a
passive bimetal one, are already patented
([CN107208722B](https://patents.google.com/patent/CN107208722B/en),
[US3366203A](https://patents.google.com/patent/US3366203), DE19839504A1).

## 2. How far the disc cones (`pad/pad_coning.py`, ANSYS Mechanical APDL)

**Model.** Axisymmetric (PLANE183) 330 mm ventilated front disc, the size used
on GT and track cars:
* two 9 mm cheeks on r 110-165 mm;
* a 10 mm vane layer, modelled as iron with 30 % of its stiffness (the vanes
  fill about 30 % of the circumference);
* a 6 mm hat wall joined to the inboard cheek along its full depth (z 19-66
  mm), and a flange clamped on the bolt circle.

**Temperatures.** Two fields, each at three surface temperatures:
* **During a stop:** surfaces at T, the outer edge 15 % hotter than the inner,
  falling to 0.7 T at the vane side of each cheek; vanes at 0.6 T; hat falling
  from 0.6 T to 0.2 T.
* **After a stop:** rings soaked to a uniform T.

| Tilt across the pad (r 110-165) | 150 °C | 300 °C | 500 °C |
|---|---|---|---|
| Outboard face, during a stop | 0.047 mm | 0.094 mm | **0.157 mm** |
| Inboard face, during a stop | 0.040 mm | 0.079 mm | **0.132 mm** |
| Either face, after a stop (soaked) | 0.040 mm | 0.080 mm | 0.133 mm |

The faces stay almost straight: the bow is at most 17 µm. Coning is a tilt.
At 300 °C it is 3.5 times the pad's own compression under load (27 µm at
4 MPa), and at 500 °C nearly 6 times.

The two faces tilt the same way in space, so they tilt **opposite ways
relative to their pads**:
* the outboard pad loses its inner edge;
* the inboard pad loses its outer edge.

**Correction.** An earlier version of this model joined the hat wall to the
cheek at a single node, so the joint acted as a hinge. That gave about a third
to two thirds of the tilt above (0.102 / 0.077 mm during a stop and 0.047 mm
soaked at 500 °C), and made the soaked disc look much flatter than the braked
one. With the joint along the full wall depth the soaked tilt is about 85 % of
the braking tilt. Every result below uses the corrected disc.
`CONING_HAT_Z0=28` reproduces the hinged version (`pad/out/coning_hinged.json`).

![Coning](../pad/Coning.png)

### 2a. Checking the disc model (`pad/pad_coning_validate.py`, `pad/coning_analytic.py`)

| Check | What it tests | Result |
|---|---|---|
| V1 | Free annular plate with a linear temperature gradient through its thickness, against the exact solution | Tilt −1.7 % (0.3185 vs 0.3241 mm), radial growth −0.2 % |
| V2 | The hat wall alone as a long cylinder with a radial edge load, against Timoshenko's shell solution | Edge deflection +0.9 %, slope +3.3 %, RMS error 0.4 % of the edge value over 60 mm |
| V3 | The whole disc against a simple shell + plate + ring hand model | The FE tilt is 0.64-0.86 of the hand model's |
| V4 | Mesh size 2, 1 and 0.5 mm | Soaked tilt within 0.1 %; braking tilt within 3 % |

V2 first showed a 29 % error. The test cylinder had no temperature applied, so
MAPDL solved it 20 K below its reference temperature and it shrank by a uniform
0.024 mm. Setting it to the reference temperature removed the error; the disc
cases set a temperature at every node and were never affected. V3 compares
against a hand model that treats the hat, cheeks and vane ring as separate
pieces joined at points, so it is expected to be stiffer in some places and
softer in others; it is a plausibility check, not a validation.

## 3. The device (`pad/pad_cad.py`, SOLIDWORKS)

![How it works](../pad/Pad_Section.png)

**Layout, outboard pad, from the disc outwards:**

| Part | Detail |
|---|---|
| Friction block | 10 mm, r 110-165, 52°, 7 mm radial slot |
| Steel backing plate | 5.5 mm |
| Carrier plate | Stainless, 6.88 mm, 25 holes, each with a counterbore for its disc springs. The hard stop for the cold pad |
| 25 pin stacks | 5 radial rows by 5 columns. Each is a NiTi pin under a steel spacer, 3.5 mm together |
| 25 disc-spring stacks | Under each pin stack: four discs, 9.0 × 4.6 × 0.77 mm with 0.15 mm free cone height, as two nested pairs in series |

**The pins.** The NiTi length falls across the radius: 1.49, 1.18, 0.83,
0.49 and 0.18 mm from the inner row to the outer row. At 3 % recovery, the
stroke is 0.045, 0.036, 0.025, 0.015 and 0.006 mm, a straight line across the
pad reaching 0.05 mm at its inner edge, the same shape as the coning. The outer
row is almost a wafer and could be a plain steel spacer.

**Cold.** The pins are deformed martensite. Each brake application squashes
them until the backing plate lands on the carrier, so the pad is flat on a flat
disc.

**Hot.** The pins warm with the backing plate (section 6), recover their
length and lift the plate off the carrier at its inner edge, against the clamp
load, so the pad tilts with the disc.

**Inboard pad.** The mirror image, with the longest pins at the outer row.

**Assembly** (`pad/cad_v4`, `SPRINGS=1 SPRING_SET=stack4 TAPER=0
PIN_STROKE=0.05 OUT_DIR=cad_v4 python pad/pad_cad.py`): 155 components,
including a piston and a disc segment for context. Interference detection
finds **no clashes**. A cut-away (`pad/pad_cutaway.py`) hides the carrier to
show the springs under each pin stack.

**NiTi needed:** about 1 g per pad.

**Pin stress.** A hard stop (4 MPa over 6860 mm² of pad, 27.5 kN) puts
155 MPa on the 25 Ø3 mm pins. That is above the stress needed to squash cold
NiTi, so a hard cold application resets them. It is also well below what hot
NiTi can push against.

![Pad assembly, cut-away](../pad/cad_v4/Pad_Assembly_cutaway_trimetric.png)

## 4. Contact pressure (`pad/pad_contact.py`, ANSYS Mechanical APDL)

**Model.** A 2D plane-strain section through the pad along its radius:
* friction material, E 1.5 GPa (typical pad compressibility);
* steel backing plate;
* the pin layer, with its recovered thickness growing linearly to the thick
  edge;
* optionally the disc springs, as a 1 mm soft layer with a contact stop that
  closes after the spring travel;
* frictionless contact (CONTA172/TARGE169) against the coned disc face from
  section 2, as a rigid line;
* a rigid piston square to the caliper, driven to the target mean pad
  pressure. The piston travel is found by a bracketed search (secant,
  false position and bisection), so every state lands on its clamp force.

This section first compares three early pads without springs, with the pin
temperature taken as 20 + 0.35 (T_disc − 20) °C:

| Pad | NiTi | Stroke at the thick edge (outboard / inboard) |
|---|---|---|
| Plain | none | 0 |
| Single grade | As 90 / Af 120 °C: full stroke from a disc surface of about 300 °C | 0.085 / 0.071 mm |
| Graded | Functionally graded pins, transformation temperature varying along each pin from 30 to 190 °C | 0.105 / 0.088 mm |

The strokes were sized on the earlier, hinged disc model (0.102 mm at 500 °C),
so on the corrected disc they undercorrect when hot.

**Results** at 4 MPa. Peak / mean pressure, with the share of the pad face
touching the disc where it is below 100 %:

| Disc surface | Plain, out / in | Single, out / in | Graded, out / in |
|---|---|---|---|
| 20 °C | 1.04 / 1.04 | 1.05 / 1.05 | 1.05 / 1.05 |
| 150 °C | 1.73 (93 %) / 1.64 (98 %) | 1.72 / 1.63 | **1.38 / 1.33** |
| 300 °C | 2.34 (71 %) / 2.23 (77 %) | **1.28 / 1.25** | 1.58 (95 %) / 1.52 (99 %) |
| 500 °C | 2.91 (55 %) / 2.81 (59 %) | 2.05 (80 %) / 1.98 (87 %) | **1.82 (87 %) / 1.75 (92 %)** |

**Wear.** The radial wear taper is the outer-minus-inner wear rate over the
mean, with wear taken as pressure times sliding speed. At 300-500 °C it is
1.9-2.9 in size for the plain pad and 0.8-1.6 for the graded pad. A cold pad
gives 0.32 from sliding speed alone.

![Pressure profiles](../pad/Pad_Pressure.png)
![Summary](../pad/Pad_Summary.png)

**What it shows:**
* The plain pad loses almost half its contact at 500 °C. The rest carries it
  at up to 11.6 MPa.
* Pins help whenever their stroke is near the disc tilt, and stop helping as
  soon as the stroke is too small or too large. The single grade is best at
  300 °C, where its stroke fits; the graded pins are best at 150 and 500 °C.
* On the corrected disc no fixed choice of stroke fits from 150 to 500 °C.
  Sections 6 and 7 show the pins also lag the disc, which is why the final
  design adds disc springs.

## 5. 3D check (`pad/pad_contact3d.py`, ANSYS Mechanical APDL)

The 2D section pushes the pad down evenly across its whole radius. A real pad is a 52° sector pushed by
pistons that cover only part of it, so the 2D result was checked in 3D for the plain and graded pads of
section 4.

**Model.**
* **Pad:** the 52° sector, with friction material, backing plate and pin layer, meshed with 2 mm SOLID185
  bricks (28 249 nodes).
* **Pistons:** two rigid Ø42 mm pistons at r 137.5 mm, ±12° (a four-piston caliper), square to the caliper and
  driven down to 4 MPa mean (27.5 kN).
* **Disc:** the coned face from section 2, swept round the axle as a rigid cone, with frictionless contact
  (CONTA174/TARGE170).
* **Pins:** the pin temperature follows the same assumed relation as section 4, so this checks the geometry,
  not the timing.

| Peak / mean pressure (share of face touching) | Disc 20 °C | 300 °C | 500 °C |
|---|---|---|---|
| Plain, outboard | 1.13 | 2.17 (79 %) | 2.68 (62 %) |
| Plain, inboard | 1.13 | 2.22 (83 %) | 2.86 (63 %) |
| Graded pins, outboard | 1.23 | 1.55 (99 %) | 1.73 (91 %) |
| Graded pins, inboard | 1.23 | 1.57 (99 %) | 1.79 (94 %) |

![3D contact](../pad/Pad_Contact3D.png)

**What it shows:**
* **The 2D trends hold in 3D.** The plain pad loses over a third of its face at 500 °C and peaks at
  2.7-2.9 times the mean; the 2D model gives 2.8-2.9. The graded pads peak at 1.55-1.79 in 3D against
  1.52-1.82 in 2D.
* **The radial wear taper roughly halves** with graded pins at 300-500 °C (outboard 2.15 → 1.07 and
  2.70 → 1.39).
* **Two pistons are not a problem here.** The cold plain pad peaks at only 1.13 times the mean. The 5.5 mm
  backing plate spreads the piston load well.
* **The pin layer costs a little cold.** The NiTi is softer than steel, so the graded pad peaks at 1.23
  against 1.13 for a plain pad on a cold disc.

The 3D model has no spring layer, so it checks the 2D model rather than the final design.

## 6. How hot the pins really get (`pad/pad_thermal.py`, `pad/pad_duty.py`, ANSYS transient)

Sections 3 and 4 assumed the backing plate runs at 20 + 0.35 (T_disc − 20) °C. This model checks that.

**Model.** A transient through the thickness of the disc and the pad, solved together:
* **Disc:** a 9 mm iron cheek with the vanes, frictional heat into its face, cooled on both sides.
* **Pad:** 10 mm friction material, steel backing plate, carrier with the pins, and a steel piston cooled by the
  caliper.
* **Coupling:** a contact conductance links the pad face to the disc face, high while clamped and low between
  stops. The pad covers 52° of the ring, so it draws heat from the right share of the disc.

**Duty.** Ten hard stops from 130 to 50 km/h at 0.9 g, 45 s apart, then 5 minutes of driving with no braking.
The car is 1600 kg with 70 % of the braking at the front.

| Stop | Disc face, peak | Pins at that moment | Assumed in sections 3-4 |
|---|---|---|---|
| 1 | 166 °C | 30 °C | 71 °C |
| 3 | 297 °C | 44 °C | 117 °C |
| 5 | 344 °C | 65 °C | 133 °C |
| 10 | 424 °C | 113 °C | 161 °C |
| About 3 min after the last stop | 190 °C | 122 °C | 79 °C |

![Pad temperatures](../pad/Pad_Thermal.png)

**What it shows.** The friction material is a good insulator: heat takes about 2-3 minutes to reach the
pins (10 mm at about 6 × 10⁻⁷ m²/s). So the pins follow the **average** disc temperature over the last few
minutes, not the temperature of the stop in progress. This brings two problems:
* the first hard stops from cold get little or no correction;
* after a hot run the pins stay hot while the disc cools, so the pad stays tilted for a few minutes.

**Effect on contact pressure.** The contact model (section 4) was rerun at each stop's real disc and pin
temperatures, on the outboard pad, with no springs:

| State (outboard pad, 4 MPa) | Disc tilt | Plain | Graded as designed (As 30 / Af 190 °C, 0.105 mm) | Retuned (As 30 / Af 80 °C, 0.08 mm) |
|---|---|---|---|---|
| Stop 1 | 0.052 mm | 1.81 (90 % touching) | 1.79 | 1.78 |
| Stop 3 | 0.094 mm | 2.34 (71 %) | 2.21 | 2.05 (80 %) |
| Stop 5 | 0.108 mm | 2.48 (66 %) | 2.21 | 1.79 (89 %) |
| Stop 7 | 0.121 mm | 2.60 (63 %) | 2.19 | 1.64 (93 %) |
| Stop 10 | 0.134 mm | 2.72 (59 %) | 2.12 | 1.81 (88 %) |
| About 3 min after the run | 0.050 mm | 1.78 (92 %) | 1.17 | 1.47 |
| About 5.5 min after the run | 0.030 mm | 1.46 | 1.30 | 1.79 (94 %) |

![Pad through a run of stops](../pad/Pad_Duty.png)

**What it shows:**
* **Graded pins as designed** never reach full stroke at the real pin temperatures. They remove only about a
  fifth to a third of the plain pad's excess peak pressure in the hard stops.
* **Retuned pins** (transformation 30-80 °C) work better once the pad has warmed, 1.64-1.81 against
  2.48-2.72 from the fifth stop on, but 0.08 mm of stroke is less than the hot disc's tilt, so the pad never
  regains full contact. They do little for the first stops from cold.
* **Retuned pins overcorrect while the disc cools.** About 5 minutes after the run the pins are still hot
  while the disc has nearly flattened, and the pad is worse than a plain one (1.79 against 1.46). Section 7
  shows it is worse still in the light stops that usually follow a hot run.

## 7. Fixing the overcorrection (`pad/pad_light.py`, `pad/pad_fix.py`, `pad/pad_evolve.py`)

**Why the pins get it wrong.** The pins follow a slow average of the disc temperature (section 6). After a hot
run they stay hot for minutes while the disc cools and flattens, so their stroke is larger than the disc's tilt.

**Light stops are the problem.** After a hot run the next stops are usually light: a lap's slow corners, the
pit lane, traffic. At 1 MPa the pad is barely compressed and cannot soak up a mismatch. On the soaked disc at
200 °C (tilt 0.053 mm, `pad/pad_light.py`, peak / mean pressure):

| Pin stroke | 0 | 0.02 mm | 0.045 mm | 0.08 mm |
|---|---|---|---|---|
| 1 MPa | 3.57 (46 % touching) | 2.79 | 1.43 | 2.47 (65 %) |
| 4 MPa | 1.83 | 1.50 | 1.13 | 1.42 |

Across all cases the peak / mean pressure falls on one curve of the mismatch, disc tilt minus pin stroke, for
each pad pressure, and the curve is far steeper at 1 MPa.

**Faster heat paths do not fix it** (`pad/pad_fix.py`). The thermal model was rerun with copper studs through
the friction material plus an insulating shim, and with copper probe rods that carry disc heat straight to
the pins. Both make the pins follow the disc faster: the probes put the pins at 187 °C by the tenth stop
instead of 113 °C. But a faster pin still lags a cooling disc, and that study used the earlier disc model, so
its numbers are not quoted.

**The fix: a second signal from brake pressure.** Each pin stack sits on disc springs that are soft until they
go flat:
* **Light stop:** the springs are soft. The pad floats on them and follows the disc whatever the pins do.
* **Hard stop:** the springs are stiffer or flat. The pins set the tilt.

**Test run.** Every design below was solved through the same 18 states on the outboard pad: a cold stop at
1 MPa, the ten hard stops at 4 MPa, light stops at 1 MPa every minute of the cool-down, and two 2 MPa stops,
with the disc and pin temperatures of section 6. First, with springs that go flat at 2 MPa after 0.15 mm:

| Pad | Worst | Mean | Hard stops 1-10 | Light stops after the run |
|---|---|---|---|---|
| Plain | 4.36 | 2.68 | 1.81-2.72 | 2.87-4.36 |
| Plain + springs | 2.42 | 1.78 | 1.75-2.42 | 1.15-1.32 |
| SMA pins (0.11 mm), no springs | 4.28 | 2.17 | 1.23-1.95 | 2.59-4.28 |
| SMA pins (0.08 mm) + springs | 1.92 | 1.50 | 1.62-1.92 | 1.16-1.24 |

The springs remove the overcorrection: the light stops after the run fall from up to 4.3 to 1.16-1.24. But
these springs are flat by 2 MPa and the pins alone cannot match the hot disc, so the hard stops stay at up to
1.92. Section 7a finds a better spring.

### 7a. Design study: evenness against pedal travel (`pad/pad_evolve.py`, `pad/pad_pareto_plot.py`)

Springs, a ground taper and SMA pins can each even out the pressure, and the springs cost extra piston
travel, which makes the pedal longer and softer. So every design was scored on two numbers: its worst peak /
mean pressure over the 18 states, and the extra piston travel per pad at the hardest stop (the spring travel
times the fraction of it used at 4 MPa).

**What was run** (`pad/out/evolve2.json`), 67 designs in all (two that missed the clamp-force tolerance are left out):
* plain pads with a ground carrier taper of 0.03-0.09 mm (taper at the inner edge, falling to zero at the
  outer edge);
* springs alone, going flat at 1-12 MPa after 0.08-0.5 mm;
* springs with a ground taper of 0.03 or 0.06 mm;
* springs with SMA pins of 0.05-0.14 mm stroke, with and without a taper.

![Evenness against extra travel](../pad/Pad_Pareto.png)

The best design of each kind at a given extra travel:

| Extra travel per pad | Springs only | Springs + ground taper | **Springs + SMA pins** |
|---|---|---|---|
| 0.10 mm | 1.99 | 1.48 | **1.33** |
| 0.15 mm | 1.65 | 1.34 | **1.27** |
| 0.30 mm | 1.38 (0.25 mm design) | 1.35 | **1.26** |

A ground taper on its own, with no springs, never does better than 3.40: it helps the hard stops and wrecks
the light ones.

**The chosen design:** 0.05 mm pin stroke, a flat carrier, springs that go flat at 8 MPa after 0.3 mm.

| Pad (outboard) | Cold stop | Stops 1-3 | Stops 4-10 | Light stops | Medium stops | Mean | Worst |
|---|---|---|---|---|---|---|---|
| Plain | 1.04 | 1.81 / 2.07 / 2.33 | 2.39-2.72 | 2.87-4.36 | 2.78 / 2.27 | 2.68 | 4.36 |
| Springs 8 MPa / 0.3 mm | 1.07 | 1.16 / 1.20 / 1.26 | 1.28-1.37 | 1.27-1.65 | 1.25 / 1.17 | 1.31 | 1.65 |
| Springs + 0.03 mm taper | 1.25 | 1.11 / 1.15 / 1.20 | 1.22-1.31 | 1.10-1.37 | 1.14 / 1.09 | 1.21 | 1.37 |
| Springs + 0.04 mm taper (best without pins) | 1.34 | 1.10 / 1.14 / 1.19 | 1.20-1.29 | 1.11-1.29 | 1.12 / 1.09 | 1.20 | 1.34 |
| **Springs + 0.05 mm pins** | **1.07** | **1.16 / 1.19 / 1.24** | **1.23-1.27** | **1.12-1.21** | **1.10 / 1.10** | **1.19** | **1.27** |

**What it shows:**
* At the same 0.15 mm of extra travel the SMA pad beats springs alone by 0.38 and springs plus the best
  ground taper (0.04 mm) by 0.07 in the worst state, mostly in the cold stop, where a fixed taper is wrong by its
  full amount (1.34 against 1.07), and it is never worse than 1.27 anywhere in the run.
* The gain is largest where the pedal can least afford travel: at 0.10 mm the SMA pad gives 1.33 against
  1.48.
* With soft springs (0.3 mm travel used in full) everything evens out the pressure, and the pins add little.
* Smaller pin strokes do better on stiff springs: 0.05 mm (1.27) beats 0.065 mm (1.29) and 0.08 mm (1.41).
  The stroke is far below the disc tilt because the springs take up part of it.
* The 0.065 mm pad was solved again on a mesh half the size (0.25 mm): worst 1.29 on both meshes, mean 1.19
  and 1.20.

**Sensitivity** (`pad/pad_sensitivity.py`, `pad/Pad_Sensitivity.png`). Thirteen one-at-a-time cases around the
chosen design, each over the same 18 states:

| Case | Worst | Worst state | Mean | Stop 1 |
|---|---|---|---|---|
| ref | 1.27 | stop 10 | 1.19 | 1.16 |
| E_FM x0.5 | 1.20 | stop 10 | 1.15 | 1.13 |
| E_FM x2 | 1.39 | stop 10 | 1.25 | 1.20 |
| taper -0.005 | 1.28 | stop 10 | 1.19 | 1.16 |
| taper 0.005 | 1.26 | stop 10 | 1.19 | 1.15 |
| spring 6 | 1.24 | stop 10 | 1.17 | 1.14 |
| spring 10 | 1.30 | stop 10 | 1.21 | 1.17 |
| pins 0.035 | 1.33 | light 60 s | 1.20 | 1.16 |
| pins 0.065 | 1.29 | light 300 s | 1.19 | 1.16 |
| SMA +10 K | 1.27 | stop 10 | 1.19 | 1.16 |
| SMA -10 K | 1.27 | stop 10 | 1.18 | 1.14 |
| coning x0.7 | 1.24 | light 300 s | 1.15 | 1.12 |
| coning x1.3 | 1.39 | light 60 s | 1.25 | 1.19 |

Only the friction-material modulus (×2: 1.39) and the coning (×1.3: 1.39) move the worst ratio by more than
0.06. The same cases were run for the best pad without pins (8 MPa springs, 0.04 mm taper; `pad/out/sens_rival.json`):
it reaches 1.41 with the stiffer friction material and 1.50 with 30 % more coning, and with the hinged-hub
coning (×0.4) 1.34 against 1.31 for the SMA pad. The SMA pad stays ahead in every case run for both. Grinding (±0.005 mm), As / Af (±10 K) and spring tolerance (±25 %) matter little,
and the 0.05 mm stroke is an optimum (0.035 mm: 1.33, 0.065 mm: 1.29).

**Hardware.** At 8 MPa over the 6860 mm² pad each of the 25 stacks carries about 2.2 kN when flat. The stack is
four 9.0 × 4.6 × 0.77 mm discs with 0.15 mm free cone height, as two nested pairs in series: flat at about
2.23 kN (8.1 MPa) after 0.3 mm (Almen-Laszlo), in a 3.38 mm counterbore. In the hardest stop (4 MPa) the
springs sit at about half travel, where the tensile stress on their lower edge is about 1.1 GPa. That gives a
finite fatigue life, so the springs would be changed with the pads. The pins and springs reach about
125-200 °C, so they should be a heat-resistant spring steel such as 17-7PH rather than 51CrV4. The carrier
grows from 4.55 mm (2 MPa springs) to 6.88 mm; the rebuilt cad_v4 assembly (155 parts) has no interferences.

**Cost: pedal travel.** Each pad face moves 0.15 mm further in the hardest stop. With 4-piston front
calipers (Ø38 + Ø42 mm pairs), a Ø22.2 mm master cylinder and a 3.5:1 pedal, that is about 14 mm of extra
pedal travel at the front. It would need checking with drivers.

**Effect on the pins.** The springs are in series with the pins, so they change neither the pin stress in a
hard stop nor the 3 MPa needed to reset them (section 8). The thermal path is unchanged.

## 8. Pin sizing and reset (`pad/pad_pins.py`)

The 25 pins carry the whole clamp load, so their total area sets their stress. Two needs pull opposite ways:
* **Hot hold.** Stress raises the temperature NiTi needs to recover, by about 1 K per 6.5 MPa
  (Clausius-Clapeyron). Big pins keep the shift small.
* **Cold reset.** A cold pin is squashed back flush only when its stress passes the martensite reorientation
  stress, about 120 MPa. Small pins reset on lighter stops.

| Pins | Area | Stress at 4 MPa | Recovery shift at 4 MPa | Pad pressure to reset | Stress in a 10 MPa panic stop |
|---|---|---|---|---|---|
| 16 × Ø3 | 113 mm² | 243 MPa | +37 K | 2.0 MPa | 607 MPa (too high) |
| 25 × Ø2.5 | 123 mm² | 224 MPa | +34 K | 2.2 MPa | 559 MPa (too high) |
| **25 × Ø3 (design)** | 177 mm² | 155 MPa | +24 K | 3.1 MPa | 388 MPa |
| 25 × Ø4 | 314 mm² | 87 MPa | +13 K | 5.5 MPa | 218 MPa |
| 49 × Ø3 | 346 mm² | 79 MPa | +12 K | 6.1 MPa | 198 MPa |

![Pin sizing](../pad/Pad_Pins.png)

**What it shows.** No layout resets on an ordinary 1-2 MPa stop and still stays under about 500 MPa in a panic
stop. The 25 × Ø3 design is a fair compromise, but it needs a firm 3 MPa stop to reset.

A spring per pin is no answer: it would need 850 N per Ø3 pin. Two practical ways out:
* **Two-way trained pins.** NiTi cycled under load during manufacture also returns on cooling with no load.
  It recovers about 1.5 % instead of 3 %, so the pins double in length.
* **Specify the alloy lower.** At 4 MPa the design's pins recover 24 K higher than their unloaded
  transformation temperatures, so the alloy must be specified that much lower.

## 9. Limits

* **Caliper not modelled.** The 3D model (section 5) has rigid pistons. Caliper and finger deflection, and
  the leading-to-trailing taper from friction drag, are not modelled.
* **3D check without springs.** The 3D model and the runs of sections 4-6 use the early SMA-only pads. The
  chosen design (section 7a) is solved in 2D only.
* **1D thermal model.** Heat flows through the thickness only. The disc temperature is a model of one car on
  one duty, not a measurement. The friction material's conductivity (1.5 W/m K) sets the lag and varies
  between compounds.
* **Simple SMA model.** The NiTi is modelled as a recovered strain switched by temperature. Partial recovery
  under load and hysteresis are left out. In the design study (section 7a) its modulus is held at the
  austenite value in every state. The stress shift is estimated (section 8), not modelled in the contact runs.
* **Reset needs a firm stop.** One-way pins are reset only by a firm cold application of about 3 MPa
  (section 8). Two-way pins avoid this at the cost of a thicker carrier.
* **Springs modelled as a smeared layer.** The disc springs are a uniform soft layer with a hard stop, not 25
  separate springs, and their hysteresis and friction are left out. Their fatigue life is finite (section 7a).
  The extra pedal travel is estimated, not measured.
* **First stops from cold.** The pins cannot help the first hard stops from cold; there the springs do the
  work (1.16-1.24 in stops 1-3).
* **Disc model.** The coning comes from an axisymmetric model with smeared vanes and assumed temperature
  fields. It agrees with exact solutions for its parts (section 2a) but has not been compared with a
  measured disc.
* **Simple wear model.** Wear is pressure times speed. Real pad wear also depends on temperature.
* **Pressure-dependent effects not modelled.** The friction material is linear, and the friction
  coefficient is not modelled.
* **Not built.** This is a design and a simulation. The build and test plan is in
  [PAD_BUILD.md](PAD_BUILD.md).
