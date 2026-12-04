# Self-compensating brake pad: SMA pins that follow the coned disc

**The short version.** In a hard stop a ventilated disc cones: its friction
faces tilt by about 0.1 mm across the pad. A normal pad cannot follow, so it
lifts off part of its face and loads the rest up to 2.4 times the mean
pressure. That gives hot bands, tapered pad wear and judder.

This pad has a row of NiTi pins under its backing plate. Ordinary cold brake
applications keep them squashed flat. As the pad warms they recover 3 % of
their length, and more NiTi sits at the edge where the pad must follow the
disc, so the pad tilts with the disc.

In ANSYS, with the pins at an assumed temperature, functionally graded pins keep
the pad in full contact from 150 to 500 °C. The peak pressure falls from
1.4-2.4 times the mean to 1.11-1.16 times.

A transient thermal model then showed the pins run much cooler and slower than
assumed (section 6). Through a real run of ten hard stops, pins retuned to those
temperatures cut the peak pressure from 2.1-2.25 to 1.12-1.28 times the mean
from the fifth stop on. They give no help on the first stops from cold, and
overcorrect for a few minutes after the run. That is the main open problem.
There is no sensor, no power and no extra moving part beyond the pins.

## 1. The problem: coning

A ventilated disc is a hot friction ring held by a cooler hat. When the ring
heats it grows, the hat holds its inner edge back, and the friction faces turn
into shallow cones. During a stop it is worse, because the friction surfaces
run hotter than the core and the outer edge hotter than the inner.

