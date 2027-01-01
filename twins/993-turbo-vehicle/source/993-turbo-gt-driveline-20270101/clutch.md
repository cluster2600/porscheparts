# Clutch and flywheel decision

**Evaluate the SACHS Racing rigid disc with the original dual-mass layout as a separate high-torque option.** It has the largest stated torque margin among these application-specific kits. The flywheel, crank, gearbox and installed clutch remain unqualified. The rigid sintered disc may engage abruptly and increase shock loads. Keep the lightweight flywheel and sprung hub in the previous GT study (`../993-turbo-gt-clearance-20270101/index.html`) as the original [PorscheFanatics design objective](https://porschefanatics.com/projects/993-turbo-gt-sleeper/). No verified sprung single-mass package covering both loads was established.

## Application checks

The Porsche PET p. 46 lists M64.60 dual-mass flywheel 996 114 012 50. On p. 151 the M64.60 uses pressure plate 964 116 028 53. The drive plate rows show 964 116 014 90 through MY95 and 964 116 014 62 or 63 from MY96. Confirm exact revision by VIN and gearbox stamp.

The SACHS PDF p. 7 ties the torque claims to cover 883082 999764. Page 274 (p. 274) lists a 240 mm, 23-tooth rigid organic disc 881864 001098 or rigid sintered disc 881864 999944. The [Turbo 4 application](https://www.sachsperformance.com/en/clutch-kit/competition-clutch/porsche-911-993/3-6-turbo-4-300kw) is for the 300 kW 3.6. The 4.0 is a custom application.

| Candidate and required layout | Listing, N·m | Difference at 712 | Difference at 890 | Decision |
|---|---:|---:|---:|---|
| [FVD 116 103 11](https://www.fvd.net/de/shop/sportkupplungskit-965-993-996-997-turbo-gt2-fuer-ems-790-nm-fvd11610311~p270173), sprung single-mass | 790 | +78 | −100 | Reject for peak duty. |
| [FVD 116 103 12](https://www.fvd.net/de/shop/sportkupplungskit-race-fuer-ems-950nm-fvd11610312~p274950), rigid single-mass | 950 | +238 | +60 | No sprung hub or dual-mass damping. Assess torsional resonance, rattle and shock before considering. |
| [SACHS 999764.001098G](https://www.sachsperformance.com/en/clutch-kit/performance-clutch-sachs/performance-clutch-kit-porsche-993-turbo-999764-001098), original flywheel | 890+ | +178 | 0 | Street comparison. No quantified reserve at peak. |
| [SACHS 999764.999944G](https://www.sachsperformance.com/en/clutch-kit/performance-clutch-sachs/performance-clutch-kit-porsche-993-turbo-999764-999944), original flywheel | 1,300+ | +588 | +410 | GT03 fit and duty trial. Require hot and worn testing. |

Arithmetic uses the printed numbers, without assuming a value for “+”. No safety factor, continuous duty, wear allowance or vehicle approval follows. The Racing page contains conflicting descriptions of hub damping. The detailed specification and PDF both identify a rigid disc. Obtain a drawing and written confirmation. The site specifies hub profile 23.3 × 26.3–23N, separate release bearing 950 116 080 08 and a related flywheel 997 114 012 51. [Design911 cross-references](https://www.design911.co.uk/parts/99611401250/) are a lead only. Reconcile this with the older PET number and donor before selecting a flywheel.

## Fit result

Dual-mass study in the offline viewer (`Clutch.png`)

The GT-only USD variant reactivates the two original proxy masses and hub, disables the single-mass and spring studies, and marks the existing 240 mm disc with a sintered study finish. The real pad pattern, friction area, clamp force, spline geometry and damper internals are unknown.

The external contact comparison (`clutch_fit.csv`) covers reconstructed meshes at frame zero. Two groups reappear relative to the previous GT. Both also occur in the standard model. The full cycle (`flywheel_case.csv`) finds the primary mass touching the left case and left ribs at 241 of 241 samples each. At zero crank angle example crossings are near (210, 116, −67) and (210, 105, −52) mm in the engine frame. Right-side groups had no detected crossing. The recorded points identify regions to measure. They do not give penetration depth. Remaining contacts include possible intended interfaces and unresolved starter, duct, line and housing geometry.

Measure both case sections, crank flange and axial runout, installed stack height, bearing guide and release travel, input-shaft engagement, starter mesh, sensor timing and bellhousing sweep. Check damper characteristics versus torque, speed and temperature, stop travel, clamp force and slip on new and worn friction material. No case material removal or flywheel machining is implied.

## Heat sensitivity

- 12 prescribed engagements (`awd_clutch.csv`) hold transmitted torque constant while slip decays linearly to zero. Work in kJ is torque × initial slip rpm × π × seconds / 60,000. At 2,000 rpm initial slip and 0.5 s the demands are 37.28 and 46.60 kJ at 712 and 890 N·m.
- Ratio comparison (`awd_launch_ratio.csv`) assumes fixed crank speed from rest, no wheel slip, no drag or rotating inertia, 1.94 m rollout and the 1,286.8 kg target. The input does twice the translational kinetic work during synchronization, leaving the other half as friction heat. At 2,000 rpm, first gear 42/11 gives 15.56 kJ. The 42/12 trial gives 18.51 kJ. The ratio is (12/11)², a 19.0% increase. The two experiments impose different conditions. Do not add their energies.

No heat partition, temperatures or cooldown were measured. Require instrumented hot-repeat slip, fatigue, drivability and teardown results before selection.
