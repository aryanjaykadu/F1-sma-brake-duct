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
from the fifth stop on. They give no help on the first stops from cold.

On their own, the pins overcorrect for a few minutes after a run: a light stop
then loads the pad edge up to 4.2 times the mean. Setting each pin stack on a
pair of small disc springs fixes this (section 7). The springs go flat at 2 MPa,
so a light stop floats the pad on them and a hard stop is set by the pins. Over
the whole run the worst case falls to 1.61 times the mean, against 2.61 for a
plain pad. There is no sensor, no power and no extra moving part beyond the pins
and springs.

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
| Stop 3 min after the run | 0.018 mm | 1.28 | 1.67 | 1.98 (86 %) |
| Stop 5 min after the run | 0.011 mm | 1.17 | 1.61 | 2.09 (81 %) |

Values are peak / mean pressure, all at 4 MPa. An earlier version of this table gave 1.76 for the last two
rows. The contact solver then could not pull the piston back far enough for an overcorrected pad, so those
cases were solved at the wrong clamp force. The solver now starts the piston behind the pin stroke and checks
the force, and every case here is within 0.5 % of its target.

![Pad through a run of stops](../pad/Pad_Duty.png)

**This changes the verdict of section 4.** With the pin temperatures the thermal model gives:
* **Graded pins as designed** never reach full stroke. They remove only about a third of the plain pad's
  excess peak pressure.
* **Retuned pins** (transformation 30-80 °C at the real pin temperatures) work once the pad has warmed. From
  the fifth stop on they hold 1.12-1.28 times the mean in full contact, against 2.06-2.25 for the plain pad.
  They do nothing for the first two stops from cold.
* **Retuned pins overcorrect while the disc cools.** For several minutes after a hot run the pins are still
  hot while the disc has nearly flattened. A stop then sees 1.98-2.09 times the mean, worse than the plain
  pad's 1.17-1.28. Section 7 shows it is worse still in the light stops that usually follow a hot run, and
  fixes it.

So the pad helps in sustained hard use: track sessions, mountain descents, towing. It does not help a
single emergency stop from cold.

## 7. Fixing the overcorrection (`pad/pad_light.py`, `pad/pad_fix.py`, `pad/pad_springfix.py`)

**Why the pins cannot get it right.** The disc's coning depends on how hard it is being braked, not only on
its temperature. During a hard stop the heat goes in at the friction face, so the face is much hotter than
the vanes and the cheek bends. After the stop the heat spreads through the disc and the bend relaxes. At the
same 330 °C surface the disc tilts 0.068 mm across the pad at the peak of a stop, but only 0.031 mm when
soaked. The pins follow a slow average temperature, so no choice of alloy can match both.

**Light stops are the problem.** After a hot run the next stops are usually light: a lap's slow corners, the
pit lane, traffic. At 1 MPa the pad is barely compressed and cannot soak up a mismatch. On the soaked disc at
200 °C (`pad/pad_light.py`, peak / mean pressure):

| Pin stroke | 0 | 0.02 mm | 0.045 mm | 0.08 mm |
|---|---|---|---|---|
| 1 MPa | 2.15 | 1.11 | 2.52 | 3.87 (43 % touching) |
| 4 MPa | 1.29 | 1.06 | 1.41 | 1.97 |

Across all cases the peak / mean pressure falls on one curve of the mismatch, disc tilt minus pin stroke, for
each pad pressure.

**Faster heat paths do not fix it** (`pad/pad_fix.py`). The thermal model was rerun with copper studs through
the friction material plus an insulating shim, and with copper probe rods that carry disc heat straight to
the pins. Both make the pins follow the disc faster: the probes put the pins at 187 °C by the tenth stop
instead of 113 °C. A search over As, Af and stroke for each construction then minimised the worst case over
the run and the cool-down. In every construction the best alloy was one whose stroke hardly changes, a fixed
taper, so the pins gave almost nothing. (The search used a fit to the earlier, faulty cool-down values, so its
numbers are not quoted; the reason it fails does not depend on them.) A faster pin still sees temperature,
not braking power.

**The fix: a second signal from brake pressure.** Each pin stack sits on a pair of nested disc springs that
are soft until they go flat at 2 MPa of pad pressure, after 0.15 mm of travel:
* **Light stop:** the springs are soft. The pad floats on them and follows the disc whatever the pins do.
* **Hard stop:** the springs are flat and solid. The pins set the tilt, as before.

