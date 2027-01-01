# GT Flat Fan · rear quarter intakes

Recessed glass (`index.html#windows`) · Bridge and engine (`index.html#bridge`) · [Body aperture reconstruction](quarter_cut.md) · [Original image study](../993-turbo-intake-20261230/intake.md)

**GT Flat Fan only.** The two inlets replace the aft portions of the rear side panes. The broad rear windscreen remains intact. This is a deliberate change to the GT brief's original-glazing requirement. The other three builds retain the original windows.

## Air path

Each recessed glass opening leads through a black reveal and a socket into the broad, two-opening carbon bridge. A new takeoff under its right arm curves down to the air cleaner upstream of the turbochargers. The separate paths through the horizontal engine fan and the two charge coolers stay independent.

The three owner-supplied images informed the previously reconstructed glass, bright trim, rubber, sockets and bridge. The new branch is an engineering hypothesis for the 993 Turbo. The photographs do not identify its unseen routing. [Geometry source](rear_intake.py) checks the source study digest and recovers the original shapes. The [two real mesh openings](quarter_cut.md) extend through the model's outer shell. The model includes no certified glass design, attachment hardware or inner body structure for the conversion.

Recessed right rear opening (`Windows.png`)

Right takeoff between the window bridge and air cleaner (`Cleaner.png`)

## Assembly readback

The [archive check](rear_check.py) verifies the delivered USDZ (`GTFlatFan.usdz`), including all reindexed body faces and panel subsets. It matches each pair of boundary edges with opposite winding. Joining only the matched edges within 0.001 mm produces one continuous surface with two open socket ends and one outlet at the cleaner. The original solid trumpet placeholder has been replaced with an open transition into the filter envelope. The filter housing remains a simplified solid. This surface is unsuitable for internal CFD.

| Interface | Model evidence |
|---|---|
| Two quarter sockets to bridge | 64 edges per side coincide at exported precision |
| Bridge to drop | 64 coincident edges |
| Drop to cleaner neck | 64 edges, maximum endpoint difference below 0.00022 mm |
| Bridge and branch to fan inlet | 5.96 mm minimum distance at rest |
| To spinner and decklid rail | 34.79 and 18.37 mm |
| To exterior shell and rear seat shelf | 17.42 and 47.31 mm |
| To left and right charge-cooler assemblies | 91.37 and 85.24 mm |

See machine-readable results and touching pairs (`rear_intake.json`). The seal land intersects the exterior and quarter backings. The neck enters the air-cleaner envelope. These modeled joints establish neither seal compression nor actual fit. No additional contact with the modeled fan or side coolers was detected at the assembly pose.

The body-mounted bridge needs an isolated, flexible joint at the engine. Measure closed-lid and engine movement before relying on the 5.96 mm gap. Cabin separation, drainage, water ingestion, debris protection, glass and frame strength, service access, pressure loss and airflow remain open. No mass, temperature or power benefit is credited. The [fan support interference](flat_fan.md) also remains unresolved. Keep the assembly unpowered.