The pad sits in a piston or caliper finger that stays square to the caliper,
so it cannot tilt with the disc. Pads and discs are designed around this with
**fixed** geometry:
* a tapered disc plate ([US20170292575A1](https://patents.google.com/patent/US20170292575A1/en));
* a pad shaped thicker at its inner edge ([US5284227A](https://patents.google.com/patent/US5284227));
* groove patterns on the rotor ([US8146719](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8146719)).

A fixed correction is right at one temperature only. Coning is zero on a cold
disc and grows with every degree.

**Prior-art search.** The search covered pad and rotor patents. It found SMA
used for brake ducts and shields, for pad retraction (GM
[US8720652B2](https://patents.google.com/patent/US8720652)) and as a damping
plate ([EP1767804B1](https://patents.google.com/patent/EP1767804B1)). A bimetal
plate is used in a brake, but only against corrosion
([US10914352](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10914352)).
None makes a pad follow disc coning with temperature.

This was not the first idea. A disc with vanes that adjust with temperature was
checked first and dropped: temperature-controlled disc air inlets, including a
passive bimetal one, are already patented
([CN107208722B](https://patents.google.com/patent/CN107208722B/en),
[US3366203A](https://patents.google.com/patent/US3366203), DE19839504A1).

## 2. How far the disc cones (`pad/pad_coning.py`, ANSYS Mechanical APDL)

**Model.** Axisymmetric (PLANE183) 330 mm vented front disc:
* two 9 mm cheeks on r 110-165 mm;
* a 10 mm vane layer, modelled as iron with 30 % of its stiffness (the vanes
  fill about 30 % of the circumference);
* a 6 mm hat wall 45 mm deep, and a flange clamped on the bolt circle.

**Temperatures.** Two fields, each at three surface temperatures:
* **During a stop:** surfaces at T, the outer edge 15 % hotter than the inner,
  falling to 0.7 T at the vane side of each cheek; vanes at 0.6 T; hat falling
  from 0.6 T to 0.2 T.
* **After a stop:** rings soaked to a uniform T.

| Tilt across the pad (r 110-165) | 150 °C | 300 °C | 500 °C |
|---|---|---|---|
| Outboard face, during a stop | 0.031 mm | 0.061 mm | **0.102 mm** |
| Inboard face, during a stop | 0.023 mm | 0.046 mm | **0.077 mm** |
| Either face, after a stop (soaked) | 0.014 mm | 0.028 mm | 0.047 mm |

The faces stay almost straight: the bow is at most 15 µm. Coning is a tilt,
and it is three times the pad's own compression under load (27 µm at 4 MPa).

The two faces tilt the same way in space, so they tilt **opposite ways
relative to their pads**:
* the outboard pad loses its inner edge;
* the inboard pad loses its outer edge.

Published figures for heavy vehicles put coning at 0.05-0.7 mm, so this
passenger-car disc is at the mild end.

![Coning](../pad/Coning.png)

## 3. The device (`pad/pad_cad.py`, SOLIDWORKS)

![How it works](../pad/Pad_Section.png)

**Layout, outboard pad, from the disc outwards:**

| Part | Detail |
|---|---|
| Friction block | 10 mm, r 110-165, 52°, 7 mm radial slot |
| Steel backing plate | 5.5 mm |
| Carrier plate | Stainless, 3.5 mm, 25 holes. The hard stop for the cold pad |
| 25 pin stacks | 5 radial rows by 5 columns. Each is a 3 mm NiTi pin under a steel spacer, 3.5 mm together |

**The pins.** The NiTi length falls across the radius: 3.03, 2.41, 1.70,
0.99 and 0.37 mm from the inner row to the outer row. At 3 % recovery, the
stroke is 0.091, 0.072, 0.051, 0.030 and 0.011 mm. The recovered height is a
straight line across the pad, the same shape as the coning.

**Cold.** The pins are deformed martensite. Each brake application squashes
them until the backing plate lands on the carrier, so the pad is flat on a flat
disc.

**Hot.** The backing plate warms. Its temperature is taken as
20 + 0.35 (T_disc − 20) °C (section 6 checks this and finds the pins far cooler). The pins recover their length and lift the plate
off the carrier at its inner edge, against the clamp load, so the pad tilts
with the disc.

**Inboard pad.** The mirror image, with the longest pins at the outer row.
The pins are 25 % shorter, because that face cones less.

**Assembly:** 55 components, including a piston and a disc segment for
context. Interference detection finds **zero clashes**.

**NiTi needed:** about 2 g per pad.

**Pin stress.** A hard stop (4 MPa over 6860 mm² of pad, 27.5 kN) puts
155 MPa on the 25 pins. That is above the stress needed to squash cold NiTi,
so a hard cold application resets them. It is also well below what hot NiTi
can push against.

![Pad assembly](../pad/cad/Pad_Assembly_trimetric.png)

## 4. Contact pressure (`pad/pad_contact.py`, ANSYS Mechanical APDL)

**Model.** A 2D plane-strain section through the pad along its radius:
* friction material, E 1.5 GPa (typical pad compressibility);
* steel backing plate;
* the shim layer, with its recovered thickness growing linearly to the thick
  edge;
* frictionless contact (CONTA172/TARGE169) against the coned disc face from
  section 2, as a rigid line;
* a rigid piston square to the caliper, driven to a mean pad pressure of
  4 MPa (a hard stop).

**Three pads compared:**

| Pad | NiTi | Stroke at the thick edge (outboard / inboard) |
|---|---|---|
| Plain | none | 0 |
| Single grade | As 90 / Af 120 °C: full stroke from a disc surface of about 300 °C | 0.085 / 0.064 mm |
| Graded | Functionally graded pins, transformation temperature varying along each pin from 30 to 190 °C, so the stroke grows with temperature as the coning does | 0.105 / 0.079 mm |

**Results.** Peak / mean pressure, with the share of the pad face touching
the disc:

| Disc surface | Plain, outboard | Plain, inboard | Single, out / in | **Graded, out / in** |
|---|---|---|---|---|
| 20 °C | 1.04 | 1.04 | 1.05 / 1.05 | **1.05 / 1.05** |
| 150 °C | 1.49 | 1.38 | 1.48 / 1.37 | **1.15 / 1.13** |
| 300 °C | 1.94 (85 % touching) | 1.75 (92 %) | 1.32 / 1.28 | **1.14 / 1.11** |
| 500 °C | 2.42 (68 % touching) | 2.19 (79 %) | 1.35 / 1.28 | **1.15 / 1.16** |

With graded pins both pads stay in 100 % contact at every temperature.

**Wear.** The radial wear taper is the outer-minus-inner wear rate over the
mean, with wear taken as pressure times sliding speed:

| | Plain pad | Graded pad |
|---|---|---|
| 300-500 °C | 1.3-2.3 | 0.15-0.37 |
| Cold, for reference | 0.32 | 0.32 |

The cold value is from sliding speed alone. A uniform-pressure pad still wears
its outer edge faster, because that edge slides faster.

![Pressure profiles](../pad/Pad_Pressure.png)
![Summary](../pad/Pad_Summary.png)

**What it shows:**
* The plain pad loses up to a third of its contact at 500 °C. The other two
  thirds carry it at up to 9.6 MPa.
* One alloy grade fixes most of it, but its stroke is all-or-nothing. It does
  nothing at 150 °C, and at 300 °C it slightly over-corrects. The stroke
  sweep (`pad/out/contact_sweep.json`) shows the best stroke is 0.07 mm at
  300 °C and 0.105 mm at 500 °C.
* Graded pins track the coning, because their stroke rises with temperature
  as the coning does. The pressure stays within ±16 % of uniform from cold to
  500 °C.

## 5. 3D check (`pad/pad_contact3d.py`, ANSYS Mechanical APDL)

The 2D section pushes the pad down evenly across its whole radius. A real pad is a 52° sector pushed by
pistons that cover only part of it, so the 2D result was checked in 3D.

**Model.**
* **Pad:** the 52° sector, with friction material, backing plate and pin layer, meshed with 2 mm SOLID185
  bricks (27 000 nodes).
* **Pistons:** two rigid Ø42 mm pistons at r 137.5 mm, ±12° (a four-piston caliper), square to the caliper and
  driven down to 4 MPa mean (27.5 kN).
* **Disc:** the coned face from section 2, swept round the axle as a rigid cone, with frictionless contact
  (CONTA174/TARGE170).
* **Pins:** the pin temperature follows the same assumed relation as section 4, so this checks the geometry,
  not the timing.

| Peak / mean pressure (share of face touching) | Disc 20 °C | 300 °C | 500 °C |
|---|---|---|---|
| Plain, outboard | 1.13 | 1.83 (91 %) | 2.25 (76 %) |
| Plain, inboard | 1.13 | 1.77 (96 %) | 2.19 (83 %) |
| **Graded pins, outboard** | 1.23 | **1.23** | **1.22** |
| **Graded pins, inboard** | 1.23 | **1.23** | **1.26** |

All graded cases keep 100 % contact.

![3D contact](../pad/Pad_Contact3D.png)

**What it shows:**
* **The 2D result holds in 3D.** The plain pad loses a quarter of its face at 500 °C and peaks at 2.2 times
  the mean. With graded pins the pad stays in full contact and peaks at 1.22-1.26 times the mean.
* **The radial wear taper falls 7-21 times** at 300-500 °C (outboard 1.73 → 0.25 and 2.14 → 0.10).
* **Two pistons are not a problem here.** Across the arc the pressure stays at 3.2-4.4 MPa, and the cold
  plain pad peaks at only 1.13 times the mean. The 5.5 mm backing plate spreads the piston load well.
* **The pin layer costs a little cold.** The NiTi is softer than steel, so the graded pad peaks at 1.23
  against 1.13 for a plain pad on a cold disc. It also sets the floor of 1.22-1.26 when hot, a little above the
  2D figure of 1.11-1.16.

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
| 2 min after the last stop | 190 °C | 122 °C | 79 °C |

![Pad temperatures](../pad/Pad_Thermal.png)

**What it shows.** The friction material is a good insulator: heat takes about 2-3 minutes to reach the
pins (10 mm at about 6 × 10⁻⁷ m²/s). So the pins follow the **average** disc temperature over the last few
minutes, not the temperature of the stop in progress. This brings two problems:
* the first hard stops from cold get little or no correction;
* after a hot run the pins stay hot while the disc cools, so the pad stays tilted for a few minutes.

**Effect on contact pressure.** The contact model (section 4) was rerun at each stop's real disc and pin
temperatures, on the outboard pad:

| State (outboard pad, 4 MPa) | Disc tilt | Plain | Graded as designed (As 30 / Af 190 °C) | Graded, retuned (As 30 / Af 80 °C, 0.08 mm) |
|---|---|---|---|---|
| Stop 1 | 0.034 mm | 1.54 | 1.53 | 1.52 |
| Stop 3 | 0.061 mm | 1.93 (85 % touching) | 1.80 | 1.62 |
| Stop 5 | 0.071 mm | 2.06 (81 %) | 1.74 | **1.28** (100 %) |
| Stop 7 | 0.079 mm | 2.16 (77 %) | 1.66 | **1.12** |
| Stop 10 | 0.087 mm | 2.25 (74 %) | 1.53 | **1.20** |
| Light stop 3 min after the run | 0.018 mm | 1.28 | 1.67 | 1.76 (95 %) |
| Light stop 5 min after the run | 0.011 mm | 1.17 | 1.61 | 1.77 (95 %) |

Values are peak / mean pressure.

![Pad through a run of stops](../pad/Pad_Duty.png)

**This changes the verdict of section 4.** With the pin temperatures the thermal model gives:
* **Graded pins as designed** never reach full stroke. They remove only about a third of the plain pad's
  excess peak pressure.
* **Retuned pins** (transformation 30-80 °C at the real pin temperatures) work once the pad has warmed. From
  the fifth stop on they hold 1.12-1.28 times the mean in full contact, against 2.06-2.25 for the plain pad.
  They do nothing for the first two stops from cold.
* **Retuned pins overcorrect while the disc cools.** For several minutes after a hot run the pins are still
  hot while the disc has nearly flattened. A stop then sees 1.76 times the mean, worse than the plain pad's
  1.28.

So the pad helps in sustained hard use: track sessions, mountain descents, towing. It does not help a
single emergency stop from cold, and it needs the overcorrection after a run fixing. Ways to fix it, left as
next steps:
* a thinner or more conductive underlayer between the friction material and the backing plate, so the pins
  follow the disc faster;
* a smaller stroke, set for the average of the hot run and the cool-down;
* two-way pins (section 7), which also give a faster return.

## 7. Pin sizing and reset (`pad/pad_pins.py`)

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
  It recovers about 1.5 % instead of 3 %, so the pins double in length and the carrier grows from 3.5 to 7 mm.
* **Specify the alloy lower.** At 4 MPa the design's pins recover 24 K higher than their unloaded
  transformation temperatures, so the alloy must be specified that much lower.

## 8. Limits

* **Caliper not modelled.** The 3D model (section 5) has rigid pistons. Caliper and finger deflection, and
  the leading-to-trailing taper from friction drag, are not modelled.
* **1D thermal model.** Heat flows through the thickness only. The disc temperature is a model of one car on
  one duty, not a measurement. The friction material's conductivity (1.5 W/m K) sets the lag and varies
  between compounds.
* **Simple SMA model.** The NiTi is modelled as a recovered strain switched by temperature. Partial recovery
  under load and hysteresis are left out. The stress shift is estimated (section 7), not modelled in the
  contact runs.
* **Reset needs a firm stop.** One-way pins are reset only by a firm cold application of about 3 MPa
  (section 7). Two-way pins avoid this at the cost of a thicker carrier.
* **Graded NiTi is research-grade.** Functionally graded NiTi has been made in research, but it is not a
  catalogue part. The retuned pad of section 6 could use one catalogue grade.
* **Simple wear model.** Wear is pressure times speed. Real pad wear also depends on temperature.
* **Pressure-dependent effects not modelled.** The friction material is linear, and the friction
  coefficient is not modelled.
* **Not built.** This is a design and a simulation. The build and test plan is in
  [PAD_BUILD.md](PAD_BUILD.md).
