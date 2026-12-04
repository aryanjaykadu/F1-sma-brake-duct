# Self-compensating pad: build and test plan

How to make the pad in [PAD.md](PAD.md) and prove it on a brake dynamometer. Nothing here is built yet. The
plan is laid out so each stage can stop the project cheaply before the next, more expensive one.

## 1. Parts for one pad pair (one front brake)

| Part | Material | Make | Per pad |
|---|---|---|---|
| Friction block | Existing semi-metallic pad compound | Moulded and bonded onto the backing plate by a pad maker (short run) | 1 |
| Backing plate | Steel (S355), 5.5 mm | Laser cut, ground flat to 0.02 mm. Abutment ears as the production pad | 1 |
| Carrier plate | Stainless (1.4301), 3.5 mm plus 1 mm for the disc springs (7 mm plus 1 mm for two-way pins, section 4) | Laser cut, 25 holes reamed Ø3.05 H7, ground both faces | 1 |
| NiTi pins | NiTi bar Ø3 mm | Cut and ground to length per row: 3.03 / 2.41 / 1.70 / 0.99 / 0.37 mm (outboard) | 25 |
| Spacers | Hardened steel dowel Ø3 mm | Ground so pin + spacer = 3.50 mm (±0.005) | 25 |
| Disc springs | 17-7PH spring steel | 8 × 4.2 × 0.45 mm, 0.15 mm free cone height, two nested per pin stack, flat at about 570 N | 50 |
| Retaining clips | Spring steel | Two clips at the abutment ears hold the carrier to the backing plate, with 0.2 mm free lift | 2 |
| Plain reference pads | Same block, backing plate and carrier, steel pins instead of NiTi | As above | 1 pair |

The inboard pad is the mirror image, with pins 25 % shorter (section 3 of PAD.md).

**NiTi grades, in order of risk:**
1. **Single grade, buildable now.** Catalogue NiTi with Af around 70 °C, shape-set flat and
   pre-compressed 3 %.
2. **Two-way trained single grade.** The same bar, thermally cycled under load so it also returns on cooling.
   No reset stop is needed (section 4).
3. **Functionally graded.** Needs a materials partner: research groups make graded NiTi by diffusion or
   additive manufacturing. It is not a catalogue item.

Retune the transformation temperatures to the pin temperatures in section 3, not to the disc temperature.

## 2. Assembly

1. Press the pins and spacers into the carrier, NiTi towards the backing plate, with a nested pair of disc
   springs under each pin.
2. With the pins cold (martensite), squash the stack flat in a press at 160 MPa on the pins (28 kN on the pad).
   The springs go flat first, at about 14 kN.
   Check the backing plate lands on the carrier all round with a 0.02 mm feeler.
3. Fit the clips and check the backing plate can lift 0.2 mm at each edge.
4. Fit the pad to the caliper exactly as the production pad. The piston bears on the carrier.

## 3. Stages and what each one proves

| Stage | Rig | Measures | Go / no-go |
|---|---|---|---|
| **A. Pin coupons** | DSC; load frame with heated platens | As / Af of each batch; stroke against temperature at 40, 155 and 390 MPa; 10 000 cycles at 155 MPa | Stroke within 10 % of 3 %. Transformation shift with stress close to 6.5 MPa/K. Less than 10 % loss of stroke after cycling |
| **B. Static pad stack** | Hot press with a platen ground to a 0.10 mm wedge across 55 mm; pressure-sensitive film | Pressure map at 20-150 °C backing-plate temperature, 4 MPa mean | Full contact on the wedge when hot; matches the contact model to ±15 % in peak pressure. Repeat hot on a flat platen at 1 MPa (the overcorrected case): peak below 1.4 times the mean with springs. Spring stack flat at 2 MPa ±15 % |
| **C. Thermal** | Thermocouples in the backing plate and carrier; dyno fade sequence | Pin temperature against disc temperature over 10 hard stops | Within ±15 K of the transient thermal model (`pad/pad_thermal.py`) |
| **D. Dynamometer, back to back** | Inertia dyno, production caliper and 330 mm vented disc; plain pads, then SMA pads, each on a new disc | Effectiveness sequence (SAE J2522 style); 200 hard-stop fade blocks; pad thickness at 15 points (CMM); disc thickness variation; thermal imprint on the pads | See below |

**Stage D pass criteria:**
* radial taper wear at least 3 times lower than the plain pad over the hot blocks;
* friction coefficient within ±5 % of the plain pad in every block;
* no carrier or pin cracking at the end;
* pins still within 10 % of their first stroke.

**Stage D duty.** The same 10-stop block the thermal model uses: 130 → 50 km/h at 0.9 g, every 45 s, then
5 min of cooling. It is repeated 20 times, so the result can be checked directly against the models.

## 4. Design changes the models already point to

* **Tune to pin temperature, not disc temperature.** The transient thermal model puts the pins at 30-120 °C
  while the disc face runs at 170-480 °C (PAD.md, section 6).
* **Reset.** On the 25 × Ø3 layout a cold reset needs about 3 MPa pad pressure, a hard stop. No pin layout
  resets on an ordinary 1-2 MPa stop and still stays under 500 MPa in a 10 MPa panic stop (PAD.md, section 8).
  Two-way trained pins remove the problem: they return on cooling with no load. They recover about 1.5 %
  instead of 3 %, so the NiTi doubles in length and the carrier grows to 7 mm.
* **Disc springs under the pins.** Pins alone overcorrect after a hot run, worst in light stops (PAD.md,
  section 7). Two nested disc springs per pin stack, flat at 2 MPa after 0.15 mm, let a light stop float the
  pad. Check the pedal travel this adds (about 14 mm estimated) with the car's master cylinder.
* **Stress shift.** At 4 MPa the pins carry 155 MPa, which raises their recovery temperature by about 24 K.
  Specify the alloy 24 K lower than the temperatures where the stroke is wanted.

## 5. Rough cost of stages A-C

| Item | Estimate |
|---|---|
| NiTi bar, single grade, 1 m Ø3 mm | about €150-300 |
| Pin grinding, carrier and backing-plate machining, 4 pad pairs | about €600-1200 |
| Short-run friction bonding | about €500-1500 (pad maker quote needed) |
| DSC and load-frame time (university lab) | about €500-1000 |
| Pressure film and thermocouples | about €300 |

Stage D (dyno time) is the large cost. It is usually done with a pad maker or a university dyno.
