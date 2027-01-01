# GT induction and service routing

Inspection viewer (`index.html`) · Original 20 flags and new drive connection (`routing-review.csv`) · All nearby and distant GT meshes (`powertrain-combined-checks.csv`) · Hose and harness changes (`service-paths.csv`)

**All 20 previous groups have been rechecked.** Seventeen now have positive static separation from the induction hardware. Three meet it only on intended end faces. The new right-hand throttle wire supplies a fourth connection group. These are results for the trial geometry. The pressure network and engine have no installation approval.

Teal groups are separated from the trial induction. Amber groups terminate at a modelled joint. (`Routing.png`)

## Evidence and geometry

The [Porsche parts drawings and donor survey](evidence.md) establish the original component families and functional distinctions. The [Adapt Motorsport eITB listing](https://adaptmotorsport.com/products/individual-throttle-body-kit-electronic-for-classic-porsche) describes the three-bolt 964/993 option, injector rail choices and vacuum takeoffs. [AT Power](https://atpower.com/product/porsche-964-993-throttle-installation-efi-kits-with-ecu-engine-harnesses-and-base-map-package-model-years-1989-1998/) also offers vacuum and fuel-system choices. Neither supplier establishes the illustrated installation under boost. No catalogue option or photo supplies a survey of this car.

The [six-throttle assembly](../993-turbo-gt-integration-20270101/powertrain.py) retains the display head centres, 118 mm pitch, staggered banks and 45 mm butterfly class. Each runner now has an angled injector receiver with a stepped opening on the existing display axis. A shorter 302 mm plenum on each bank gives room for the nearby pilot run without moving its unidentified terminal. The 80 × 70 mm envelope and 3 mm shell remain assumptions. The distributor has two recirculation branches and a separate pressure connection. The original two charge matrices, stock exterior, quarter glass and grille are retained. The head faces and cooler outlet locate the assembly only provisionally. Studs, seals, rail support, throttle motor brackets and load paths require measurements.

## Reworked services

- The [fuel crossover](engine_services.py) rejoins the original rails and stays separate from the external supply. The revised path clears the runner and routes past the distributor. Check injector tip position, electrical latch, seal engagement, spray direction, fuel pressure, rail retention, dynamic hose movement and thermal shielding together.
- The [wastegate and bypass routing](services.py) preserves both 700 mm wastegate paths, both distinct 350 mm runs, the 60 mm purge segment, two 55 mm sleeves and the two recirculation valves. The tee, cap, pilot grommet, sleeves and clamps follow the associated lines. The pressure sender path is a new approximate 347 mm arc against the old nominal 400 mm cut. Do not use it as a cut length. The sender signal needs verified port engagement and slack.
- The [loom corridors](loom_trial.py) and [lead bundles](engine_services.py) retain the bank ends. The new throttle drive branches replace the idle and throttle-position display runs. This gives no pin assignment or permission to reuse the old circuits. The A/C and airflow-meter branches are represented as short reserves at the harness. A new charge-temperature corridor passes clear of the bypass branch. The boost sender cable now reaches the relocated sender.
- **Open interfaces.** The former single throttle casting can no longer supply all original taps. Purge, post-blade pilot, vacuum reservoir supply, fuel regulator and pressure sender endpoints are independent reservations. No new balance rail, isolation valve, port assignment or plenum drilling is approved. Body circuits C and D remain unassigned. Preserve the separation between boost, vacuum and fuel references. Confirm the signal sources, flows, check-valve direction, recirculation behaviour and electronic fail-safe strategy on instrumented hardware. Until then, use the layout only for packaging.

## What passed

The combined test (`powertrain-combined.json`) uses the saved GT file at frame zero. Each of 36 induction meshes was screened against 734 other mesh groups using bounding-box rejection and triangle distances. The report retains the closest pair per group and checks every contacting pair against its named interface. Five original groups cover six port faces, the cooler, the sender and the two meter-run ends. They remain nominal connections.

The four service groups have **five** distinct contact faces. [Independent face checks](../993-turbo-gt-integration-20270101/check_seats.py) use the terminal planes and radial envelopes to bound the contacting triangles, verify opposing cap normals, and reconstruct face witnesses. The results (`seats.csv`) use a 0.001 mm numerical allowance for coordinate roundoff. No connector, hose seal, clamp engagement or leak rate follows from coincident mesh faces.

| Nearest trial surfaces | Separation at frame zero |
|---|---:|
| Injector envelope and runner | 0.91 mm |
| Bypass pilot and meter replacement | 1.83 mm |
| Vacuum line and left plenum | 2.62 mm |
| Ignition lead and right plenum | 2.93 mm |
| Fuel crossover and right runner flange | 4.42 mm |
| Distributor and cooler matrix | 8.25 mm |

A close positive gap can disappear with assembly variation, heat, pressure, engine motion or tool access. The cooler-to-lid space remains unknown. The 964 underside and 993 reconstructed outer surface cannot establish an inner lid, gasket, latch or hinge envelope.

Self-check and motion (`induction-sweep.json`) classified the 630 possible induction pairs, including 38 intended adjacency pairs. The separate butterfly sweep (`blades.csv`) rotates each blade and spindle from 0° to 90° in 1° steps against its barrel, runner and collars. Minimum sampled blade assembly to barrel distance is 0.19 mm. The saved display pose remains 28°. This analysis gives no motor, shaft, bearing or airflow qualification. Across 241 crank poses, bounding boxes separated every animated engine mesh from the induction meshes. There was no need for narrow-phase triangle tests on those pairs.

Secondary check (`secondary.csv`) compares 23 modified service groups with the rest of each GT, excluding the separately screened induction. At frame zero seven old contacts disappear, including five at the rail crossover. The sole added group contact is the harness at the moved boost sender. The retained pairs include connectors, clamps, fittings and unrelated legacy overlaps. No blanket acceptance is implied. The checks do not resolve internal intersections within grouped meshes, volumes fully contained inside other volumes, flexible deflection, or motion between samples.
