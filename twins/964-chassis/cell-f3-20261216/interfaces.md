# F3 interface and registration check

The first configuration is a user-reported 964 Carrera 2. Its year, gearbox
and modification state are unconfirmed. The [preflight](interfaces.py) reads
only reviewed records, independently of the CAD. The [result](interfaces.json)
permits a packaging exercise. All 18 [manual identities](../interface-exploitation-20261030/contract.json)
still lack measured body coordinates, axes and seating faces. The 19 spans
include two alternatives for the rear strut reference P14. The manual pages
carry a Carrera 4 heading and their applicability to this C2 needs checking.

## What can constrain the study today

* The [FIA B-295 interior record](../../../catalog/measurements/MEAS-FIA-964-INTERIOR-20261105.json)
  gives 1,250 mm at the front seats, item C. Use its length for a transverse
  obstruction check at assumed F3 X = 1,200 and Z = 610 mm, centred on Y = 0.
  The station and centring are design choices. A clear line through open door
  apertures cannot establish interior width with seats, doors and trim fitted.
  The physical width difference remains unknown. The Mi door span F–C
  connects an upper striker bolt head to the surface above the switch.
  Do not use its 1,045 mm as clear entry length.
* Keep the front module interfaces separate. The printed 964 P3 range
  of 609–611 mm ends 58.5 mm below the start of the [993 P3 range](../993-body-dimensions-20261104/README.md).
  This is a gap between documents. Establish which holes each source means
  before assessing whether an adapter is necessary. The [993 rear subframe](../993-body-network-20261104/README.md)
  likewise requires independent geometry.
* The [Mi underbody record](../owner-frame-data-20261105/source-data.json)
  and [B correction](../body-contact-alternatives-20261106/README.md) give
  four nominal bolt-head positions. The projected B–H length is 1,926 mm.
  Recomputing the six distances checks the mounted state. The three-dimensional
  same-side length is 1,928.076 mm. Substituting the bare frame heights changes
  it. The 436 mm H head pair and the manual 278 mm P12 hole pair are distinct.
* Reflect a nominal I point through the B/H plane. All four distances from I
  to that quartet stay unchanged while I moves 804.070 mm. This source-only
  calculation shows why a proper rotation, observed physical sides and
  off-plane checks matter. The [contact review](../dimensional-correction-20261106/correspondence/README.md)
  and [rear depth review](../rear-bracket-depth-20261107/README.md) provide
  no qualified contact centres. No pose or physical error has been estimated.

## Proposed load paths and survey priorities

These are requirements for independent review. Every attachment still needs
a measured pattern, axes, bearing surfaces, datum, tolerance and local load case.
The [survey sheet](../alternative-measurement-sources-20261104/donor-interfaces.csv)
covers the manual subset. Capture the other interfaces explicitly as well.

| Zone | Proposed load transfer to examine | Missing evidence |
|---|---|---|
| Front P1–P7 and steering | Front module through bulkhead to sills and tunnel | Fixed feet, strut references, rack supports and column motion |
| Transmission P12, rear P13–P16 and P21 | Carrier and rear module through rear wall to sills and tunnel | Carrier seats, engine mounts, suspension and bumper attachments, thermal clearances |
| Floor P17–P20, dash P11 | Jack loads into local reinforcements, dash and pedals into scuttle | Lifting surfaces, separate cover fixings, pedal pivots and steering supports |
| Cabin and upper cell | Seat and restraint loads into floor crossmembers, roof and door loads through pillars to sills | Rail and belt anchors, hinge and striker axes, apertures, glazing and pillar feet |
| Controls and services | Bracket loads into local hard points | C2 gear selection and service motion, duct penetrations, separate C4 shaft, differential and joint sweeps |

## Physical validation sequence

1. Secure an accessible reference body or licensed dataset with specimen identity,
   condition, scale checks, calibration and uncertainty. Capture the interior,
   both sides of the tunnel and cover, wheelhouses and hidden joints in known
   assembly states. Retain each specimen separately.
2. Have an independent reviewer identify physical contacts, source/probe
   conventions and acceptance limits before fitting. If using the Mi pattern,
   survey B/H on both sides and reserve an off-plane A, I or J plus a further
   unused check. Fit a unit-scale proper rigid transform and publish residuals
   against the predeclared limits. Keep a failed comparison visible.
3. Agree the vehicle configuration, test loads, fixtures and acceptance
   criteria with the structural engineer and approval specialist. Measure
   repeatable reference-body torsion and bending, including rig compliance.
   Compare simulated and measured rotations, deflections and local strains
   under matching conditions. Reserve independent load cases for validation.
4. Qualify laminate coupons, inserts and bonded joints, then process panels
   and subassemblies. Inspect prototype geometry and defects. Complete
   full-cell correlation, fatigue, impact and restraint assessments under
   the approved plan before any release decision.

Run from the repository root. The second command should return exit code 1
while physical registration remains unavailable.

```sh
python3 twins/964-chassis/cell-f3-20261216/interfaces.py
python3 twins/964-chassis/cell-f3-20261216/interfaces.py --require-registration
python3 -m unittest discover -s tests -p test_964_f3_interfaces.py
```

## Additional packaging checks

Run the [wheel and translation check](motion.py) against the six-file STEP
export used for [static clearance](clearance.json).

```sh
python3 twins/964-chassis/cell-f3-20261216/motion.py --dir work/964-f3/cad2
```

The [results](motion.json) reuse only the [earlier tyre reservations and design
budgets](../sculpted-cell-f2-20261106/parameters.json). Translating the tyre
centres by (210, 0, 200) mm sets the front axle at X = 0 and ground at Z = 0.
The four fixed wheel cylinders give 80 solid distance checks on C2. Front and
rear gaps of 34.050 and 36.881 mm agree with independent bounds from the XZ
box projections. Width, height and static clearance of the cell alone are
1,574, 1,271.781 and 163 mm against assumed limits of 1,600, 1,290 and 120 mm.
The 26 mm width remainder is across both sides combined.

With cell and ducts fixed, a rigid translation of the drive reservations by
at most 5 mm **in total vector length** reduces separation by at most 5 mm.
The diagnostic subtracts a further 0.000001 mm for rounding and reports lower
estimates of 2.527 mm on C2 and 2.999 mm on C4, rounded down. Independent
checks use the tower corner and lid radius on C2 and the coaxial guide and
port radii on C4. Offsetting each by 10 mm in either Y direction deliberately
produces interference. Both displacements are hypothetical. This exercise
excludes steering, suspension travel, tyre deflection, linkage rotations,
manufacturing variation and dynamic loads. It sets no permitted service travel.