In the ANSYS contact model the springs are a 1 mm soft layer between the backing plate and the pins, with a
contact stop (CONTA172/TARGE169) that closes after the spring travel. The run of section 6 was then solved
with a cold stop, the ten hard stops at 4 MPa, light stops at 1 MPa every minute of the cool-down, and two
2 MPa stops where the springs are just going flat:

| Pad | Worst | Mean | Worst hard stop | Light stops after the run |
|---|---|---|---|---|
| Plain | 2.61 | 1.95 | 2.25 | 1.76-2.61 |
| Plain + springs | 2.06 | 1.55 | 2.06 | 1.09-1.13 |
| SMA pins (As 30 / Af 80 °C, 0.08 mm) | 4.17 | 2.17 | 1.62 | 3.51-4.17 |
| **SMA pins + springs, 0.15 mm travel** | **1.61** | **1.32** | **1.61** | **1.25-1.31** |
| SMA pins + springs, 0.08 mm travel | 1.86 | 1.41 | 1.61 | 1.43-1.55 |

Values are peak / mean pressure on the outboard pad; every case is within 2 % of its target clamp force.

![Spring fix through a run](../pad/Pad_SpringFix.png)

**What it shows:**
* The springs remove the overcorrection. In the light stops after the run the pad with springs holds
  1.25-1.31 times the mean, against 3.51-4.17 without springs and 1.76-2.61 for a plain pad.
* The hard stops are unchanged: from the fifth stop on, 1.13-1.28 in full contact.
* At 2 MPa, where the springs are just flat, the pad gives 1.50-1.57, level with the plain pad's 1.46-1.70.
* The pad with springs is never much worse than a plain pad, and is usually far better. The first two or
  three hard stops from cold (1.52-1.61) are still weak, because the pins have not warmed yet.
* Springs alone help light stops too, but leave the hard stops at 2.06.
* Shorter spring travel (0.08 mm) saves pedal travel but lets part of the overcorrection through.

**Hardware.** At 2 MPa each of the 25 pin stacks carries 549 N. Two nested disc springs,
8 × 4.2 × 0.45 mm with 0.15 mm free cone height, go flat at about 570 N (Almen-Laszlo). Their inner-edge
stress when flat is about 2200 MPa, inside the usual static limit for disc springs. The pins and springs
reach about 125-200 °C, so the springs should be a heat-resistant spring steel such as 17-7PH rather than
51CrV4. The carrier grows by about 1 mm.

**Cost: pedal travel.** Every pad face moves 0.15 mm further before the springs go flat. With 4-piston
front calipers (Ø38 + Ø42 mm pairs), a Ø22.2 mm master cylinder and a 3.5:1 pedal, that is about 14 mm of
extra pedal travel at the front, or 7 mm with 0.08 mm springs. It is soft travel at the top of the pedal,
before the firm part. It would need checking with drivers, and may suit a race car better with a smaller
spring travel and a fast-reacting alloy.

**Effect on the pins.** The springs are in series with the pins, so they change neither the pin stress in a
hard stop nor the 3 MPa needed to reset them (section 8). The thermal path is unchanged.

### 7a. Evolving it: a fixed carrier taper (`pad/pad_evolve.py`)

The cold stops are weak because the pins have not warmed yet. A fixed taper does not need to warm: the carrier
is made very slightly thicker at the inner edge, so the pad starts with part of the correction built in and the
pins only add the rest when hot. Ten tapered designs were run through the same 18 states as above (taper at the inner
edge, falling to zero at the outer edge, plus the hot pin stroke):

