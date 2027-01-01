# 4.0 L internal geometry · GT study

**All 22 previously touching pairs in the 40-pair cranktrain screen now separate in the GT display.** A further 74-pair check identified 52 affected pairs on adjacent surfaces in the old GT. None of those 74 pairs intersect in the revised GT at the sampled angles. This is evidence about selected meshes in the two digital models. Physical fit remains unknown.

Original GT and standard measurements (`../993-turbo-gt-sleeper-20270101/sweep.csv`) · Revised comparison (`sweep.csv`) · Additional pairs (`internal.csv`) · [Source](internal.py)

## Inputs and scope

The owner requested an updated virtual engine. The physical load path runs from cylinder pressure through the crown, pin, connecting rod, crankpin, webs, main journals, bearing shells and case. Head studs close the compression load path through the barrel seat and case. The evidence below supports a section study. It does not establish the actual cut surfaces, material thickness, bearing crush, seat geometry, hot dimensions, clamping loads, fatigue life or safe engine speed.

- The local Porsche PET (p. 35), July 2017, PDF pages 35 and 39 identifies case assemblies 964 101 905 10 and 11. Page 54 (p. 54) lists both M64.60 heads 993 104 033 52 and 993 104 053 52. Confirm the donor revision before matching one. The parts drawings supply topology and identity only.
- The local Porsche 993 technical booklet (`../993-turbo-estimates-20261229/review/booklet.pdf#page=27`), PDF p. 27, gives the Carrera-family normal case bearing bore of 65.000–65.019 mm and main journal family of 59.971–59.990 mm. The [service training manual](https://data.club911.net/divers/964tech/964doc.pdf#page=57) describes the split Carrera case and bearing layout. Use these as family references pending Turbo measurements. The existing dimension review (`../../docs/research/m64-dimensions-deep-20261024/README.md`) documents the standard-replacement piston and liner dimensions.
- [LN Engineering](https://lnengineering.com/porsche-pistons-and-porsche-cylinders-the-ultimate-guide-for-air-cooled-911-engines/) describes a 103 mm slip-fit option for the wider 964/993 family. The [MAHLE Motorsport guide, PDF p. 9](https://www.epartrade.com/uploads/contents/d5e1e74b-6411-11e8-be4b-560001755c9c/2024/07/2024PorscheRFS.pdf#page=9) lists a different 993 Turbo 3.8 L machine-in combination with a 109 mm case register, 114.5 mm cylinder height and 90 cm³ chamber convention. Neither source certifies this 103 × 80 mm Turbo combination.
- The [scan review](../993-turbo-systems-20261229/README.md#scan-use) found no registered M64/60 head or case datums in the two comparison scans.

## Geometry changes

The [inherited engine](../993-turbo-intake-20261230/systems.py) used filled roof and sump lofts, closed head faces, solid port bosses and fins crossing the head interior. The earlier GT enlarged the lower sleeve while leaving its upper half at 100 mm. The following are trial sections in engine-local millimetres. The stroke, crank motion, valves, piston path, seat references, port centres and original standard vehicle are unchanged. No moving mesh, offset swept volume or collision witness was used to subtract a clearance shape.

1. **Split case.** Replaced the filled lofts with an open-sided wall and sump envelope plus split flanges and seven main webs in the existing journal planes. The trial wall thickness is 6 mm in Z. The 12 mm webs use a 65 mm bearing opening. Short end ribs return to the outer walls at the displayed cylinder foot. No bearing insert or eighth nose support is implied. Oil passages, accessory fasteners and mount load paths still need actual sections.
2. **Cylinder.** Both sleeve halves now share the 103 mm bore, 107 mm assumed spigot, 115 mm collar and 114.5 mm height. The nominal remaining radial wall at the spigot is only 2 mm before manufacturing variation and hot distortion. Do not accept this wall without verifying a specific supplier drawing, case registers, stud lands, sealing and measured thermal growth. Identical tessellation of both half bores avoids a false step at their seam.
3. **Head.** The revised blank has a simple spherical bowl before ports and seats. A 90 cm³ comparison volume and 51.5 mm mouth radius give a 20.52 mm cap height. Fins terminate at the casting. Static guide and seat-insert reservations use the [existing assumed axes](../993-turbo-systems-20261229/README.md#case-and-valve-gear). Their trial diameters are 13.5 mm and the inherited valve diameter plus 2 mm respectively. The illustrative throat is 84% of valve diameter. The 45 mm inlet and 38 mm outlet passages retain 52 mm outside bosses. Actual guide inserts, valve seats, sealing contact, port sections and plug intrusion need evidence. The gas volume is open and unsuitable for compression or flow analysis.

Even a hypothetical 8.0:1 compression ratio at 3,999.5 cm³ needs **95.23 cm³ of net trapped clearance per cylinder**. The initial bowl volume excludes deck, piston displacement, sealing stack, ports, valve shape and pockets. Measure all of them with the intended hardware before selecting the piston, cam timing or compression ratio.

## Housing and seal follow-up

The first wider screen caught chain-plane and flywheel crossings with the initial case ends. The revised display stops the central sump inside the chain box, carries the end webs above the intermediate drive, provides an intermediate shaft passage and a distributor-axis opening, and brings the bellhousing returns inboard. The end ribs, local upper boss and lower bosses use trial positions. No actual accessory attachment, bolt pattern or seal fit is established. A return path for structural loads and oil galleries needs measured sections.

The original 102 × 2 display ring overlapped the 103 mm trial bore. A provisional 2 mm section ring on a 55.5 mm mean radius now sits in a trial annular face recess outside the 107 mm spigot. It only demonstrates the space reserved for a different seal, without crush or thermal expansion. No stock seal interchange or groove prescription is implied.

The frame-zero comparison (`housing-contacts.csv`) checks all other mesh groups against the 15 revised internal groups. Of 275 previous group contacts, 165 remain and 110 disappear. Three new contacts are the two uncompressed ring lands on the deck faces and a ground eye at the roof pad. The end-drive and flywheel contacts against the revised case halves no longer appear. The retained groups include case saddles, fasteners and seals as well as unresolved proxies for the oil and temperature circuits. Inspect these separately before making assembly claims. The [readback checks](review.py) test the nominal 119.73 mm lands and the 84 mm eye pad. The planes are model datums only.

## Checks on the saved geometry

[The original screen](sweep.py) measures 40 surface pairs at 241 authored poses over 720° in 3° increments. [The additional screen](internal.py) reopens both GT assemblies, testing the same poses for intersections of crowns, rings, valves, rods and webs with upper cylinders, fins, head castings, port bosses, lower liners and case ribs. It counts a touching pair once regardless of how many sampled poses show contact.

| GT surface pair | Minimum sampled model distance |
|---|---:|
| Crown to intake valve | 1.4831 mm |
| Crown to exhaust valve | 1.0611 mm |
| Crown to casting | 1.3357 mm |
| Crown to lower sleeve | 0.1499 mm |
| Rod beam to case | 5.5000 mm |
| Crank web to case | 4.4000 mm |
| Crank steel to case opening | 2.5002 mm |

Two independent arithmetic checks explain these distances. The family bearing bore and nominal 59.98 mm journal give 2.51 mm of radial space for an absent shell. The 128-sided opening has an inscribed radius of 32.4902 mm, yielding about 2.5002 mm to the journal. This is **not oil clearance**. A 51.5 mm radius liner over the assumed 51.35 mm skirt leaves 0.15 mm nominal radial space. Its inscribed polygon radius of 51.4845 mm exceeds the 51.45 mm ring display radius by only 0.0345 mm. Real rings have contact and require separate installed end-gap, side-clearance and distortion checks.

The two screens test 114 selected pairs, with 27,474 pair poses per model. They cannot detect containment without crossing, motion between poses, omitted components or fluid sealing. A complete design still needs sections or metrology on the exact case and heads, a matched 4.0 L component stack, hot full-cycle piston-to-valve and rod envelope checks, crank torsion and oil supply assessment. No drawing, manufacturing process or engine release is provided here.
