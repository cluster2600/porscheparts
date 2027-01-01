# GT Flat Fan · G3550-P02 fit study

**Keep this fixture unpowered.** The 300 mm rotor clears the modeled stator. The four support ties run through cylinder space. In a 720° sweep, at least one tie intersects a moving piston assembly in **241 of 241 poses**. The proposed mounting arrangement fails this GT geometry.

Inspect in 3D (`index.html`) · Standalone USDZ (`GTFlatFan.usdz`) · Contact view (`FanFit.png`) · Motion data (`flat_motion.csv`) · Summary (`flat_results.json`)

## What is in the car

The source is the private P02 development assembly (`README.md`) and its 114-item BOM (`BOM.csv`). The GT uses the seven-blade R1.5 rotor, KF060 right-angle drive envelope, two relieved pulley blanks, smooth 480-5M-20 belt envelope, shafts, bearings, four slotted ties, six 3.55 mm pads and two underbeams. The gearbox omits internal teeth. The registered meshes retain the original source point arrays and triangle indices, checked after USDZ readback. The prior P02 engine and prototype head meshes stay out of the car.

[Integration source](../993-turbo-gt-integration-20270101/flat_fan.py) maps P02 millimetres to car millimetres as (Y − 2717, −X, Z + 458.917). The two anchors are the GT crank axis and an assumed belt centre plane at X −2970. The six pads have no measured donor coordinates. No scale fit, cut to the crankcase or change to cylinder centres was used. The upright fan, shroud, pulley train and central intercooler are suppressed only on this variant.

* **Engine induction.** The [rear quarter-window bridge](rear_intake.md) feeds the air-cleaner study separately. Its closest modeled gap to the fan inlet is 5.96 mm with the car at rest.
* **Cooling air.** Retain the P02 stator and diffuser. A 73 mm bell replaces the 216 mm inlet. An open guide spreads the discharge below the stator. The original spinner crossed the inner lid rail. The new 78 mm hollow cap uses the same nominal seat. The model now has at least 18.03 mm vertical separation from that rail with the lid shut. Head baffling, lid intake seals, heater takeoffs, service routes and hot engine motion are unresolved. The original fan heater supply is disconnected.
* **Charge air.** Two [outboard core studies](flat_charge.md) reconnect the risers to the two banks and their six throttles. The probe lead terminates on the left cold tank. Both cores clear a conservative inlet envelope by at least 5 mm. Total gross face area is only 36.2% of the preceding pair. For an assumed 40 K cooling-air rise, the two schedules demand 40.76 and 49.04 kW peak heat rejection. The required throat speeds are 35.31 and 42.48 m/s. The airflows and target charge temperatures have not been demonstrated.
* **Charging.** The [offset 240 A concept](../993-turbo-gt-integration-20270101/flat_alternator.md) has an independent 1.80 ratio and a rerouted B+ connection. Its second belt is a geometric trial. A generator bracket, crank extension, tensioning method, real hot output and belt capacity still need evidence.

## What the cycle checks

[Readback](../993-turbo-gt-integration-20270101/flat_check.py) advances two crank turns at 3° intervals. The 46/52 ratio and unity angle drive give 5,750 rotor rpm, about 90.32 m/s tip speed, 670.83 Hz blade passage and 11,700 alternator rpm at 6,500 crank rpm. The belt travels 460 mm per engine cycle. The speed sweep (`flat_speeds.csv`) covers 800–6,720 rpm in 5 rpm increments. Direction is inherited from P02 and remains an assumption. Shaft phase at the loop boundary differs because the complete drive repeats after 26 crank turns. A playback wrap resets that phase.

Every rotor point is bounded by a cylinder about its prescribed axis. For each stator triangle, the projection onto its radial centre direction gives a lower bound on radial distance. The triangle's Z range bounds axial separation. Combining those two nonnegative separations gives a conservative full-turn **1.767 mm lower bound** for these rigid meshes. No runout, deflection, build tolerance or heat expansion is included.

48 tie-to-piston pairs (`flat_ties.csv`) show eight clashes with crowns and ring packs on cylinders 1, 2, 4 and 5 over the cycle. The first and last angle per pair can enclose multiple contact intervals. Use **Fan fit** to isolate the four ties and moving parts. The frame-zero log (`flat_interfaces.csv`) also flags the gearbox envelope against the case, underbeams, routed oil and vacuum lines, harness and discharge guide. It includes joint contacts. A row alone does not establish interference depth.

## Could the ties simply shift?

A local translation study (`tie_search.csv`) tested 6,188 individual positions with the original tie shapes and height. For each tie, X varies ±59 mm in 1 mm steps and lateral position varies ±24 mm in 4 mm steps. The drive stays fixed. The first static intersection was a cylinder fin at 5,811 positions, case shell at 230, case seat at four and reconstructed body at 143. No position cleared that screen. The body includes an uncertain lower closure. This sampled range cannot rule out a different bracket or attachment architecture.

## What needs to change

The fixture coordinates (`fixture_targets.csv`) translate the existing survey template (`survey.csv`) into the GT frame. The 51 records include the crank-axis references, six upper pads, 24 corners, four lower contact points, 12 tie sections and two service checks. All six pad centres match the exported pad undersides within 0.001 mm in the model. Actual positions and uncertainty are blank. Record physical evidence in a separate copy so that replay cannot replace measurements.

Keep the P02 fixture for comparison. Reject the through-bank tie arrangement for this build. Before proposing replacement supports, register the real M64/60 crank nose, casting lands, bearing and fastener keep-outs, oil passages, head fins, distributor and installed lid. Reconcile differences with the P02 attachment study (`interfaces.md`) and interface contract (`../../twins/993-installed-cooling-f1/interface-contract.json`). Develop the support load path outside the swept volumes and repeat the clearance and modal studies. The original P02 modal and workstation results concern its own fixture. They do not transfer to the GT car. No powered, thermal or structural validation of the conversion is claimed.