| Design | Stops 1-3 from cold | Stops 6-10 | Medium stops | Mean | Worst |
|---|---|---|---|---|---|
| No taper, 0.08 mm pins (above) | 1.52 / 1.58 / 1.61 | 1.13-1.20 | 1.50 / 1.57 | 1.32 | 1.61 |
| **0.01 mm taper, 0.065 mm pins** | **1.38 / 1.47 / 1.54** | 1.16-1.27 | **1.45 / 1.52** | **1.30** | **1.54** |
| 0.01 mm taper, 0.07 mm pins | 1.38 / 1.46 / 1.52 | 1.13-1.20 | 1.50 / 1.57 | 1.29 | 1.57 |
| 0.015 mm taper, 0.065 mm pins | 1.31 / 1.39 / 1.47 | 1.13-1.20 | 1.50 / 1.57 | 1.28 | 1.57 |
| 0.02 mm taper, 0.065 mm pins | 1.24 / 1.32 / 1.39 | 1.12-1.18 | 1.54 / 1.62 | 1.27 | 1.62 |
| 0.02 mm taper, 0.08 mm pins | 1.24 / 1.29 / 1.34 | lifts off | 1.69 / 1.77 | - | 1.77 |
| 0.03-0.04 mm taper | 1.09-1.26 | lifts off | 1.64-1.98 | - | 1.71-1.98 |

"Lifts off" means part of the pad face left the disc in some states after the run, so the taper plus the hot
pins were too much. One more run, with no taper and the pin stroke cut to 0.05 mm, was worse (worst 1.70).

![Pad evolution](../pad/Pad_Evolve.png)

**What it shows:**
* A taper trades the cold stops against the hot ones. More taper helps the first stops from cold and hurts
  the last stops of the run, and from 0.02 mm with full pin stroke the pad starts to lift off.
* 0.01 mm of taper with 0.065 mm of pin stroke is the best balance found. It lowers the worst case from 1.61 to
  1.54, the first stops from cold from 1.52-1.61 to 1.38-1.54, and the hottest stops from 1.57 to 1.52.
* It is slightly worse in stops 6-10 (up to 1.27 against 1.20), where the pad is already in good contact.
* The pins do less work: 0.065 mm of stroke instead of 0.08 mm, so the NiTi is about 20 % shorter.

**Hardware.** The taper is 0.01 mm across the 55 mm pad face, which is within a ground carrier's flatness
tolerance, so it has to be ground in on purpose and checked. In the model it is built into the spacers
(`pad/cad_v3`, `SPRINGS=1 TAPER=0.01 PIN_STROKE=0.065 python pad/pad_cad.py`; 105 parts, no interferences).
A cut-away (`pad/pad_cutaway.py`) hides the carrier to show the disc springs under each pin stack.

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
  It recovers about 1.5 % instead of 3 %, so the pins double in length and the carrier grows from 3.5 to 7 mm.
* **Specify the alloy lower.** At 4 MPa the design's pins recover 24 K higher than their unloaded
  transformation temperatures, so the alloy must be specified that much lower.

## 9. Limits

* **Caliper not modelled.** The 3D model (section 5) has rigid pistons. Caliper and finger deflection, and
  the leading-to-trailing taper from friction drag, are not modelled.
* **1D thermal model.** Heat flows through the thickness only. The disc temperature is a model of one car on
  one duty, not a measurement. The friction material's conductivity (1.5 W/m K) sets the lag and varies
  between compounds.
* **Simple SMA model.** The NiTi is modelled as a recovered strain switched by temperature. Partial recovery
  under load and hysteresis are left out. The stress shift is estimated (section 8), not modelled in the
  contact runs.
* **Reset needs a firm stop.** One-way pins are reset only by a firm cold application of about 3 MPa
  (section 8). Two-way pins avoid this at the cost of a thicker carrier.
* **Graded NiTi is research-grade.** Functionally graded NiTi has been made in research, but it is not a
  catalogue part. The retuned pad of section 6 could use one catalogue grade.
* **Springs modelled as a smeared layer.** The disc springs of section 7 are a uniform soft layer with a hard
  stop, not 25 separate springs, and their hysteresis and friction are left out. Their fatigue life, being
  pressed flat in every hard stop, is not checked. The extra pedal travel is estimated, not measured.
* **First stops from cold.** The pins cannot help the first two or three hard stops from cold. The 0.01 mm
  taper of section 7a brings them from 1.52-1.61 to 1.38-1.54 times the mean, but does not remove the problem.
* **Taper tolerance.** The taper of section 7a is 0.01 mm, the same size as normal grinding error, and its
  sensitivity to manufacturing scatter is not checked.
* **Simple wear model.** Wear is pressure times speed. Real pad wear also depends on temperature.
* **Pressure-dependent effects not modelled.** The friction material is linear, and the friction
  coefficient is not modelled.
* **Not built.** This is a design and a simulation. The build and test plan is in
  [PAD_BUILD.md](PAD_BUILD.md).
