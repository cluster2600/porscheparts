# Evidence admissibility · 4.0 L GT

**Use the current geometry to compare virtual layouts only.** The factory documents identify equipment and connections. No surveyed donor datum establishes the installed engine, closed lid, plumbing, gearbox or axle positions. No measured torque capacity follows from a parts listing.

Inspection regions (`evidence.csv`) · Input hashes and page anchors (`evidence.json`) · [Recheck](evidence.py) · Incoming GT assembly (`../993-turbo-gt-sleeper-20270101/GTSleeper.usdc`)

## Geometry coverage

The local [964 comparison](../993-turbo-estimates-20261229/README.md) checks an underside from a different car. The archived registration uses the tyre frame. There is no structural registration to a 993 Turbo. The [body reconstruction](../993-turbo-20261226/body/README.md) supplies the exterior surface only.

The screening script compares triangle bounding boxes to the intake, cooler and rear grille in independent frames. None of the three regions had usable scanned coverage. A missing surface cannot establish free space. The case and transaxle exterior cannot establish internal crank reliefs, chamber shape, shaft axes, splines or load ratings. No donor coordinates were transferred.

## Porsche drawings and controls to preserve

References use physical PDF page numbers in the 24 July 2017 English PET. The exploded views establish components and associations only. Before selecting revisions verify donor equipment, production date and market.

- 107-05, pp. 89–90 shows the two rails linked as assembly 1 (993 110 040 51 or 52). Line 6 (993 110 415 56) is a separate connection. Preserve the regulator, six 993 606 122 00 injectors, twelve 7.52 × 3.53 seals, retention clips and four M6 × 16 fixing points. Validate injector seating and spray axes independently of rendered runners.
- 107-15, pp. 100–102 separates the check valve and reservoir network from the purge branch with capped tee and the cycle-valve circuit. Two 700 mm runs of 4.8 × 10.8 hose meet tee 40. Items 20–24 use 4 × 1 pipe cut to 250, 40, 400, 300 twice and 500 mm. Preserve unidentified [C and D destinations](../993-turbo-intake-20261230/hose_review.md) as open. Replacing the single throttle changes the available pressure taps.
- 107-20, pp. 103–104 separates recirculation valves 10, paired 55 mm sleeves 11, eight clamps 12, pressure transmitter 14 and distinct left and right hoses 31 and 32. Pilot lengths 350 and 230 mm and the 400 mm transmitter line are stock cuts. A new path needs new length, insertion allowance and a verified pressure source. The regulator, boost reference and vacuum consumers cannot be treated as one common tap.
- 901-01, pp. 595–596 shows leads 13–15 and 16–18 in two bank groups. Retain separate coil lead 19, suppression ends, holders 25 and 26 and left/right supports. 902-20, pp. 621–622 identifies M64.60 harness alternatives 993 607 016 10 and 12. The illustration cannot establish connector orientation.
- 107-45, pp. 105–106 shows the cooler, upper guide, temperature sender, isolated lower bracket and seals. 803-20, pp. 403–404 distinguishes the ventilation grille from the protective grille. Include the spacers, stops, latch, gasket and sealing strip when checking closed-lid space and engine roll.
- The handbook, pp. 124–125 anchors 100 × 76.4 mm, 3,600 cm³ and 540 N·m. PET pp. 10, 191, 234 and 276 identify G64.51, the viscous coupling and driveshaft variants. They establish neither a 4.0 L casting nor a 712 N·m rating.

Run `../../.venv-check/bin/python -B evidence.py` from the expanded work folder with the private inputs configured as described in [the stage notes](README.md). The reference windows stay tied to the incoming model so a geometry change cannot silently redefine this evidence check.
